import json
import math
from datetime import datetime

from flask.json.provider import DefaultJSONProvider

TEST_ONLY_KIND = "test"
TEST_RESULTS_HEADING = "Resultat på testbilder"
COUNTED = ("found", "real", "yes", "right", "tested")


def refuse_non_finite(name):
    raise ValueError(f"{name} is not a number")


def finite_float(text):
    value = float(text)
    if not math.isfinite(value):
        refuse_non_finite(text)
    return value


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def is_whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_text(value):
    return isinstance(value, str)


def is_time(value):
    try:
        datetime.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def list_of(check):
    return lambda value: isinstance(value, list) and all(check(item) for item in value)


def dict_of(check):
    return lambda value: isinstance(value, dict) and all(check(item) for item in value.values())


def has_fields(checks, required=()):
    return lambda value: (isinstance(value, dict) and all(key in value for key in required)
                          and all(check(value[key]) for key, check in checks.items() if key in value))


COUNTS = {key: is_whole for key in COUNTED}
NOW = {"step": is_whole, "steps": lambda value: is_whole(value) and value > 0, "loss": is_number,
       "measuring": is_text, **{flag: lambda value: isinstance(value, bool) for flag in ("reading", "testing", "starting", "saving")}}
RUN = {
    "time": is_time, "kind": is_text, "error": is_text, "log": is_text, **COUNTS,
    "trained": is_whole, "planned": is_whole, "batch": is_whole, "frozen": is_whole,
    "seconds": lambda value: value is None or is_number(value), "updated": is_number,
    "learning_rate": is_number, "pos_weight": is_number,
    "losses": list_of(is_number), "images": dict_of(is_whole), "layers": dict_of(is_whole),
    "logs": dict_of(lambda value: value is None or is_text(value)),
    "training_result": has_fields(COUNTS),
    "epochs": list_of(has_fields({**COUNTS, "seconds": is_number, "steps": is_whole, "changed": dict_of(is_number)})),
    "wrong": list_of(has_fields({"file": is_text, "score": is_number}, required=("file", "score"))),
    "now": lambda value: has_fields(NOW)(value) and ("step" not in value or {"steps", "loss"} <= value.keys()
                                                       or {"steps", "measuring"} <= value.keys()),
}
PUBLISHED = {"time": is_time, "run": is_time}
is_readable_run = has_fields(RUN, required=("time",))
is_readable_live = has_fields({**RUN, "updated": is_number}, required=("time", "now", "updated"))
is_readable_record = has_fields(PUBLISHED, required=("time", "run"))


def parsed(text, is_readable):
    try:
        value = json.loads(text, parse_constant=refuse_non_finite, parse_float=finite_float)
    except ValueError:
        return None
    return value if is_readable(value) else None


def run_from_line(line):
    return parsed(line, is_readable_run)


def live_from_text(text):
    return parsed(text, is_readable_live)


def record_from_text(text):
    return parsed(text, is_readable_record)


def as_line(entry):
    return json.dumps(entry, ensure_ascii=False, allow_nan=False)


class FiniteJSONProvider(DefaultJSONProvider):
    def dumps(self, obj, **kwargs):
        return super().dumps(obj, allow_nan=False, **kwargs)


def is_test_only(run):
    return run.get("kind") == TEST_ONLY_KIND


def logs_of(run):
    full = run.get("log")
    if full is None:
        return None
    if "logs" in run:
        return {"training": run["logs"].get("training"), "test": run["logs"].get("test")}
    lines = full.splitlines()
    first_test_line = next((i for i, line in enumerate(lines) if TEST_RESULTS_HEADING in line), len(lines))
    return {"training": "\n".join(lines[:first_test_line]).strip("\n"),
            "test": "\n".join(lines[first_test_line:]).strip("\n")}


FIELDS = (("right", "Right"), ("chihuahuas_right", "Chihuahuas right"),
          ("chihuahuas_missed", "Chihuahuas missed"), ("yes_correct", "Yes correct"))
GOAL_FIELDS = ("chihuahuas_right", "yes_correct")
GROUPS = (("training", "Training"), ("test", "Test"))


def share(part, whole):
    return None if not whole else 100 * part / whole


PARTS = {"right": ("right", "tested"), "chihuahuas_right": ("found", "real"),
         "chihuahuas_missed": ("missed", "real"), "yes_correct": ("found", "yes")}
def scores(result):
    known = dict(result)
    if {"found", "real"} <= known.keys():
        known["missed"] = known["real"] - known["found"]
    if {"found", "yes"} <= known.keys():
        known["false_yes"] = known["yes"] - known["found"]
    counts = {key: [known[part], known[whole]] for key, (part, whole) in PARTS.items() if {part, whole} <= known.keys()}
    return {**{key: share(*counts[key]) if key in counts else None for key in PARTS},
            "counts": counts, "false_yes": known.get("false_yes")}


def metrics(result):
    trained = result.get("training_result")
    return {"training": scores(trained) if trained else None, "test": scores(result)}
