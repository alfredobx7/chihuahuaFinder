"""Träningsdashboarden. Kör: python app.py och öppna länken med nyckel som skrivs ut."""
import hmac
import json
import os
import secrets
import threading
import time

from flask import Flask, abort, jsonify, redirect, request, send_from_directory

from model.network import ROOT
from monitor import terminal

DATA = ROOT / "data"
PROGRESS_FILE = ROOT / "progress.json"
KEY_FILE = ROOT / "monitor.key"

app = Flask(__name__)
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
    # varken starta träning eller publicera.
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


@app.get("/")
def index():
    return redirect("/monitor")


@app.get("/monitor")
def monitor():
    return send_from_directory(app.root_path, "monitor.html")


@app.get("/monitor/data")
def monitor_data():
    return jsonify(terminal.dashboard_data())


@app.post("/train")
def start_training():
    global training
    with lock:
        if busy():
            return jsonify(error="A training is already running."), 409
        # Egen process, så sidan svarar under träningen.
        training = terminal.start_training()
    return jsonify(message="Training started.")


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


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":  # skrivs en gång, inte av båda processerna
        print(f"\n  Training monitor: http://127.0.0.1:5000/monitor?key={KEY}\n", flush=True)
    # Bara den här datorn; utifrån nås den via en tunnel, och då skyddar nyckeln.
    app.run(host="127.0.0.1", port=5000, use_reloader=True)
