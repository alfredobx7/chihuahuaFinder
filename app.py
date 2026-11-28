"""Träningens webbsidor. Kör: python app.py och öppna länken med nyckel som skrivs ut."""
import hashlib
import hmac
import io
import json
import os
import secrets
import threading
import time

from flask import Flask, abort, jsonify, request, send_from_directory
from PIL import Image

import terminal
from model import MODEL_FILE, ROOT, load_image, load_model, predict

DATA = ROOT / "data"
LOG_FILE = ROOT / "train.log"
PROGRESS_FILE = ROOT / "progress.json"
FOLDERS = ("chihuahua", "inte_chihuahua")
SUFFIX = {"JPEG": ".jpg", "MPO": ".jpg",  # MPO: JPEG från många mobiler
           "PNG": ".png", "WEBP": ".webp", "BMP": ".bmp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
KEY_FILE = ROOT / "monitor.key"
cache = {}
lock = threading.Lock()
training = None  # den senaste träningsprocessen


def secret_key():
    """Nyckeln i länken. Ny nyckel: radera monitor.key och starta om."""
    try:
        with KEY_FILE.open("x", encoding="utf-8") as f:  # "x": skriv aldrig över en befintlig nyckel
            f.write(secrets.token_urlsafe(32))
    except FileExistsError:
        pass
    return KEY_FILE.read_text(encoding="utf-8").strip()


KEY = secret_key()


@app.before_request
def only_with_key():
    # Sidan ska kunna nås via en tunnel utan inloggning, så nyckeln är det enda skyddet.
    # Den kommer från länken första gången och sedan från en kaka, så sidan behöver inte ändras.
    given = request.args.get("key") or request.cookies.get("key") or ""
    if not hmac.compare_digest(given.encode(), KEY.encode()):
        abort(404)  # 404 och inte 403: utan nyckel ska det inte synas att sidan finns
    # En annan webbplats kan inte skicka den här rubriken hit, så den kan
    # varken spara bilder eller starta träning.
    if request.method == "POST" and request.headers.get("X-Chihuahua") != "1":
        abort(403)


@app.after_request
def remember_key(response):
    if hmac.compare_digest(request.args.get("key", "").encode(), KEY.encode()):  # bara en giltig nyckel
        # SameSite=Strict: kakan följer aldrig med när en annan webbplats skickar hit.
        response.set_cookie("key", KEY, httponly=True, samesite="Strict", max_age=365 * 24 * 3600)
    # Nyckeln i adressen ska inte skickas vidare till andra webbplatser.
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def busy():
    """Pågår en träning? Läses från disk, så det gäller även efter omstart och från terminalen."""
    try:
        return time.time() - json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))["updated"] < terminal.SILENT
    except (OSError, ValueError, KeyError):
        return training is not None and training.poll() is None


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
            # Typen tas ur innehållet, för filnamnet bestäms av den som skickar.
            suffix = SUFFIX[img.format]
    except Exception:
        return jsonify(error="Bilden kan inte sparas (jpg, png, webp eller bmp krävs)."), 400

    digest = hashlib.sha256(content).hexdigest()
    target = DATA / label / f"web-{digest[:16]}{suffix}"
    other = DATA / next(f for f in FOLDERS if f != label) / target.name
    # Samma bild i båda mapparna ger motsägande facit och stoppar träningen, så sök före sparning.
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
        if other.exists() and busy():
            # Träningen har redan listat bilden; flyttas den kraschar träningen.
            return jsonify(error="Träning pågår. Ändra svaret när den är klar."), 409
        if other.exists():  # användaren ändrade sig
            other.replace(target)
        else:
            target.write_bytes(content)
    return jsonify(message=f"Sparad i {label}.")


@app.post("/train")
def start_training():
    global training
    with lock:
        if busy():
            return jsonify(error="Träning pågår redan."), 409
        # Egen process, så sidan svarar under träningen.
        training = terminal.start_training()
    return jsonify(message="Träningen startade.")


@app.get("/train")
def training_status():
    if training is None:
        return jsonify(running=False, log="")
    code = training.poll()
    log = LOG_FILE.read_text(encoding="utf-8", errors="replace")
    return jsonify(running=code is None, failed=code not in (None, 0), log=log[-6000:])


@app.get("/history")
def history():
    """Alla träningar, nyast först, och hur många bilder som finns nu."""
    runs = [run for run in terminal.load() if "now" not in run]
    images = {f: sum(p.is_file() and p.name != ".gitkeep" for p in (DATA / f).rglob("*"))
              for f in FOLDERS}
    return jsonify(runs=runs[::-1], images=images)


@app.get("/monitor")
def monitor():
    return send_from_directory(ROOT, "monitor.html")


@app.get("/monitor/data")
def monitor_data():
    """Samma körningar och samma beräkningar som i terminal.py."""
    runs = terminal.load()
    # Räknas här och inte i webbläsaren, så sidan och terminalen aldrig visar olika siffror.
    for run in runs:
        for result in [run] * terminal.finished(run) + run.get("epochs", []):
            result["metrics"] = terminal.metrics(result)
    record = terminal.published()
    return jsonify(runs=runs, goal=terminal.GOAL, published=record and {**record, "number": terminal.number_of(runs, record)},
                   status=terminal.ANSI.sub("", " ".join(terminal.status(runs[-1], 0)[:1])) if runs else "")


@app.post("/publish")
def publish():
    """Samma publicering som P i terminal.py, med samma spärrar."""
    try:
        return jsonify(message=f"Published run {terminal.publish(terminal.load())}. The public page uses it from the next photo.")
    except (ValueError, OSError) as e:
        return jsonify(error=f"Not published: {e}"), 409


@app.get("/image/<path:name>")
def image(name):
    return send_from_directory(DATA, name)


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Bilden är för stor (max 20 MB)."), 413


if __name__ == "__main__":
    # shortcut: en omstart mitt i en träning tappar loggen på den här sidan (träningen
    # fortsätter och syns på /monitor), skicka loggen via progress.json om det stör.
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":  # skrivs en gång, inte av båda processerna
        print(f"\n  Training monitor: http://127.0.0.1:5000/monitor?key={KEY}\n", flush=True)
    # Bara den här datorn; utifrån nås den via en tunnel, och då skyddar nyckeln.
    app.run(host="127.0.0.1", port=5000, use_reloader=True)
