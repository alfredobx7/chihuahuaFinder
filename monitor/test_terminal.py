import json
import os
import tempfile
import time
from pathlib import Path

from monitor import terminal as t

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
assert t.metrics(NEW)["correct"] is None
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    assert t.load(d) == []
    (d / "history.jsonl").write_text(json.dumps(OLD) + "\n{avbruten\n" + json.dumps(FAILED) + "\n", encoding="utf-8")
    (d / "progress.json").write_text(json.dumps(LIVE), encoding="utf-8")
    assert [r["time"] for r in t.load(d)] == [OLD["time"], FAILED["time"], LIVE["time"]]
    (d / "progress.json").write_text(json.dumps({**LIVE, "time": OLD["time"]}), encoding="utf-8")
    assert len(t.load(d)) == 2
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
            assert not any("\x1b[2J" in x for x in lines)
assert t.frame([], 0, 0, 0, 80, 24)
index_text = " ".join(t.ANSI.sub("", line) for line in t.screen([], 0, t.TABS.index("Index"), 80))
for word in ("Training images", "Test images", "Last loss", "Training: right", "Test: found", "Test: yes correct",
             "Test: right", "Test: wrong", "False yes", "Epoch", "Publish", "Test-only run"):
    assert word in index_text, word
lines = [t.ANSI.sub("", x) for x in t.overview([OLD, FAILED, NEW], 0, 80)]
axis = lines[lines.index(next(x for x in lines if x.strip().startswith("└"))) + 1]
assert axis.split() == ["1", "3"]
many = {**OLD, "wrong": [{"file": "inte_chihuahua/a_1.jpg", "score": 0.9}] * 300}
assert t.ANSI.sub("", t.clip([x for x in t.errors(many, 100) if "█" in x][0], 99)).rstrip().endswith("300")
(Path(tempfile.gettempdir()) / "h").mkdir(exist_ok=True)
(Path(tempfile.gettempdir()) / "h" / "history.jsonl").write_bytes(json.dumps(OLD).encode() + b"\n" + '{"x":"å'.encode()[:-1])
assert len(t.load(Path(tempfile.gettempdir()) / "h")) == 1
assert any("not saved" in x.lower() for x in t.adjustments(OLD, 80))
assert "Stopped" in t.status({**LIVE, "updated": 0}, 80)[0]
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
from monitor import app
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
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "history.jsonl").write_text(json.dumps({**OLD, "log": f"Fel: {d}{os.sep}data{os.sep}a.jpg " + repr(str(d)) + f" {Path.home()}{os.sep}other{os.sep}b.jpg " + repr(str(Path.home()))}) + "\n")
    t.export_dashboard(d)
    out = json.loads((d / "dashboard/data.json").read_text(encoding="utf-8"))
    assert out["runs"][0]["metrics"]["found"] == 75 and Path.home().name not in out["runs"][0]["log"]
    assert 'href="monitor.css"' in (d / "dashboard/index.html").read_text()
    with (d / "history.jsonl").open("a") as history:
        history.write(json.dumps({**FAILED, "error": f"No such file: {d}{os.sep}chihuahua.pt"}) + "\n")
    t.export_dashboard(d)
    exported_error = json.loads((d / "dashboard/data.json").read_text(encoding="utf-8"))["runs"][-1]["error"]
    assert str(d) not in exported_error and "chihuahua.pt" in exported_error, exported_error
    assert (d / "dashboard/monitor.js").read_text() == (t.HERE / "static/monitor.js").read_text()

import subprocess
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    d = Path(d)
    (d / "training").mkdir()
    (d / "training/train.py").write_text("import pathlib, time; pathlib.Path('started').write_text('yes'); time.sleep(30)")
    process = t.start_training(d)
    try:
        assert t.training_now(t.load(d)) and "starting" in t.ANSI.sub("", t.status(t.load(d)[-1], 60)[0])
        for _ in range(100):
            if (d / "started").exists():
                break
            time.sleep(0.1)
        assert (d / "started").exists(), "start_training did not run training.train"
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)

from monitor.runs import logs_of

assert logs_of({**OLD, "log": "a\nb\n\nResultat på testbilder (x):\n  Fel: c"}) == {"training": "a\nb", "test": "Resultat på testbilder (x):\n  Fel: c"}
assert logs_of({**OLD, "log": "a\nb"}) == {"training": "a\nb", "test": ""}
assert logs_of(LIVE) is None
TRAINED = {**NEW, "time": "2026-01-05T10:00:00+01:00", "training_result": {"right": 30, "tested": 32},
           "log": "x\ny", "logs": {"training": "x", "test": "y"}}
TEST_ONLY = {**{k: OLD[k] for k in ("found", "real", "yes", "right", "tested", "wrong", "images", "seconds")},
             "time": "2026-01-06T10:00:00+01:00", "kind": "test", "log": "t", "logs": {"test": "t"}}
assert t.metrics(TRAINED)["training_right"] == 93.75 and t.metrics(OLD)["training_right"] is None
assert t.candidate([OLD, TRAINED, TEST_ONLY]) is TRAINED
for pick in range(3):
    for tab in range(len(t.TABS)):
        lines, _ = t.frame([OLD, TRAINED, TEST_ONLY], pick, tab, 0, 120, 400)
        assert all(len(t.ANSI.sub("", x)) < 120 for x in lines)
table = [t.ANSI.sub("", x) for x in t.overview([OLD, TRAINED, TEST_ONLY], 0, 120)]
assert any("TRAINING" in x and "TEST" in x for x in table) and any("Training: right      93.8 %" in x for x in table)
test_row = next(x for x in table if x.split()[:1] == ["T3"])
assert test_row.split()[3:7] == ["–", "–", "–", "–"] and "75.0 %" in test_row
assert any("Training: right:     30 of 32 (93.8 %)" in t.ANSI.sub("", x) for x in t.detail(TRAINED, 120))
assert "Nothing was trained" in " ".join(t.detail(TEST_ONLY, 120))
logs = [t.ANSI.sub("", x) for x in t.raw_log(TEST_ONLY, 80)]
assert logs[1].strip().startswith("This was a test-only run") and "  t" in logs
old_logs = [t.ANSI.sub("", x) for x in t.raw_log({**OLD, "log": "a\nResultat på testbilder\nb"}, 80)]
assert [x.split(" ─")[0] for x in old_logs if x.startswith("──")] == ["── TRAINING LOG", "── TEST LOG", "── FULL LOG"]
assert old_logs[1:3] == ["  a", ""] and old_logs[4:6] == ["  Resultat på testbilder", "  b"]
assert "TEST ONLY" in t.ANSI.sub("", t.confirm_lines([OLD], asking_for="test")[0])
assert "Test only: reading images" in t.ANSI.sub("", t.status({**LIVE, "kind": "test"}, 80)[0])
assert "measuring on the training images, batch 10 of 40" in t.ANSI.sub("", t.status({**LIVE, "now": {"measuring": "training", "step": 10, "steps": 40}}, 80)[0])
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
    d = Path(d)
    try:
        t.start_training(d, test_only=True)
        raise AssertionError("started a test without a model")
    except ValueError as e:
        assert str(e) == t.MISSING_MODEL and not (d / "progress.json").exists()
    (d / t.MODEL_NAME).write_bytes(b"m")
    (d / "training").mkdir()
    (d / "training/test_only.py").write_text("import pathlib, time; pathlib.Path('tested').write_text('yes'); time.sleep(30)")
    process = t.start_training(d, test_only=True)
    try:
        live = t.load(d)[-1]
        assert t.training_now([live]) and live["kind"] == "test"
        for _ in range(100):
            if (d / "tested").exists():
                break
            time.sleep(0.1)
        assert (d / "tested").exists(), "start_training did not run training.test_only"
    finally:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "history.jsonl").write_text(json.dumps({**OLD, "log": f"a {d}{os.sep}x\nResultat på testbilder\nFel: {d}{os.sep}y"}) + "\n", encoding="utf-8")
    t.export_dashboard(d)
    logs = json.loads((d / "dashboard/data.json").read_text(encoding="utf-8"))["runs"][0]["logs"]
    assert logs == {"training": f"a {os.sep}x", "test": f"Resultat på testbilder\nFel: {os.sep}y"}
print("OK")
