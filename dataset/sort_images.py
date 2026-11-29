"""Läser facit ur filnamnet (ras_nummer.jpg) och kopierar bilderna till rätt mapp i data/.

chihuahua_166.jpg -> data/chihuahua, alla andra raser -> data/inte_chihuahua.

Kör: python sort_images.py KÄLLA [--per-breed 6]
KÄLLA är en mapp eller ett tar-arkiv, till exempel images.tar.gz från Oxford-IIIT Pet.
"""
import argparse
import random
from collections import Counter
import re
import tarfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
# ras_nummer.filtyp. Namn som inte följer mönstret saknar facit och hoppas över.
NAME = re.compile(r"([A-Za-z][A-Za-z_]*)_\d+\.(?:jpe?g|png|webp|bmp)", re.IGNORECASE)


def choose(names, per_breed):
    """Returnerar {filnamn: mapp}. per_breed begränsar varje ras utom chihuahua."""
    breeds = {}
    for name in sorted(set(names)):
        match = NAME.fullmatch(name)
        if match:
            breeds.setdefault(match[1].lower(), []).append(name)
    # Fast frö, så en omkörning väljer samma bilder i stället för att fylla på med nya.
    rng = random.Random(0)
    chosen = {}
    for breed, files in breeds.items():
        if breed == "chihuahua":
            folder = "chihuahua"
        else:
            folder = "inte_chihuahua"
            if per_breed is not None and len(files) > per_breed:
                files = rng.sample(files, per_breed)
        chosen.update(dict.fromkeys(files, folder))
    return chosen


def unique(names):
    """Två bilder med samma namn skulle bli en, så det får inte passera i tysthet."""
    twice = sorted(n for n, k in Counter(names).items() if k > 1 and NAME.fullmatch(n))
    if twice:
        raise SystemExit(f"{len(twice)} filnamn finns flera gånger, till exempel {twice[0]}. Sortera dem för sig.")


def save(content, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    # Skriv aldrig över: användaren kan ha lagt dit en egen bild.
    if target.exists():
        return 0
    target.write_bytes(content)
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("--per-breed", type=int, help="högst så många bilder per annan ras")
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    args = ap.parse_args()

    copied = {"chihuahua": 0, "inte_chihuahua": 0}
    if args.source.is_dir():
        paths = [p for p in args.source.rglob("*") if p.is_file()]
        unique([p.name for p in paths])
        files = {p.name: p for p in paths}
        chosen = choose(files, args.per_breed)
        for name, folder in chosen.items():
            copied[folder] += save(files[name].read_bytes(), args.data / folder / name)
    elif args.source.is_file():
        with tarfile.open(args.source) as tar:
            # Bara filnamnet används, aldrig sökvägen inuti arkivet.
            members = [m for m in tar.getmembers() if m.isfile()]
            unique([PurePosixPath(m.name).name for m in members])
            files = {PurePosixPath(m.name).name: m for m in members}
            chosen = choose(files, args.per_breed)
            # I arkivets ordning: att hoppa bakåt i en gz-fil är mycket långsamt.
            for name in sorted(chosen, key=lambda n: files[n].offset):
                folder = chosen[name]
                copied[folder] += save(tar.extractfile(files[name]).read(), args.data / folder / name)
    else:
        raise SystemExit(f"Hittar inte {args.source}")

    for folder, count in copied.items():
        wanted = sum(f == folder for f in chosen.values())
        print(f"{folder}: {count} kopierade, {wanted - count} fanns redan")
    unused = sum(not NAME.fullmatch(n) for n in files)
    print(f"Hoppade över {unused} filer utan ras_nummer i namnet")


if __name__ == "__main__":
    main()
