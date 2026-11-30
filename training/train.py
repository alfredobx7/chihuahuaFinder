import argparse
import hashlib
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
from monitor.live import STOP_NAME, STOPPED
from monitor.runs import COUNTED, TEST_ONLY_KIND, as_line

CLASSES = {"inte_chihuahua": 0, "chihuahua": 1}
TRAIN_ONLY = "train_only"
HISTORY_NAME = "history.jsonl"
PROGRESS_NAME = "progress.json"
BATCH = 16
LEARNING_RATE = 5e-4
IMAGES_PER_PROGRESS_UPDATE = 500
LOG_PARTS = ("training", "test")
DIVERGED = "The loss stopped being a number, so the training was ended. chihuahua.pt was not changed."
log_lines = []


def log(text, part="training"):
    print(text)
    log_lines.append((part, text))


def joined_log(part=None):
    return "\n".join(text for line_part, text in log_lines if part in (None, line_part))


EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

augment = T.Compose([
    T.Resize((240, 240)),
    T.RandomCrop(224),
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
    m = re.fullmatch(r"(.+)__\d+", path.stem.lower())
    return m[1] if m else path.name.lower()


def find_images(data, still_reading=lambda: None):
    found, seen = {}, {}
    for name in CLASSES:
        found[name] = []
        for number, path in enumerate(sorted((data / name).rglob("*")), 1):
            if number % IMAGES_PER_PROGRESS_UPDATE == 0:
                still_reading()
            if path.suffix.lower() not in EXTENSIONS:
                if path.is_file() and path.name != ".gitkeep":
                    log(f"Hoppar över {path}: filtypen stöds inte")
                continue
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
                raise SystemExit(f"Samma bild ligger i båda mapparna: {seen[digest][1]} och {path}")
    return found


def split(found, rng, test_share=0.2):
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
        if not chosen:
            chosen.add(min(keys, key=lambda k: len(groups[k])))
        for key in keys:
            (test if key in chosen else train).extend((p, label) for p in groups[key])
    return train, test


class TrainingDiverged(ArithmeticError):
    pass


def train_model(train_items, test_items, epochs, entry, save_progress):
    net = build_model(pretrained=True)
    for p in net.features.parameters():
        p.requires_grad = False
    loader = DataLoader(Images(train_items, augment), batch_size=BATCH, shuffle=True)
    positives = sum(label for _, label in train_items)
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
        net.features.eval()
        total = seen = 0
        for step, (x, y) in enumerate(loader, 1):
            optimizer.zero_grad()
            loss = loss_fn(net(x).squeeze(1), y)
            if not torch.isfinite(loss):
                raise TrainingDiverged(DIVERGED)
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
        changed = {name: ((p - before[name]).norm() / before[name].norm().clamp_min(1e-12)).item()
                   for name, p in net.classifier.named_parameters()}
        net.eval()
        with torch.random.fork_rng():
            scores = score(net, test_items, lambda step, steps: save_progress(testing=True))
        result = count(test_items, scores)
        log(f"Epoch {epoch + 1}/{epochs} on the test images: found {result['found']}/{result['real']}, "
            f"right {result['right']}/{result['tested']}", "test")
        entry["epochs"].append({"seconds": trained_seconds, "steps": len(loader), "changed": changed, **result})
        save_progress()
    return net, scores


@torch.no_grad()
def score(net, items, on_batch=lambda step, steps: None):
    loader = DataLoader(Images(items, preprocess), batch_size=BATCH)
    scores = []
    for step, (x, _) in enumerate(loader, 1):
        scores += torch.sigmoid(net(x).squeeze(1)).tolist()
        if step % 10 == 0:
            on_batch(step, len(loader))
    return scores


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
    log("\nResultat på testbilder (inte använda i träningen):", "test")
    log(f"  Hittade chihuahuor: {tp}/{real} ({tp / real:.0%}, mål 90%)", "test")
    if yes:
        log(f"  Korrekta ja-svar:   {tp}/{yes} ({tp / yes:.0%}, mål 90%)", "test")
    else:
        log("  Korrekta ja-svar:   modellen svarade aldrig ja", "test")
    log(f"  Rätt totalt:        {result['right']}/{result['tested']}", "test")
    wrong = [(path, s) for (path, label), s in zip(items, scores) if (label == 1) != (s >= 0.5)]
    for path, s in wrong:
        log(f"  Fel: {path} (chihuahua {s:.0%})", "test")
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
    recorded(args.out, lambda entry, save_progress: run(args, entry, save_progress))


class StoppedByUser(SystemExit):
    pass


def recorded(model_file, body, **fields):
    started = time.time()
    log_lines.clear()
    entry = {"time": datetime.now().astimezone().isoformat(timespec="seconds"), **fields}
    progress, stop_request = model_file.with_name(PROGRESS_NAME), model_file.with_name(STOP_NAME)

    def save_progress(**now):
        if stop_request.exists():
            raise StoppedByUser(STOPPED)
        try:
            unfinished = progress.with_suffix(".json.tmp")
            unfinished.write_text(as_line({**entry, "now": now, "updated": time.time()}), encoding="utf-8")
            os.replace(unfinished, progress)
        except (OSError, ValueError):
            pass

    try:
        save_progress(reading=True)
        body(entry, save_progress)
    except BaseException as e:
        entry["error"] = str(e) or type(e).__name__
        raise
    finally:
        entry["seconds"] = round(time.time() - started)
        entry["log"] = joined_log()
        entry["logs"] = ({"test": entry["log"]} if entry.get("kind") == TEST_ONLY_KIND
                         else {part: joined_log(part) for part in LOG_PARTS})
        with model_file.with_name(HISTORY_NAME).open("a", encoding="utf-8") as f:
            f.write(as_line(entry) + "\n")
        for leftover in (progress, stop_request):
            try:
                leftover.unlink(missing_ok=True)
            except OSError:
                pass


def run(args, entry, save_progress):
    torch.manual_seed(0)
    found = find_images(args.data, lambda: save_progress(reading=True))
    entry["images"] = {name: len(found[name]) for name in CLASSES}
    for name in CLASSES:
        log(f"{name}: {len(found[name])} bilder")
        if len(found[name]) < 50:
            log("  Varning: under 50 bilder, resultatet blir opålitligt.")
    train_items, test_items = split(found, random.Random(0))
    log(f"Tränar på {len(train_items)}, testar på {len(test_items)}")

    entry["trained"] = len(train_items)
    net, scores = train_model(train_items, test_items, args.epochs, entry, save_progress)
    entry["training_result"] = training_result(net, train_items, save_progress)
    result = report(test_items, scores, args.data)
    save_progress(saving=True)
    unfinished = args.out.with_suffix(".tmp")
    torch.save(net.state_dict(), unfinished)
    for attempt in range(10):
        try:
            os.replace(unfinished, args.out)
            break
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.5)
    entry.update(result)
    log(f"\nModellen sparad i {args.out}")


def training_result(net, train_items, save_progress):
    net.eval()
    scores = score(net, train_items, lambda step, steps: save_progress(measuring="training", step=step, steps=steps))
    result = count(train_items, scores)
    log(f"\nResult on the training images (no augmentation): right {result['right']}/{result['tested']}, "
        f"chihuahuas right {result['found']}/{result['real']}, yes correct {result['found']}/{result['yes']}")
    return {key: result[key] for key in COUNTED}


if __name__ == "__main__":
    main()
