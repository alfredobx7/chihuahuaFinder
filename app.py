"""Lokal webbsida. Kör: python app.py och öppna http://127.0.0.1:5000"""
import hashlib
import io
import os
import subprocess
import sys
import threading

from flask import Flask, abort, jsonify, request, send_from_directory
from PIL import Image

from model import MODEL_FILE, ROOT, load_image, load_model, predict

DATA = ROOT / "data"
LOG_FILE = ROOT / "train.log"
FOLDERS = ("chihuahua", "inte_chihuahua")
SUFFIX = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "BMP": ".bmp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
app.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]
cache = {}
lock = threading.Lock()
training = None  # den senaste träningsprocessen


@app.before_request
def only_our_page():
    # En annan webbplats kan inte skicka den här rubriken hit, så den kan
    # varken spara bilder eller starta träning.
    if request.method == "POST" and request.headers.get("X-Chihuahua") != "1":
        abort(403)


def current_model():
    """Laddar modellen, och laddar om den när den tränats om."""
    changed = MODEL_FILE.stat().st_mtime
    if cache.get("changed") != changed:
        cache.update(net=load_model(), changed=changed)
    return cache["net"]


@app.get("/")
def index():
    return send_from_directory(ROOT, "index.html")


@app.post("/predict")
def classify():
    if not MODEL_FILE.exists():
        return jsonify(error="Ingen modell ännu. Säg vad bilden är, så sparas den.", no_model=True), 503
    file = request.files.get("image")
    if file is None:
        return jsonify(error="Ingen bild skickades."), 400
    try:
        img = load_image(file.stream)
    except Exception:
        return jsonify(error="Filen gick inte att läsa som en bild."), 400
    p = predict(current_model(), img)
    return jsonify(chihuahua=p >= 0.5, probability=p)


@app.post("/feedback")
def feedback():
    """Sparar bilden i mappen för det svar användaren sagt är rätt."""
    file, label = request.files.get("image"), request.form.get("label")
    if file is None or label not in FOLDERS:
        return jsonify(error="Bild eller svar saknas."), 400
    content = file.read()
    try:
        load_image(io.BytesIO(content))
        with Image.open(io.BytesIO(content)) as img:
            suffix = SUFFIX[img.format]
    except Exception:
        return jsonify(error="Bilden kan inte sparas (jpg, png, webp eller bmp krävs)."), 400

    digest = hashlib.sha256(content).hexdigest()
    target = DATA / label / f"web-{digest[:16]}{suffix}"
    other = DATA / next(f for f in FOLDERS if f != label) / target.name
    with lock:
        for path in DATA.rglob("*"):
            if path in (target, other) or not path.is_file() or path.stat().st_size != len(content):
                continue
            if hashlib.sha256(path.read_bytes()).hexdigest() == digest:
                folder = path.relative_to(DATA).parts[0]
                if folder == label:
                    return jsonify(message="Bilden fanns redan.")
                return jsonify(error=f"Bilden ligger redan i {folder} ({path.name}). Flytta den för hand."), 409
        target.parent.mkdir(parents=True, exist_ok=True)
        if other.exists():  # användaren ändrade sig
            other.replace(target)
        else:
            target.write_bytes(content)
    return jsonify(message=f"Sparad i {label}.")


@app.post("/train")
def start_training():
    global training
    with lock:
        if training and training.poll() is None:
            return jsonify(error="Träning pågår redan."), 409
        with LOG_FILE.open("wb") as log:
            training = subprocess.Popen(
                [sys.executable, "-u", str(ROOT / "train.py")], cwd=ROOT,
                stdout=log, stderr=subprocess.STDOUT,
                env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return jsonify(message="Träningen startade.")


@app.get("/train")
def training_status():
    if training is None:
        return jsonify(running=False, log="")
    code = training.poll()
    log = LOG_FILE.read_text(encoding="utf-8", errors="replace")
    return jsonify(running=code is None, failed=code not in (None, 0), log=log[-6000:])


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Bilden är för stor (max 20 MB)."), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
