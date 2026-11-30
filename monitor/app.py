import hmac
import os
import secrets
import threading
import time

from flask import Flask, abort, jsonify, redirect, request, send_from_directory

from model.network import ROOT
from monitor import terminal
from monitor.live import STOP_NAME
from monitor.runs import FiniteJSONProvider, live_from_text

DATA = ROOT / "data"
PROGRESS_FILE = ROOT / "progress.json"
STOP_FILE = ROOT / STOP_NAME
KEY_FILE = ROOT / "monitor.key"
MIN_KEY_LENGTH = 32
SHORT_KEY = f"{KEY_FILE.name} is empty or too short. Delete it and start again, and a new key is made."

app = Flask(__name__)
app.json = FiniteJSONProvider(app)
lock = threading.Lock()
job = None


def secret_key():
    try:
        with KEY_FILE.open("x", encoding="utf-8") as f:
            f.write(secrets.token_urlsafe(32))
    except FileExistsError:
        pass
    key = KEY_FILE.read_text(encoding="utf-8").strip()
    if len(key) < MIN_KEY_LENGTH:
        raise SystemExit(SHORT_KEY)
    return key


KEY = secret_key()


def key_matches(given):
    return len(KEY) >= MIN_KEY_LENGTH and hmac.compare_digest(given.encode(), KEY.encode())


@app.before_request
def only_with_key():
    given = request.args.get("key") or request.cookies.get("key") or ""
    if not key_matches(given):
        abort(404)
    if request.method == "POST" and request.headers.get("X-Chihuahua") != "1":
        abort(403)


@app.after_request
def remember_key(response):
    if key_matches(request.args.get("key", "")):
        response.set_cookie("key", KEY, httponly=True, samesite="Strict", max_age=365 * 24 * 3600)
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def progress_is_fresh():
    live = live_from_text(PROGRESS_FILE.read_text(encoding="utf-8", errors="replace"))
    if live is None:
        raise ValueError(f"{PROGRESS_FILE.name} could not be read")
    return time.time() - live["updated"] < terminal.SECONDS_BEFORE_STALLED


def busy():
    try:
        return progress_is_fresh()
    except (OSError, ValueError):
        return job is not None and job.poll() is None


def stoppable():
    try:
        return progress_is_fresh()
    except (OSError, ValueError):
        return False


@app.get("/")
def index():
    return redirect("/monitor")


@app.get("/monitor")
def monitor():
    return send_from_directory(app.root_path, "monitor.html")


@app.get("/monitor/data")
def monitor_data():
    return jsonify(terminal.dashboard_data())


def start_job(test_only):
    global job
    with lock:
        if busy():
            return jsonify(error="A training or test is already running."), 409
        try:
            job = terminal.start_training(test_only=test_only)
        except ValueError as e:
            return jsonify(error=str(e)), 409
    return jsonify(message="Test started." if test_only else "Training started.")


@app.post("/train")
def start_training():
    return start_job(test_only=False)


@app.post("/test")
def start_test():
    return start_job(test_only=True)


@app.post("/stop")
def stop():
    with lock:
        if not stoppable():
            return jsonify(error="Nothing is running."), 409
        STOP_FILE.write_text("", encoding="utf-8")
    return jsonify(message="Stopping. The run ends within a few seconds and chihuahua.pt keeps the model it had.")


@app.post("/publish")
def publish():
    try:
        return jsonify(message=f"Published run {terminal.publish(terminal.load())}. The public page uses it from the next photo.")
    except (ValueError, OSError) as e:
        return jsonify(error=f"Not published: {e}"), 409


@app.get("/image/<path:name>")
def image(name):
    return send_from_directory(DATA, name)


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        print(f"\n  Training monitor: http://127.0.0.1:5000/monitor?key={KEY}\n", flush=True)
    app.run(host="127.0.0.1", port=5000, use_reloader=True)
