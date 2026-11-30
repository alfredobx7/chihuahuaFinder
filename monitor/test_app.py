import io
import json
import tempfile
import time
from pathlib import Path

from PIL import Image

from monitor import app


def picture(color, fmt="JPEG"):
    out = io.BytesIO()
    Image.new("RGB", (20, 20), color).save(out, fmt)
    return out.getvalue()


tmp = Path(tempfile.mkdtemp())

app.PROGRESS_FILE = tmp / "progress.json"
client, H = app.app.test_client(), {"X-Chihuahua": "1"}
for path in ("/", "/monitor", "/monitor/data", "/image/chihuahua/a.jpg", "/static/monitor.js"):
    assert client.get(path).status_code == 404, path
assert client.get("/monitor?key=fel").status_code == 404
assert client.post("/train", headers=H).status_code == 404
first = client.get("/monitor?key=" + app.KEY)
assert first.status_code == 200 and "HttpOnly" in first.headers["Set-Cookie"] and "SameSite=Strict" in first.headers["Set-Cookie"]
assert client.get("/monitor/data").status_code == 200 and first.headers["Referrer-Policy"] == "no-referrer"
index_terms = [term for _, entries in client.get("/monitor/data").json["glossary"] for term, _ in entries]
assert {"Right", "Chihuahuas right", "Chihuahuas missed", "Yes correct", "Training and Test", "Loss, Last loss"} <= set(index_terms)
assert b'id="index"' in client.get("/monitor").data
assert b"function chart(" in client.get("/static/chart.js").data
assert client.get("/").headers["Location"] == "/monitor"
assert app.secret_key() == app.KEY
real_key_file, real_key = app.KEY_FILE, app.KEY
for short in ("", "   \n", "abc"):
    app.KEY_FILE = tmp / "short.key"
    app.KEY_FILE.write_text(short)
    try:
        app.secret_key()
        raise AssertionError(f"accepted the key {short!r}")
    except SystemExit as e:
        assert str(e) == app.SHORT_KEY
app.KEY_FILE = tmp / "new.key"
assert len(app.secret_key()) >= app.MIN_KEY_LENGTH
app.KEY_FILE, app.KEY = real_key_file, ""
assert not app.key_matches("") and client.get("/monitor").status_code == 404
app.KEY = real_key
try:
    app.app.json.dumps({"loss": float("nan")})
    raise AssertionError("NaN reached the browser")
except ValueError:
    pass
assert client.post("/train").status_code == 403
app.STOP_FILE = tmp / "stop.request"
assert client.post("/stop").status_code == 403
nothing = client.post("/stop", headers=H)
assert nothing.status_code == 409 and not app.STOP_FILE.exists()
LIVE = {"time": "2026-01-01T10:00:00+01:00", "now": {}}
app.PROGRESS_FILE.write_text(json.dumps({**LIVE, "updated": time.time()}))
assert client.post("/train", headers=H).status_code == 409
assert client.post("/test", headers=H).status_code == 409
assert client.post("/stop", headers=H).status_code == 200 and app.STOP_FILE.exists()
app.STOP_FILE.unlink()
app.PROGRESS_FILE.write_text(json.dumps({**LIVE, "updated": 0}))
for unreadable in ('{"updated": "soon"}', "null", '{"time": "x", "now": {}, "updated": NaN}'):
    app.PROGRESS_FILE.write_text(unreadable)
    assert client.post("/stop", headers=H).status_code == 409 and app.busy() is False
    assert client.get("/monitor/data").status_code == 200
assert client.post("/stop", headers=H).status_code == 409 and not app.STOP_FILE.exists()
app.STOP_FILE.write_text("")
assert b'id="stopButton"' in client.get("/monitor").data and b"function showLive(" in client.get("/static/live.js").data
app.STOP_FILE.unlink()
app.PROGRESS_FILE.unlink()
assert client.post("/test").status_code == 403
real_start = app.terminal.start_training
app.terminal.start_training = lambda test_only: real_start(tmp, test_only=test_only)
missing = client.post("/test", headers=H)
assert missing.status_code == 409 and "chihuahua.pt is missing" in missing.json["error"]
assert not (tmp / "progress.json").exists()
app.terminal.start_training = real_start
for gone in ("/predict", "/feedback"):
    assert client.post(gone, headers=H).status_code in (404, 405), gone
print("OK")
