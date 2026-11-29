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

# Träningsdashboarden.
app.PROGRESS_FILE = tmp / "progress.json"
client, H = app.app.test_client(), {"X-Chihuahua": "1"}
# Utan nyckel finns ingenting, inte ens sidan.
for path in ("/", "/monitor", "/monitor/data", "/image/chihuahua/a.jpg", "/static/monitor.js"):
    assert client.get(path).status_code == 404, path
assert client.get("/monitor?key=fel").status_code == 404
assert client.post("/train", headers=H).status_code == 404
# Med nyckeln i länken sätts en kaka, och sedan fungerar allt utan nyckel i adressen.
first = client.get("/monitor?key=" + app.KEY)
assert first.status_code == 200 and "HttpOnly" in first.headers["Set-Cookie"] and "SameSite=Strict" in first.headers["Set-Cookie"]
assert client.get("/monitor/data").status_code == 200 and first.headers["Referrer-Policy"] == "no-referrer"
assert client.get("/").headers["Location"] == "/monitor"
assert app.secret_key() == app.KEY  # en befintlig nyckel skrivs aldrig över
assert client.post("/train").status_code == 403  # utan rubriken
app.PROGRESS_FILE.write_text(json.dumps({"updated": time.time()}))
assert client.post("/train", headers=H).status_code == 409  # ingen andra träning
app.PROGRESS_FILE.unlink()
for gone in ("/predict", "/feedback"):
    assert client.post(gone, headers=H).status_code in (404, 405), gone  # gamla sidan är borta
print("OK")
