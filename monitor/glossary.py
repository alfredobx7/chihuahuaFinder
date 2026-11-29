import textwrap

TERM_COLUMN = 22

GLOSSARY = (
    ("Training and test", (
        ("Training images", "Photos the model learns from. It sees each of them many times during a training."),
        ("Test images", "About 20 % of the photos, put aside before training starts. The model never learns from them, "
                        "so they show how well it does on photos it has never seen. This is the fair score."),
        ("train_only", "A folder for photos that are only used for training, never for the test, "
                       "because the base network may already know them."),
        ("Run", "One training or one test-only run. Each run gets its own row in the table."),
        ("Test-only run (T)", "Checks the latest trained model on the test images again, without training. "
                              "The model does not change. Shown as T plus a number."),
    )),
    ("Training numbers", (
        ("Images", "All photos found in the data folder: chihuahuas plus everything else."),
        ("Trained on", "How many of those photos were training images."),
        ("Epoch", "One full pass through all training images. A training does 12 epochs."),
        ("Batch", "A small group of photos. The model adjusts itself a little after every batch."),
        ("Loss, Last loss", "A number for how wrong the model still is on the training images. Lower is better, "
                            "0 would be perfect. Last loss is the value after the final epoch."),
        ("Training: right", "The share of training images the model answers correctly at the end. If it is much "
                            "higher than Test: right, the model has memorised its photos instead of learning "
                            "what a chihuahua looks like."),
    )),
    ("Test numbers", (
        ("Test: found", "Of all the real chihuahuas in the test, how many the model found. "
                        "Low means it misses chihuahuas."),
        ("Test: yes correct", "Of all the times the model said \"chihuahua\", how often it was right. "
                              "Low means it says yes too easily."),
        ("Test: right", "The share of all test images answered correctly, yes and no together. It can look high "
                        "even for a weak model, because most test images are not chihuahuas."),
        ("Test: wrong", "How many test images got the wrong answer, out of all test images."),
        ("Missed", "A chihuahua the model said no to."),
        ("False yes", "Something else, such as another dog or a cat, that the model called a chihuahua."),
        ("Guessed % chihuahua", "How sure the model is. At 50 % or more its answer is yes."),
        ("Goal", "At least 90 % on Test: found and Test: yes correct. A number below the goal is shown inverted."),
    )),
    ("Inside the model", (
        ("Weights", "The numbers inside the model that decide its answers. Training changes them."),
        ("Base network", "A network already trained on a huge number of everyday photos to recognise shapes "
                         "and textures. Its weights are frozen, which means they are never changed."),
        ("Layer", "One part of the model. Only the last layers learn \"chihuahua or not\"."),
        ("Learning rate", "How big each adjustment is. Too big jumps past the answer, too small learns slowly."),
        ("Extra weight", "Mistakes on chihuahuas count this many times more, because there are fewer chihuahua photos."),
        ("Change per layer", "How much a layer changed during an epoch, as a share of its size. "
                             "Close to 0 means it has stopped learning."),
    )),
    ("Models, logs and publishing", (
        ("chihuahua.pt", "The model that the latest training saved."),
        ("Publish", "Makes the model of a run the one the public page uses. A training never does this on its own."),
        ("published.pt", "The copy of the model that the public page uses."),
        ("Dashboard on Vercel", "A read-only copy of these numbers online, without buttons."),
        ("Training log", "What happened while the model learned: images read, epochs and loss."),
        ("Test log", "What happened on the test images: the results and every wrong answer."),
        ("Full log", "Both logs together, in the order things happened."),
        ("Time", "How long the whole run took."),
    )),
)


def explained(entries, width):
    room = max(20, width - TERM_COLUMN - 4)
    lines = []
    for term, meaning in entries:
        wrapped = textwrap.wrap(meaning, room)
        lines.append(f"  {term:<{TERM_COLUMN}}{wrapped[0]}")
        lines += [" " * (TERM_COLUMN + 2) + rest for rest in wrapped[1:]]
    return lines
