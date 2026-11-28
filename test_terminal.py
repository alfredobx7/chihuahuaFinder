"""Kör: python test_terminal.py"""
import json
import os
import tempfile
import time
from pathlib import Path

import terminal as t

OLD = {"time": "2026-01-01T10:00:00+01:00", "images": {"chihuahua": 10, "inte_chihuahua": 30}, "trained": 32,
       "losses": [0.5, 0.25], "found": 3, "real": 4, "yes": 6, "right": 4, "tested": 8, "seconds": None, "log": "a\x1b[2Jb",
       "wrong": [{"file": "inte_chihuahua/Sphynx_3.jpg", "score": 0.9}, {"file": "chihuahua/x_1.jpg", "score": 0.2}]}
NEW = {**OLD, "time": "2026-01-02T10:00:00+01:00", "yes": 0, "found": 0, "batch": 16, "learning_rate": 5e-4, "pos_weight": 3.0,
       "frozen": 90, "layers": {"0.weight": 10}, "planned": 2,
       "epochs": [{"seconds": 2.0, "steps": 2, "changed": {"0.weight": 0.05}, "found": 3, "real": 4, "yes": 6, "right": 4, "tested": 8}]}
FAILED = {"time": "2026-01-03T10:00:00+01:00", "error": "fel", "log": "", "seconds": 1}
LIVE = {"time": "2026-01-04T10:00:00+01:00", "now": {"reading": True}, "updated": time.time()}

m = t.metrics(OLD)
assert (m["found"], m["correct"], m["right"], m["missed"], m["false_yes"]) == (75, 50, 50, 1, 3)
assert t.metrics(NEW)["correct"] is None  # inga ja-svar: inget att dela med
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    assert t.load(d) == []
    (d / "history.jsonl").write_text(json.dumps(OLD) + "\n{avbruten\n" + json.dumps(FAILED) + "\n", encoding="utf-8")
    (d / "progress.json").write_text(json.dumps(LIVE), encoding="utf-8")
    assert [r["time"] for r in t.load(d)] == [OLD["time"], FAILED["time"], LIVE["time"]]
    (d / "progress.json").write_text(json.dumps({**LIVE, "time": OLD["time"]}), encoding="utf-8")
    assert len(t.load(d)) == 2  # en färdig träning visas inte två gånger
for top in (0.003, 0.024, 0.277, 1, 9.9, 12.2, 350):
    step, steps = t.scale(top)
    assert step * steps >= top - 1e-9 and 1 <= steps <= 10
percent_axis = [t.ANSI.sub("", x) for x in t.chart([("a", "●", [87.0, 99.0])], 80, " %")]
assert "100 %" in percent_axis[0] and percent_axis[20].strip().startswith("0 %")
runs = [OLD, NEW, FAILED, LIVE]
for width, height in ((40, 12), (80, 24), (200, 60)):
    for pick in range(len(runs)):
        for tab in range(len(t.TABS)):
            lines, _ = t.frame(runs, pick, tab, 999, width, height)
            assert len(lines) <= height and all(len(t.ANSI.sub("", x)) < width for x in lines)
            assert not any("\x1b[2J" in x for x in lines)  # loggen får inte styra terminalen
assert t.frame([], 0, 0, 0, 80, 24)
lines = [t.ANSI.sub("", x) for x in t.overview([OLD, FAILED, NEW], 0, 80)]
axis = lines[lines.index(next(x for x in lines if x.strip().startswith("└"))) + 1]
assert axis.split() == ["1", "3"]  # samma nummer som i tabellen
many = {**OLD, "wrong": [{"file": "inte_chihuahua/a_1.jpg", "score": 0.9}] * 300}
assert t.ANSI.sub("", t.clip([x for x in t.errors(many, 100) if "█" in x][0], 99)).rstrip().endswith("300")
(Path(tempfile.gettempdir()) / "h").mkdir(exist_ok=True)
(Path(tempfile.gettempdir()) / "h" / "history.jsonl").write_bytes(json.dumps(OLD).encode() + b"\n" + '{"x":"å'.encode()[:-1])
assert len(t.load(Path(tempfile.gettempdir()) / "h")) == 1  # en halv rad döljer inte resten
assert any("not saved" in x.lower() for x in t.adjustments(OLD, 80))
assert "Stopped" in t.status({**LIVE, "updated": 0}, 80)[0]
# Publicera: kopierar, sparar vilken körning, vägrar under träning och med gammal modellfil.
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    try:
        t.publish([OLD], d)
        raise AssertionError("publicerade utan modellfil")
    except ValueError:
        pass
    (d / t.MODEL_NAME).write_bytes(b"model 1")
    assert t.publish([OLD, FAILED], d) == 1
    assert (d / t.PUBLISHED_NAME).read_bytes() == b"model 1" and t.published(d)["run"] == OLD["time"]
    (d / t.MODEL_NAME).write_bytes(b"model 2")
    assert t.publish([OLD, NEW], d) == 2 and (d / "published.previous.pt").read_bytes() == b"model 1"
    for runs in ([OLD, NEW, {**LIVE, "updated": time.time()}], [OLD, {**NEW, "time": "2999-01-01T00:00:00+01:00"}]):
        try:
            t.publish(runs, d)
            raise AssertionError("publicerade fel modell")
        except ValueError:
            pass
    assert (d / t.PUBLISHED_NAME).read_bytes() == b"model 2"
    asked = " ".join(t.ANSI.sub("", x) for x in t.confirm_lines([OLD], d, "train"))
    assert "START A NEW TRAINING" in asked and "0 chihuahua" in asked
    shown = " ".join(t.ANSI.sub("", x) for x in t.confirm_lines([OLD, NEW], d))
    assert "PUBLISH RUN 2" in shown and "Below the 90 % goal" in shown and "(run 2)" in shown
# Samma publicering via träningssidan, med rubriken som stoppar andra webbplatser.
import app
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    old_load, old_publish = t.load, t.publish
    t.load, t.publish = (lambda: [OLD]), (lambda runs: old_publish(runs, d))
    client = app.app.test_client()
    client.set_cookie("key", app.KEY)
    assert client.post("/publish").status_code == 403
    assert "Not published" in client.post("/publish", headers={"X-Chihuahua": "1"}).json["error"]
    (d / t.MODEL_NAME).write_bytes(b"m")
    assert client.post("/publish", headers={"X-Chihuahua": "1"}).json["message"].startswith("Published run 1")
    t.load, t.publish = old_load, old_publish
# Kopian för Vercel: samma siffror, inga sökvägar med användarnamn.
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "static").mkdir()
    for name in ("monitor.css", "monitor.js"):
        (d / "static" / name).write_text("x")
    (d / "monitor.html").write_text('<link href="/static/monitor.css"><script src="/static/monitor.js"></script>')
    (d / "history.jsonl").write_text(json.dumps({**OLD, "log": f"Fel: {d}{os.sep}data{os.sep}a.jpg " + repr(str(d))}) + "\n")
    t.export_dashboard(d)
    out = json.loads((d / "dashboard/data.json").read_text(encoding="utf-8"))
    assert out["runs"][0]["metrics"]["found"] == 75 and "Temp" not in out["runs"][0]["log"]
    assert 'href="monitor.css"' in (d / "dashboard/index.html").read_text()

# Spärren gäller från första stund, innan train.py själv har hunnit skriva något.
import subprocess
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    d = Path(d)
    (d / "train.py").write_text("import time; time.sleep(30)")
    process = t.start_training(d)
    try:
        assert t.training_now(t.load(d)) and "starting" in t.ANSI.sub("", t.status(t.load(d)[-1], 60)[0])
    finally:
        # Hela trädet: python.exe i .venv startar i sin tur den riktiga Python-processen.
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
print("OK")
