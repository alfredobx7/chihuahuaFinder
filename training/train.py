"""Tränar modellen på bilderna i data/ och mäter på bilder den inte tränats på.

Kör: python train.py [--data MAPP] [--epochs 12] [--out FIL]
"""
import argparse
import hashlib
import json
import os
import random
import re
import time
from datetime import datetime
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T

from model.network import MODEL_FILE, ROOT, build_model, load_image, normalize, preprocess

CLASSES = {"inte_chihuahua": 0, "chihuahua": 1}
# Bilder här används bara till träning. Grundnätverket har sett ImageNet-bilder, och i testet
# skulle de få resultatet att se bättre ut än det är.
TRAIN_ONLY = "train_only"
HISTORY_NAME = "history.jsonl"  # en rad per träning, bredvid modellfilen
PROGRESS_NAME = "progress.json"  # den träning som pågår, för terminal.py
BATCH = 16
# Vanliga startvärden, inte utprovade för de här bilderna.
LEARNING_RATE = 5e-4
log_lines = []


# Sparas också, så att historiken behåller loggen när nästa träning skriver över train.log.
def log(text):
    print(text)
    log_lines.append(text)


EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

# Varierar bilderna, så modellen inte lär sig exakta pixlar utantill.
augment = T.Compose([
    T.Resize((240, 240)),
    T.RandomCrop(224),  # mild beskärning, högst 7 % av bredden och höjden
    T.RandomHorizontalFlip(),
    T.ColorJitter(0.2, 0.2, 0.2),
    T.ToTensor(),
    normalize,
])


class Images(Dataset):
    def __init__(self, items, transform):
        self.items, self.transform = items, transform

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        path, label = self.items[i]
        return self.transform(load_image(path)), torch.tensor(float(label))


def group_of(path):
    """bella__1.jpg och bella__2.jpg -> 'bella', så samma hund hamnar på samma sida."""
    # Dubbelt understreck, för dataset och kameror använder enkelt (n02085620_1, IMG_2023_1).
    m = re.fullmatch(r"(.+)__\d+", path.stem.lower())
    return m[1] if m else path.name.lower()


def find_images(data):
    """Returnerar {klass: [filer]} och hoppar över kopior och oläsliga bilder."""
    found, seen = {}, {}
    for name in CLASSES:
        found[name] = []
        # Sorterat, så samma bilder alltid ger samma uppdelning.
        for path in sorted((data / name).rglob("*")):
            if path.suffix.lower() not in EXTENSIONS:
                if path.is_file() and path.name != ".gitkeep":
                    log(f"Hoppar över {path}: filtypen stöds inte")
                continue
            # En trasig bild ska märkas nu och inte stoppa träningen efter tjugo minuter.
            try:
                load_image(path)
            except Exception as e:
                log(f"Hoppar över {path}: {e}")
                continue
            digest = hashlib.sha256(path.read_bytes()).digest()
            if digest not in seen:
                seen[digest] = name, path
                found[name].append(path)
            elif seen[digest][0] == name:
                log(f"Hoppar över {path}: kopia av {seen[digest][1]}")
            else:
                # Vi kan inte veta vilken mapp som är rätt, så det får inte avgöras i tysthet.
                raise SystemExit(f"Samma bild ligger i båda mapparna: {seen[digest][1]} och {path}")
    return found


def split(found, rng, test_share=0.2):
    """Delar varje klass i träning och test, hela grupper i taget."""
    # Samma hund på båda sidor hade gjort provet lättare än verkligheten.
    train, test = [], []
    for name, label in CLASSES.items():
        groups = {}
        for path in found[name]:
            if TRAIN_ONLY in path.parts:
                train.append((path, label))
            else:
                groups.setdefault(group_of(path), []).append(path)
        if len(groups) < 2:
            raise SystemExit(f"Lägg in bilder på minst två olika motiv i data/{name} först.")
        keys = list(groups)
        rng.shuffle(keys)
        wanted = max(1, round(sum(map(len, groups.values())) * test_share))
        taken, chosen = 0, set()
        for key in keys:
            if taken + len(groups[key]) <= wanted:
                chosen.add(key)
                taken += len(groups[key])
        if not chosen:  # ingen grupp ryms: ta den minsta
            chosen.add(min(keys, key=lambda k: len(groups[k])))
        for key in keys:
            (test if key in chosen else train).extend((p, label) for p in groups[key])
    return train, test


def train_model(train_items, test_items, epochs, entry, save_progress):
    """Tränar och mäter efter varje varv. Testet påverkar aldrig vikterna."""
    net = build_model(pretrained=True)
    # Vi har för få bilder för att träna om allt; grundnätverket kan redan tolka former.
    # Grundnätverket fryses; bara den sista delen (classifier) tränas.
    for p in net.features.parameters():
        p.requires_grad = False
    loader = DataLoader(Images(train_items, augment), batch_size=BATCH, shuffle=True)
    positives = sum(label for _, label in train_items)
    # Utan detta lönar det sig att nästan alltid svara nej, eftersom nej-bilderna är fler.
    # Väger upp om det finns fler bilder i den ena mappen.
    weight = torch.tensor((len(train_items) - positives) / positives)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=weight)
    optimizer = torch.optim.AdamW(net.classifier.parameters(), lr=LEARNING_RATE, weight_decay=1e-2)
    entry.update(losses=[], epochs=[], planned=epochs, batch=BATCH, learning_rate=LEARNING_RATE,
                 pos_weight=round(weight.item(), 3),
                 frozen=sum(p.numel() for p in net.features.parameters()),
                 layers={name: p.numel() for name, p in net.classifier.named_parameters()})
    for epoch in range(epochs):
        started = time.time()
        before = {name: p.detach().clone() for name, p in net.classifier.named_parameters()}
        net.train()
        net.features.eval()  # håll BatchNorm i den frysta delen oförändrad
        total = seen = 0
        for step, (x, y) in enumerate(loader, 1):
            optimizer.zero_grad()
            loss = loss_fn(net(x).squeeze(1), y)
            loss.backward()
            optimizer.step()
            total += loss.item() * len(y)
            seen += len(y)
            if step % 10 == 0:
                save_progress(step=step, steps=len(loader), loss=round(total / seen, 4))
        entry["losses"].append(round(total / len(train_items), 4))
        log(f"Varv {epoch + 1}/{epochs}: fel {entry['losses'][-1]:.3f}")
        save_progress(testing=True)
        trained_seconds = round(time.time() - started, 1)
        # Så mycket ändrades varje lager, jämfört med hur stort det var före varvet.
        changed = {name: ((p - before[name]).norm() / before[name].norm().clamp_min(1e-12)).item()
                   for name, p in net.classifier.named_parameters()}
        net.eval()
        with torch.random.fork_rng():  # testet ska inte påverka slumpen i nästa varv
            scores = score(net, test_items)
        result = count(test_items, scores)
        entry["epochs"].append({"seconds": trained_seconds, "steps": len(loader), "changed": changed, **result})
        save_progress()
    return net, scores


@torch.no_grad()
def score(net, items):
    loader = DataLoader(Images(items, preprocess), batch_size=BATCH)
    return torch.cat([torch.sigmoid(net(x).squeeze(1)) for x, _ in loader]).tolist()


def count(items, scores):
    pairs = [(label == 1, s >= 0.5) for (_, label), s in zip(items, scores)]
    return {"found": sum(truth and guess for truth, guess in pairs),
            "real": sum(truth for truth, _ in pairs),
            "yes": sum(guess for _, guess in pairs),
            "right": sum(truth == guess for truth, guess in pairs),
            "tested": len(pairs)}


def report(items, scores, data):
    result = count(items, scores)
    tp, real, yes = result["found"], result["real"], result["yes"]
    log("\nResultat på testbilder (inte använda i träningen):")
    log(f"  Hittade chihuahuor: {tp}/{real} ({tp / real:.0%}, mål 90%)")
    if yes:
        log(f"  Korrekta ja-svar:   {tp}/{yes} ({tp / yes:.0%}, mål 90%)")
    else:
        log("  Korrekta ja-svar:   modellen svarade aldrig ja")
    log(f"  Rätt totalt:        {result['right']}/{result['tested']}")
    wrong = [(path, s) for (path, label), s in zip(items, scores) if (label == 1) != (s >= 0.5)]
    for path, s in wrong:
        log(f"  Fel: {path} (chihuahua {s:.0%})")
    result["wrong"] = [{"file": path.relative_to(data).as_posix(), "score": round(s, 4)} for path, s in wrong]
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--out", type=Path, default=MODEL_FILE)
    args = ap.parse_args()
    if args.epochs < 1:
        ap.error("--epochs must be at least 1")

    started = time.time()
    entry = {"time": datetime.now().astimezone().isoformat(timespec="seconds")}
    progress = args.out.with_name(PROGRESS_NAME)

    def save_progress(**now):
        # Får aldrig stoppa träningen: Windows vägrar byta en fil som någon läser.
        try:
            unfinished = progress.with_suffix(".json.tmp")
            unfinished.write_text(json.dumps({**entry, "now": now, "updated": time.time()}), encoding="utf-8")
            os.replace(unfinished, progress)
        except OSError:
            pass

    try:
        save_progress(reading=True)
        run(args, entry, save_progress)
    except BaseException as e:  # även Ctrl+C, annars ser körningen ut att pågå för alltid
        entry["error"] = str(e) or type(e).__name__
        raise
    # Även misslyckade körningar sparas, så orsaken går att se efteråt.
    finally:
        entry["seconds"] = round(time.time() - started)
        entry["log"] = "\n".join(log_lines)
        with args.out.with_name(HISTORY_NAME).open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        try:
            progress.unlink(missing_ok=True)
        except OSError:
            pass
        try:
            from monitor import terminal  # här, så att ett fel i kopian aldrig kan stoppa själva träningen
            terminal.export_dashboard(args.out.parent)
        except Exception as e:
            print(f"Kunde inte uppdatera dashboard/: {e}")


def run(args, entry, save_progress):
    # Samma bilder ska ge samma resultat, annars går körningar inte att jämföra.
    torch.manual_seed(0)
    found = find_images(args.data)
    entry["images"] = {name: len(found[name]) for name in CLASSES}
    for name in CLASSES:
        log(f"{name}: {len(found[name])} bilder")
        if len(found[name]) < 50:
            log("  Varning: under 50 bilder, resultatet blir opålitligt.")
    train_items, test_items = split(found, random.Random(0))
    log(f"Tränar på {len(train_items)}, testar på {len(test_items)}")

    entry["trained"] = len(train_items)
    net, scores = train_model(train_items, test_items, args.epochs, entry, save_progress)
    result = report(test_items, scores, args.data)
    # Skriv klart först och byt sedan, så webbsidan aldrig läser en halv fil.
    unfinished = args.out.with_suffix(".tmp")
    torch.save(net.state_dict(), unfinished)
    for attempt in range(10):
        try:
            os.replace(unfinished, args.out)
            break
        except PermissionError:
            # Windows vägrar byta en fil som en server läser just nu; det tar bara ett ögonblick.
            if attempt == 9:
                raise
            time.sleep(0.5)
    entry.update(result)
    log(f"\nModellen sparad i {args.out}")


if __name__ == "__main__":
    main()
