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
