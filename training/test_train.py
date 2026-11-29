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


def training_run(entry, save_progress):
    train.log("chihuahua: 3 bilder")
    train.log("Resultat på testbilder", "test")
    train.log("Modellen sparad")


train.recorded(model_file, training_run)
run = history()[-1]
assert run["log"] == "chihuahua: 3 bilder\nResultat på testbilder\nModellen sparad"
assert run["logs"] == {"training": "chihuahua: 3 bilder\nModellen sparad", "test": "Resultat på testbilder"}
print("OK")
