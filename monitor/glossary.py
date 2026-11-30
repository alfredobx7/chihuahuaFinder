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
        ("Progress bar", "How much of the running training or test is done. In a training the epochs are almost all "
                         "of it, and the last few percent are measuring the training images."),
        ("Stop", "Ends the running training or test within a few seconds. No new model is saved: "
                 "chihuahua.pt and the public page keep the model they had. The row shows stopped."),
        ("Test-only run (T)", "Checks the current model, chihuahua.pt, on the training images and the test images "
                              "again, without training. It takes about 10 minutes and the model does not change. If the "
                              "latest training saved this model but has no training numbers, they are added to its row. "
                              "Shown as Test plus a number, or T in the terminal."),
    )),
    ("Training numbers", (
        ("Images", "All photos found in the data folder: chihuahuas plus everything else."),
        ("Trained on", "How many of those photos were training images."),
        ("Epoch", "One full pass through all training images. A training does 12 epochs."),
        ("Batch", "A small group of photos. The model adjusts itself a little after every batch."),
        ("Loss, Last loss", "A number for how wrong the model still is on the training images. Lower is better, "
                            "0 would be perfect. Last loss is the value after the final epoch."),
    )),
    ("Results", (
        ("Training and Test", "The same four results are shown for both groups and mean the same thing. Training is "
                              "measured on the training images at the end, without the small random changes used while "
                              "learning. Test is measured on the test images. If training is much higher than test, the "
                              "model has memorised its photos instead of learning what a chihuahua looks like."),
        ("Right", "The share of all images answered correctly, yes and no together. It can look high even for a "
                  "weak model, because most images are not chihuahuas."),
        ("Chihuahuas right", "Of all the chihuahua photos, how many the model called chihuahua. "
                             "Low means it misses chihuahuas."),
        ("Chihuahuas missed", "Of all the chihuahua photos, how many the model said no to. "
                              "Chihuahuas right and Chihuahuas missed add up to 100 %."),
        ("Yes correct", "Of all the times the model said chihuahua, how often it was right. "
                        "Low means it says yes too easily."),
        ("False yes", "Something else, such as another dog or a cat, that the model called a chihuahua."),
        ("Guessed % chihuahua", "How sure the model is. At 50 % or more its answer is yes."),
        ("Goal", "At least 90 % on Chihuahuas right and Yes correct, in training and in test. "
                 "A number below the goal is shown inverted."),
        ("–", "Not measured. Old runs have no training numbers, because their models were not kept."),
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
