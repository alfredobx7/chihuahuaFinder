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

# Uppdelningen: samma hund på en sida, ungefär 20 % till test, båda klasserna i båda delarna.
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

# Bilder i train_only hamnar aldrig i testet, och räknas inte in i testets 20 %.
extra = {k: v + [P(f"{k}/train_only/s{i}.jpg") for i in range(500)] for k, v in found.items()}
for seed in range(5):
    tr, te = train.split(extra, random.Random(seed))
    assert not any("train_only" in p.parts for p, _ in te) and 15 <= len(te) <= 40 and len(tr) + len(te) == 1200

# Inläsningen: kopior hoppas över, samma bild i båda mapparna stoppar, EPS öppnas aldrig.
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
print("OK")
