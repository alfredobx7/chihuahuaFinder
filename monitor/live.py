from monitor.runs import is_test_only

STOP_NAME = "stop.request"
STOPPED = "Stopped from the dashboard. chihuahua.pt was not changed."
EPOCHS_SHARE_OF_TRAINING = 0.95
TRAINING_IMAGES_SHARE_OF_TEST_ONLY = 0.8


def batch_share(now):
    return now["step"] / now["steps"] if "step" in now else 0.0


def share_done(run):
    now = run.get("now")
    if now is None:
        return None
    if now.get("saving"):
        return 1.0
    measuring = now.get("measuring")
    if is_test_only(run):
        if measuring == "training":
            return TRAINING_IMAGES_SHARE_OF_TEST_ONLY * batch_share(now)
        if measuring == "test":
            return TRAINING_IMAGES_SHARE_OF_TEST_ONLY + (1 - TRAINING_IMAGES_SHARE_OF_TEST_ONLY) * batch_share(now)
        return 0.0
    planned = run.get("planned")
    if not planned:
        return 0.0
    if measuring == "training":
        return EPOCHS_SHARE_OF_TRAINING + (1 - EPOCHS_SHARE_OF_TRAINING) * batch_share(now)
    epochs = len(run.get("losses", []))
    return EPOCHS_SHARE_OF_TRAINING * min(1.0, (epochs + batch_share(now)) / planned)
