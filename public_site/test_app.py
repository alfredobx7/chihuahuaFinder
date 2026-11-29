"""Kör: python test_public_app.py"""
import io
from pathlib import Path

from PIL import Image

from public_site import app as public_app

public_app.MODEL_FILE = Path(__file__)  # finns alltid, så testet når bildkontrollen
public_app.current_model = lambda: None
public_app.predict = lambda net, img: 0.9
client = public_app.app.test_client()


def send(content):
    return client.post("/predict", data={"image": (io.BytesIO(content), "a.jpg")})


def picture(fmt, size=(20, 20)):
    out = io.BytesIO()
    Image.new("RGB", size).save(out, fmt)
    return out.getvalue()


assert send(picture("JPEG")).json == {"chihuahua": True, "probability": 0.9}
assert send(b"not an image").status_code == 400
assert send(picture("GIF")).status_code == 400
assert "too many pixels" in send(picture("PNG", (6000, 6000))).json["error"]
assert send(picture("PNG", (4000, 4000))).status_code == 200  # 16 MP går
assert send(b"0" * 16_000_000).status_code == 413
assert client.post("/predict").status_code == 400
for path in ("/train", "/history", "/feedback", "/image/a.jpg"):
    assert client.get(path).status_code == 404  # inget från träningssidan
public_app.MODEL_FILE = Path("missing")
assert send(picture("JPEG")).status_code == 503
print("OK")
