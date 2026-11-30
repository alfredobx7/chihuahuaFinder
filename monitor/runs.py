TEST_ONLY_KIND = "test"
TEST_RESULTS_HEADING = "Resultat på testbilder"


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
COUNTED = ("found", "real", "yes", "right", "tested")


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
