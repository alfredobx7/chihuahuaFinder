"""Publik sida: bara bild in, svar ut. Ingen träning och inga sparade bilder.

Kör: python public_app.py och öppna http://127.0.0.1:8000
"""
import io
import threading

from flask import Flask, jsonify, request, send_from_directory
from PIL import Image

from model.network import ROOT, load_image, load_model, predict

# Den låsta modellen. Ändras bara när någon trycker P i terminal.py, aldrig av en träning.
MODEL_FILE = ROOT / "published.pt"

# En liten fil kan packas upp till en enorm bild. Pillow vägrar över dubbla gränsen,
# alltså 32 miljoner pixlar: nog för 24 MP mobilfoton.
Image.MAX_IMAGE_PIXELS = 16_000_000
# Högst två bilder packas upp samtidigt, så många besökare inte kan fylla minnet.
working = threading.BoundedSemaphore(2)

# Egen app i stället för en inloggning i app.py: det som inte finns här kan inte nås utifrån.
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024
cache = {}


def current_model():
    """Laddar modellen, och laddar om den när den tränats om."""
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
    with working:
        try:
            img = load_image(io.BytesIO(content))
        except Image.DecompressionBombError:
            return jsonify(error="That photo has too many pixels. Use a smaller version."), 400
        except Exception:
            return jsonify(error="That photo could not be read. Use a JPG, PNG, WebP or BMP file."), 400
        p = predict(current_model(), img)
    return jsonify(chihuahua=p >= 0.5, probability=p)


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="That photo is too large. The limit is 15 MB."), 413


if __name__ == "__main__":
    from waitress import serve  # Flasks egen server är bara gjord för utveckling
    serve(app, host="127.0.0.1", port=8000, threads=4)
