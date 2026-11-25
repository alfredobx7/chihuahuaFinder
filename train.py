"""Tränar modellen på bilderna i data/ och mäter på bilder den inte tränats på.

Kör: python train.py [--data MAPP] [--epochs 12] [--out FIL]
"""
import argparse
import hashlib
import os
import random
import re
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T

from model import MODEL_FILE, ROOT, build_model, load_image, normalize, preprocess

CLASSES = {"inte_chihuahua": 0, "chihuahua": 1}
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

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
    m = re.fullmatch(r"(.+)__\d+", path.stem.lower())
    return m[1] if m else path.name.lower()


def find_images(data):
    """Returnerar {klass: [filer]} och hoppar över kopior och oläsliga bilder."""
    found, seen = {}, {}
    for name in CLASSES:
        found[name] = []
        for path in sorted((data / name).rglob("*")):
            if path.suffix.lower() not in EXTENSIONS:
                if path.is_file() and path.name != ".gitkeep":
                    print(f"Hoppar över {path}: filtypen stöds inte")
                continue
            try:
                load_image(path)
            except Exception as e:
                print(f"Hoppar över {path}: {e}")
                continue
            digest = hashlib.sha256(path.read_bytes()).digest()
            if digest not in seen:
                seen[digest] = name, path
                found[name].append(path)
            elif seen[digest][0] == name:
                print(f"Hoppar över {path}: kopia av {seen[digest][1]}")
            else:
                raise SystemExit(f"Samma bild ligger i båda mapparna: {seen[digest][1]} och {path}")
    return found


def split(found, rng, test_share=0.2):
    """Delar varje klass i träning och test, hela grupper i taget."""
    train, test = [], []
    for name, label in CLASSES.items():
        groups = {}
        for path in found[name]:
            groups.setdefault(group_of(path), []).append(path)
        if len(groups) < 2:
            raise SystemExit(f"Lägg in bilder på minst två olika motiv i data/{name} först.")
        keys = list(groups)
        rng.shuffle(keys)
        wanted = max(1, round(len(found[name]) * test_share))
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


def train_model(train_items, epochs):
    net = build_model(pretrained=True)
    # Grundnätverket fryses; bara den sista delen (classifier) tränas.
    for p in net.features.parameters():
        p.requires_grad = False
    loader = DataLoader(Images(train_items, augment), batch_size=16, shuffle=True)
    positives = sum(label for _, label in train_items)
    # Väger upp om det finns fler bilder i den ena mappen.
    weight = torch.tensor((len(train_items) - positives) / positives)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=weight)
    optimizer = torch.optim.AdamW(net.classifier.parameters(), lr=5e-4, weight_decay=1e-2)
    for epoch in range(epochs):
        net.train()
        net.features.eval()  # håll BatchNorm i den frysta delen oförändrad
        total = 0
        for x, y in loader:
            optimizer.zero_grad()
            loss = loss_fn(net(x).squeeze(1), y)
            loss.backward()
            optimizer.step()
            total += loss.item() * len(y)
        print(f"Varv {epoch + 1}/{epochs}: fel {total / len(train_items):.3f}")
    return net.eval()


@torch.no_grad()
def score(net, items):
    loader = DataLoader(Images(items, preprocess), batch_size=16)
    return torch.cat([torch.sigmoid(net(x).squeeze(1)) for x, _ in loader]).tolist()


def report(items, scores):
    results = [(path, label == 1, s >= 0.5, s) for (path, label), s in zip(items, scores)]
    tp = sum(truth and guess for _, truth, guess, _ in results)
    real = sum(truth for _, truth, _, _ in results)
    yes = sum(guess for _, _, guess, _ in results)
    right = sum(truth == guess for _, truth, guess, _ in results)
    print("\nResultat på testbilder (inte använda i träningen):")
    print(f"  Hittade chihuahuor: {tp}/{real} ({tp / real:.0%}, mål 90%)")
    if yes:
        print(f"  Korrekta ja-svar:   {tp}/{yes} ({tp / yes:.0%}, mål 90%)")
    else:
        print("  Korrekta ja-svar:   modellen svarade aldrig ja")
    print(f"  Rätt totalt:        {right}/{len(results)}")
    for path, truth, guess, s in results:
        if truth != guess:
            print(f"  Fel: {path} (chihuahua {s:.0%})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--out", type=Path, default=MODEL_FILE)
    args = ap.parse_args()

    torch.manual_seed(0)
    found = find_images(args.data)
    for name in CLASSES:
        print(f"{name}: {len(found[name])} bilder")
        if len(found[name]) < 50:
            print("  Varning: under 50 bilder, resultatet blir opålitligt.")
    train_items, test_items = split(found, random.Random(0))
    print(f"Tränar på {len(train_items)}, testar på {len(test_items)}")

    net = train_model(train_items, args.epochs)
    report(test_items, score(net, test_items))
    # Skriv klart först och byt sedan, så webbsidan aldrig läser en halv fil.
    unfinished = args.out.with_suffix(".tmp")
    torch.save(net.state_dict(), unfinished)
    os.replace(unfinished, args.out)
    print(f"\nModellen sparad i {args.out}")


if __name__ == "__main__":
    main()
