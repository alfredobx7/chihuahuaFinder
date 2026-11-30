import argparse
import json
import os
import random
import time
from datetime import datetime
from pathlib import Path

from model.network import MODEL_FILE, ROOT, load_model
from monitor import terminal
from monitor.runs import COUNTED, TEST_ONLY_KIND, is_test_only
from training import train

ATTEMPTS_WHILE_LOCKED = 10


def last_trained_images(root):
    trained = [r for r in terminal.load(root) if "trained" in r and "images" in r]
    return trained[-1]["images"] if trained else None


def started(run):
    return datetime.fromisoformat(run["time"]).timestamp()


def run_to_fill(runs, model_written, images):
    trainings = [r for r in runs if not is_test_only(r)]
    finished = [i for i, r in enumerate(trainings) if "tested" in r]
    if not finished:
        return None, "Training numbers: no finished training to fill in."
    run, later = trainings[finished[-1]], trainings[finished[-1] + 1:]
    name = f"the training from {run['time']}"
    if set(COUNTED) <= set(run.get("training_result", {})):
        return None, f"Training numbers: {name} already has them. Nothing else was changed."
    if model_written <= started(run) or any(model_written >= started(r) for r in later):
        return None, f"Training numbers: {MODEL_FILE.name} was not saved by {name}, so it was left as it was."
    if run.get("images") != images:
        return None, f"Training numbers: the images have changed since {name}, so it was left as it was."
    return run["time"], f"Training numbers: added to {name}, which saved this {MODEL_FILE.name}."


def with_training_result(text, run_time, training):
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("time") == run_time:
            ending = line[len(line.rstrip("\r\n")):]
            lines[i] = json.dumps({**entry, "training_result": training}, ensure_ascii=False) + ending
            break
    return "".join(lines)


def replace_with_retries(unfinished, target):
    for attempt in range(ATTEMPTS_WHILE_LOCKED):
        try:
            os.replace(unfinished, target)
            return
        except PermissionError:
            if attempt == ATTEMPTS_WHILE_LOCKED - 1:
                raise
            time.sleep(0.5)


def fill_in(model_file, model_written, images, training):
    try:
        write_training_result(model_file, model_written, images, training)
    except (OSError, ValueError) as e:
        train.log(f"Training numbers: could not update {train.HISTORY_NAME} ({e}). The test result is still saved.")


def write_training_result(model_file, model_written, images, training):
    history = model_file.with_name(train.HISTORY_NAME)
    with history.open(encoding="utf-8", newline="") as f:
        text = f.read()
    runs = []
    for line in text.splitlines():
        try:
            runs.append(json.loads(line))
        except ValueError:
            continue
    run_time, reason = run_to_fill(runs, model_written, images)
    train.log(reason)
    if run_time is None:
        return
    unfinished = history.with_suffix(".jsonl.tmp")
    with unfinished.open("w", encoding="utf-8", newline="") as f:
        f.write(with_training_result(text, run_time, training))
    if history.stat().st_size != len(text.encode("utf-8")):
        unfinished.unlink()
        train.log("Training numbers: another run wrote to the history meanwhile, so nothing was changed.")
        return
    replace_with_retries(unfinished, history)


def run(data, model_file, entry, save_progress):
    model_written = model_file.stat().st_mtime
    net = load_model(model_file)
    found = train.find_images(data, lambda: save_progress(reading=True))
    entry["images"] = {name: len(found[name]) for name in train.CLASSES}
    if last_trained_images(model_file.parent) not in (None, entry["images"]):
        train.log("Warning: the images have changed since the last training, "
                  "so some test images may have been used in that training.")
    train_items, test_items = train.split(found, random.Random(0))
    train.log(f"Test only: scoring {model_file.name} on {len(train_items)} training images "
              f"and {len(test_items)} test images. Nothing is trained.")
    entry["training_result"] = train.training_result(net, train_items, save_progress)
    scores = train.score(net, test_items, lambda step, steps: save_progress(measuring="test", step=step, steps=steps))
    entry.update(train.report(test_items, scores, data))
    fill_in(model_file, model_written, entry["images"], entry["training_result"])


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
