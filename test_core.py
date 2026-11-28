"""Tester för uppdelning, bildkontroll, rätt/fel-sparning och sortering. Kör: python test_core.py"""
import io
import json
import random
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image

import app
import model
import sort_images
import train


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

# Rätt/fel-sparningen.
app.DATA, app.PROGRESS_FILE = tmp / "web", tmp / "progress.json"
client, H = app.app.test_client(), {"X-Chihuahua": "1"}
# Utan nyckel finns ingenting, inte ens sidan.
for path in ("/", "/monitor", "/monitor/data", "/history", "/train", "/image/chihuahua/a.jpg", "/static/monitor.js"):
    assert client.get(path).status_code == 404, path
assert client.get("/monitor?key=fel").status_code == 404
assert client.post("/train", headers=H).status_code == 404
# Med nyckeln i länken sätts en kaka, och sedan fungerar allt utan nyckel i adressen.
first = client.get("/monitor?key=" + app.KEY)
assert first.status_code == 200 and "HttpOnly" in first.headers["Set-Cookie"] and "SameSite=Strict" in first.headers["Set-Cookie"]
assert client.get("/monitor/data").status_code == 200 and first.headers["Referrer-Policy"] == "no-referrer"
assert app.secret_key() == app.KEY  # en befintlig nyckel skrivs aldrig över


def judge(content, label):
    return client.post("/feedback", data={"image": (io.BytesIO(content), "a"), "label": label}, headers=H)


img = picture((5, 6, 7))
assert client.post("/feedback", data={"label": "chihuahua"}).status_code == 403  # utan rubriken
assert judge(img, "../x").status_code == 400 and judge(b"nej", "chihuahua").status_code == 400
assert judge(picture((0, 0, 0), "GIF"), "chihuahua").status_code == 400
assert judge(img, "chihuahua").status_code == judge(img, "chihuahua").status_code == 200
assert len(list(app.DATA.rglob("web-*"))) == 1  # två klick, en fil
app.PROGRESS_FILE.write_text(json.dumps({"updated": time.time()}))
assert judge(img, "inte_chihuahua").status_code == 409  # flyttas inte under träning
assert client.post("/train", headers=H).status_code == 409  # ingen andra träning
app.PROGRESS_FILE.unlink()
assert judge(img, "inte_chihuahua").status_code == 200
assert [p.parent.name for p in app.DATA.rglob("web-*")] == ["inte_chihuahua"]
(app.DATA / "chihuahua/egen.jpg").write_bytes(picture((8, 8, 8)))
assert judge(picture((8, 8, 8)), "inte_chihuahua").status_code == 409  # egen bild flyttas aldrig

# Sorteringen: facit ur namnet, och samma namn två gånger stoppar.
chosen = sort_images.choose(["chihuahua_1.jpg", "Sphynx_2.jpg", "IMG.jpg", "pug_3.png"], None)
assert chosen == {"chihuahua_1.jpg": "chihuahua", "Sphynx_2.jpg": "inte_chihuahua", "pug_3.png": "inte_chihuahua"}
assert len(sort_images.choose([f"pug_{i}.jpg" for i in range(50)], 6)) == 6
src = tmp / "src"
for sub, color in (("a", 1), ("b", 2)):
    (src / sub).mkdir(parents=True)
    (src / sub / "chihuahua_1.jpg").write_bytes(picture((color,) * 3))
sys.argv = ["sort_images.py", str(src), "--data", str(tmp / "out")]
try:
    sort_images.main()
    raise AssertionError("samma namn passerade")
except SystemExit as e:
    assert "flera gånger" in str(e)
print("OK")
