import io
import random
import tempfile
from pathlib import Path

from PIL import Image

from model import network as model
from training import train


def picture(color, fmt="JPEG"):
    out = io.BytesIO()
    Image.new("RGB", (20, 20), color).save(out, fmt)
    return out.getvalue()


tmp = Path(tempfile.mkdtemp())

P = Path
assert train.group_of(P("bella__1.jpg")) == train.group_of(P("Bella__22.png")) == "bella"
assert train.group_of(P("n02085620_1.jpg")) != train.group_of(P("n02085620_2.jpg"))
found = {"chihuahua": [P(f"bella__{i}.jpg") for i in range(30)] + [P(f"c{i}.jpg") for i in range(70)],
         "inte_chihuahua": [P(f"x{i}.jpg") for i in range(100)]}
for seed in range(20):
    tr, te = train.split(found, random.Random(seed))
    groups = lambda items: {(label, train.group_of(p)) for p, label in items}
    assert not groups(tr) & groups(te) and len(tr) + len(te) == 200
    assert {label for _, label in te} == {0, 1} and 15 <= len(te) <= 40

extra = {k: v + [P(f"{k}/train_only/s{i}.jpg") for i in range(500)] for k, v in found.items()}
for seed in range(5):
    tr, te = train.split(extra, random.Random(seed))
    assert not any("train_only" in p.parts for p, _ in te) and 15 <= len(te) <= 40 and len(tr) + len(te) == 1200

data = tmp / "data"
for name in train.CLASSES:
    (data / name).mkdir(parents=True)
(data / "chihuahua/a.jpg").write_bytes(picture((1, 2, 3)))
(data / "chihuahua/b.jpg").write_bytes(picture((1, 2, 3)))
(data / "chihuahua/eps.jpg").write_bytes(b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 9 9\nshowpage\n")
(data / "inte_chihuahua/c.jpg").write_bytes(picture((9, 9, 9)))
assert {k: len(v) for k, v in train.find_images(data).items()} == {"inte_chihuahua": 1, "chihuahua": 1}
try:
    model.load_image(data / "chihuahua/eps.jpg")
    raise AssertionError("EPS öppnades")
except Exception as e:
    assert "Ghostscript" not in str(e)
(data / "inte_chihuahua/d.jpg").write_bytes(picture((1, 2, 3)))
try:
    train.find_images(data)
    raise AssertionError("samma bild i båda mapparna passerade")
except SystemExit:
    pass

import json
import sys

import torch

from monitor import terminal
from training import test_only

home = tmp / "project"
fixture = home / "data"
for name, colors in (("chihuahua", [(200, 0, 0), (210, 0, 0), (220, 0, 0)]), ("inte_chihuahua", [(0, 0, 200), (0, 0, 210), (0, 0, 220)])):
    (fixture / name).mkdir(parents=True)
    for i, color in enumerate(colors):
        (fixture / name / f"{name}_{i}.png").write_bytes(picture(color, "PNG"))
model_file = home / "chihuahua.pt"
updates = []
train.IMAGES_PER_PROGRESS_UPDATE = 2
train.find_images(fixture, lambda: updates.append(1))
assert len(updates) == 2
train.IMAGES_PER_PROGRESS_UPDATE = 500


def history():
    return [json.loads(line) for line in (home / "history.jsonl").read_text(encoding="utf-8").splitlines()]


sys.argv = ["test_only", "--data", str(fixture), "--model", str(model_file)]
try:
    test_only.main()
    raise AssertionError("test only ran without a model")
except SystemExit as e:
    assert str(e) == terminal.MISSING_MODEL and not (home / "history.jsonl").exists()

net = model.build_model(pretrained=False)
items = [(path, train.CLASSES[path.parent.name]) for path in sorted(fixture.rglob("*.png"))]
train.log_lines.clear()
trained = train.training_result(net.eval(), items, lambda **now: None)
assert trained["tested"] == 6 and 0 <= trained["right"] <= 6
assert trained["real"] == sum(label for _, label in items) and 0 <= trained["found"] <= trained["real"]
assert [part for part, _ in train.log_lines] == ["training"] and "training images" in train.log_lines[0][1]

torch.save(net.state_dict(), model_file)
saved = model_file.read_bytes()
(home / "history.jsonl").write_text(json.dumps({"time": "2026-01-01T10:00:00+01:00", "trained": 4,
                                                "images": {"chihuahua": 9, "inte_chihuahua": 9}}) + "\n", encoding="utf-8")
test_only.main()
run = history()[-1]
assert run["kind"] == "test" and run["tested"] >= 2 and "trained" not in run and "losses" not in run
assert set(run["logs"]) == {"test"} and run["logs"]["test"] == run["log"] and "Resultat på testbilder" in run["log"]
assert "images have changed" in run["log"]
assert model_file.read_bytes() == saved and not (home / terminal.PUBLISHED_NAME).exists()
assert not (home / train.PROGRESS_NAME).exists()
assert set(run["training_result"]) == {"found", "real", "yes", "right", "tested"} and run["training_result"]["tested"] >= 2
assert "Training numbers: no finished training" in run["log"]

FIXTURE_IMAGES = {"inte_chihuahua": 3, "chihuahua": 3}
written = model_file.stat().st_mtime
before, after = "2000-01-01T10:00:00+01:00", "2999-01-01T10:00:00+01:00"
DONE = {"time": before, "images": FIXTURE_IMAGES, "tested": 2}
COUNTS = {"found": 1, "real": 2, "yes": 1, "right": 3, "tested": 4}
assert test_only.run_to_fill([DONE], written, FIXTURE_IMAGES)[0] == before
assert test_only.run_to_fill([DONE, {"time": after, "kind": "test", "tested": 2}], written, FIXTURE_IMAGES)[0] == before
assert test_only.run_to_fill([DONE, {"time": after, "error": "stopped"}], written, FIXTURE_IMAGES)[0] == before
assert test_only.run_to_fill([{**DONE, "training_result": {"right": 3, "tested": 4}}], written, FIXTURE_IMAGES)[0] == before
for runs, images, why in (([{**DONE, "training_result": COUNTS}], FIXTURE_IMAGES, "already has them"),
                          ([{**DONE, "time": after}], FIXTURE_IMAGES, "was not saved by"),
                          ([DONE, {"time": "2001-01-01T10:00:00+01:00", "error": "stopped"}], FIXTURE_IMAGES, "was not saved by"),
                          ([DONE], {"inte_chihuahua": 3, "chihuahua": 4}, "images have changed"),
                          ([{"time": before, "error": "stopped"}], FIXTURE_IMAGES, "no finished training")):
    run_time, reason = test_only.run_to_fill(runs, written, images)
    assert run_time is None and why in reason, reason

kept = '{"time": "x", "found": 1}\r\n{broken\r\n'
target = json.dumps(DONE, ensure_ascii=False)
filled = test_only.with_training_result(kept + target + "\r\n" + kept, before, COUNTS)
assert filled.startswith(kept) and filled.endswith(kept)
assert json.loads(filled.splitlines()[2]) == {**DONE, "training_result": COUNTS}
twice = test_only.with_training_result(f"{target}\n[1, 2]\n{target}\n", before, COUNTS).splitlines()
assert "training_result" in json.loads(twice[0]) and twice[1] == "[1, 2]" and twice[2] == target

train.log_lines.clear()
test_only.fill_in(home / "missing" / "chihuahua.pt", written, FIXTURE_IMAGES, COUNTS)
assert "could not update" in train.log_lines[-1][1]

old_test = json.dumps({"time": "2000-01-02T10:00:00+01:00", "kind": "test", "found": 1, "real": 1, "yes": 1, "right": 2, "tested": 2})
(home / "history.jsonl").write_bytes(f"{target}\r\n{old_test}\r\n".encode())
test_only.main()
lines = (home / "history.jsonl").read_bytes().split(b"\r\n")
assert lines[1] == old_test.encode() and len(lines) == 4 and lines[3] == b""
filled_run, measured = json.loads(lines[0]), json.loads(lines[2])
assert filled_run == {**DONE, "training_result": measured["training_result"]}
assert "Training numbers: added to the training from " + before in measured["log"]
test_only.main()
assert "already has them" in history()[-1]["log"]
assert json.loads((home / "history.jsonl").read_bytes().split(b"\r\n")[0]) == filled_run


def training_run(entry, save_progress):
    train.log("chihuahua: 3 bilder")
    train.log("Resultat på testbilder", "test")
    train.log("Modellen sparad")


train.recorded(model_file, training_run)
run = history()[-1]
assert run["log"] == "chihuahua: 3 bilder\nResultat på testbilder\nModellen sparad"
assert run["logs"] == {"training": "chihuahua: 3 bilder\nModellen sparad", "test": "Resultat på testbilder"}

from monitor.live import STOP_NAME, STOPPED

before_stop = model_file.read_bytes()
stop_request = home / STOP_NAME


def stopped_midway(entry, save_progress):
    save_progress(step=1, steps=2)
    stop_request.write_text("")
    save_progress(step=2, steps=2)
    raise AssertionError("kept going after the stop request")


try:
    train.recorded(model_file, stopped_midway)
    raise AssertionError("the stop request was ignored")
except train.StoppedByUser as e:
    assert str(e) == STOPPED
run = history()[-1]
assert run["error"] == STOPPED and "tested" not in run
assert model_file.read_bytes() == before_stop
assert not stop_request.exists() and not (home / train.PROGRESS_NAME).exists()
real_build, real_loss = train.build_model, train.nn.BCEWithLogitsLoss
train.build_model = lambda pretrained: real_build(pretrained=False)
train.nn.BCEWithLogitsLoss = lambda pos_weight: lambda guess, truth: (guess * 0).sum() + float("nan")
entry = {}
try:
    train.train_model(items, items, 1, entry, lambda **now: None)
    raise AssertionError("a NaN loss was trained on")
except train.TrainingDiverged as e:
    assert str(e) == train.DIVERGED and entry["losses"] == []
train.build_model, train.nn.BCEWithLogitsLoss = real_build, real_loss
print("OK")
