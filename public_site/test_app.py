import io
from pathlib import Path

from PIL import Image

from public_site import app as public_app

public_app.MODEL_FILE = Path(__file__)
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
assert "too many pixels" in send(picture("PNG", (4001, 4000))).json["error"]
assert send(picture("PNG", (4000, 4000))).status_code == 200
assert send(b"0" * 16_000_000).status_code == 413
assert client.post("/predict").status_code == 400
for path in ("/train", "/history", "/feedback", "/image/a.jpg"):
    assert client.get(path).status_code == 404
page = client.get("/game/")
assert page.status_code == 200 and b"Chihuahua Run" in page.data
assert client.get("/game").status_code in (301, 308)
for script in ("engine.js", "main.js", "scenery.js", "landscapes.js", "dog.js", "dog_painter.js", "clothes.js", "obstacles.js"):
    assert client.get(f"/game/{script}").mimetype == "text/javascript", script
assert client.get("/game/game.css").mimetype == "text/css"
assert page.headers["X-Content-Type-Options"] == "nosniff"
for blocked in ("/game/test_engine.js", "/game/Test_engine.js", "/game/TEST_engine.js", "/game/./test_engine.js",
                "/game/engine.JS", "/game/../public_site/app.py", "/game/..%2Fpublic_site%2Fapp.py", "/game/missing.js"):
    assert client.get(blocked).status_code == 404, blocked
assert b'href="game/"' in client.get("/").data
public_app.MODEL_FILE = Path("missing")
assert send(picture("JPEG")).status_code == 503
print("OK")
