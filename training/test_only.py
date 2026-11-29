import argparse
import random
from pathlib import Path

from model.network import MODEL_FILE, ROOT, load_model
from monitor import terminal
from monitor.runs import TEST_ONLY_KIND
from training import train


def last_trained_images(root):
    trained = [r for r in terminal.load(root) if "trained" in r and "images" in r]
    return trained[-1]["images"] if trained else None


def run(data, model_file, entry, save_progress):
    net = load_model(model_file)
    found = train.find_images(data, lambda: save_progress(reading=True))
    entry["images"] = {name: len(found[name]) for name in train.CLASSES}
    if last_trained_images(model_file.parent) not in (None, entry["images"]):
        train.log("Warning: the images have changed since the last training, "
                  "so some test images may have been used in that training.")
    _, test_items = train.split(found, random.Random(0))
    train.log(f"Test only: scoring {model_file.name} on {len(test_items)} test images. Nothing is trained.")
    scores = train.score(net, test_items, lambda step, steps: save_progress(measuring="test", step=step, steps=steps))
    entry.update(train.report(test_items, scores, data))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    ap.add_argument("--model", type=Path, default=MODEL_FILE)
    args = ap.parse_args()
    if not args.model.exists():
        raise SystemExit(terminal.MISSING_MODEL)
    train.recorded(args.model, lambda entry, save_progress: run(args.data, args.model, entry, save_progress),
                   kind=TEST_ONLY_KIND)


if __name__ == "__main__":
    main()
