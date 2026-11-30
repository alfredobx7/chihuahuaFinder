import io
import re
import threading
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from PIL import Image

from model.network import ROOT, TooManyPixels, load_image, load_model, predict
from monitor.runs import FiniteJSONProvider

MODEL_FILE = ROOT / "published.pt"
GAME_FOLDER = ROOT / "game"
GAME_FILE_TYPES = {".js": "text/javascript", ".css": "text/css", ".html": "text/html"}
PUBLIC_GAME_FILE_NAME = re.compile(r"[a-z_]+\.(js|css|html)")

MAX_PIXELS = 16_000_000
MAX_PARALLEL_PREDICTIONS = 2
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
parallel_predictions = threading.BoundedSemaphore(MAX_PARALLEL_PREDICTIONS)

app = Flask(__name__)
app.json = FiniteJSONProvider(app)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
cache = {}


def current_model():
    changed = MODEL_FILE.stat().st_mtime
    if cache.get("changed") != changed:
        cache.update(net=load_model(MODEL_FILE), changed=changed)
    return cache["net"]


@app.get("/")
def index():
    return send_from_directory(app.root_path, "public.html")


@app.post("/predict")
def classify():
    if not MODEL_FILE.exists():
        return jsonify(error="The model is not ready yet. Please come back soon."), 503
    file = request.files.get("image")
    if file is None:
        return jsonify(error="No photo was sent."), 400
    content = file.read()
    with parallel_predictions:
        try:
            img = load_image(io.BytesIO(content), MAX_PIXELS)
        except (TooManyPixels, Image.DecompressionBombError):
            return jsonify(error="That photo has too many pixels. Use a smaller version."), 400
        except Exception:
            return jsonify(error="That photo could not be read. Use a JPG, PNG, WebP or BMP file."), 400
        p = predict(current_model(), img)
    return jsonify(chihuahua=p >= 0.5, probability=p)


@app.get("/game/")
@app.get("/game/<path:name>")
def game(name="index.html"):
    if not is_public_game_file(name):
        return jsonify(error="Not found."), 404
    response = send_from_directory(GAME_FOLDER, name)
    response.mimetype = GAME_FILE_TYPES[Path(name).suffix]
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def is_public_game_file(name):
    return bool(PUBLIC_GAME_FILE_NAME.fullmatch(name)) and not name.startswith("test_")


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="That photo is too large. The limit is 15 MB."), 413


if __name__ == "__main__":
    from waitress import serve
    serve(app, host="127.0.0.1", port=8000, threads=4)
