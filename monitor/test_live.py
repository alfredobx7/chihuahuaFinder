import json
import tempfile
import time
from pathlib import Path

from monitor import terminal
from monitor.live import STOP_NAME, STOPPED, share_done

TRAINING = {"planned": 4, "losses": [0.5]}
assert share_done({}) is None
assert share_done({**TRAINING, "now": {"saving": True}}) == 1.0
assert share_done({"now": {"starting": True}}) == 0.0
assert share_done({**TRAINING, "losses": [], "now": {"reading": True}, "planned": None}) == 0.0
halfway = share_done({**TRAINING, "losses": [0.5, 0.4], "now": {}})
assert abs(halfway - 0.95 / 2) < 1e-9
assert share_done({**TRAINING, "now": {"step": 50, "steps": 100}}) == 0.95 * 1.5 / 4
assert share_done({**TRAINING, "now": {"testing": True}}) == 0.95 / 4
assert share_done({**TRAINING, "losses": [1] * 4, "now": {"measuring": "training", "step": 10, "steps": 20}}) == 0.975
TEST_ONLY = {"kind": "test"}
assert share_done({**TEST_ONLY, "now": {"reading": True}}) == 0.0
assert share_done({**TEST_ONLY, "now": {"measuring": "training", "step": 5, "steps": 10}}) == 0.4
assert abs(share_done({**TEST_ONLY, "now": {"measuring": "test", "step": 10, "steps": 10}}) - 1.0) < 1e-9

walk = [{"now": {"reading": True}, "planned": None}] + [
    {**TRAINING, "losses": [1] * epoch, "now": now}
    for epoch in range(4) for now in ({"step": 10, "steps": 20}, {"step": 20, "steps": 20})] + [
    {**TRAINING, "losses": [1] * 4, "now": {"testing": True}},
    {**TRAINING, "losses": [1] * 4, "now": {"measuring": "training", "step": 10, "steps": 20}}]
shares = [share_done(run) for run in walk]
assert shares == sorted(shares) and shares[-1] <= 1

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "progress.json").write_text(json.dumps({"time": "2026-01-01T10:00:00+01:00", **TRAINING,
                                                 "now": {"step": 50, "steps": 100, "loss": 0.3}, "updated": time.time()}))
    shown = terminal.dashboard_data(d)
    assert shown["progress"] == 0.95 * 1.5 / 4 and shown["stopping"] is False and shown["stopped"] == STOPPED
    (d / STOP_NAME).write_text("")
    assert terminal.dashboard_data(d)["stopping"] is True
    (d / "progress.json").write_text(json.dumps({"time": "2026-01-01T10:00:00+01:00", "now": {}, "updated": 0}))
    assert terminal.dashboard_data(d)["progress"] is None
print("OK")
