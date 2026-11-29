# How the parts fit together

This page explains how the project is built and why. The code has no comments. The reasons that used to live in comments live here.

## The pipeline

A photo goes through five steps from a folder to a visitor's answer.

1. **Images in.** The folder decides the answer. Everything in `data/chihuahua/` counts as yes, and everything in `data/inte_chihuahua/` counts as no.
2. **Training.** `training/train.py` checks every image, splits the images into training and test, trains, and saves `chihuahua.pt`.
3. **Review.** The dashboard (`monitor/`) and the terminal show the same numbers from `history.jsonl`.
4. **Publish.** You copy `chihuahua.pt` to the locked `published.pt`.
5. **Answers.** The public page (`public_site/`) reads only `published.pt`.

## One folder per feature

Each folder holds everything for one feature: code, pages, styles and tests.

| Folder | Feature |
| --- | --- |
| `model/` | The network, image loading and one prediction |
| `training/` | The training run |
| `dataset/` | Sorting a downloaded dataset into the image folders |
| `monitor/` | The training dashboard, the terminal view, training starts and publishing |
| `public_site/` | The page for visitors |
| `lint/` | The check that keeps comments out of the code |

Files that a run writes stay in the project root, so that every feature finds them in one place: `data/`, `chihuahua.pt`, `history.jsonl`, `progress.json`, `published.pt` and `monitor.key`.

## The model

The network is MobileNetV3 Small with weights pretrained on ImageNet. Its last layer is replaced with a single output, because there is one question: chihuahua or not.

- **Only the last part trains.** The project has a few thousand images, too few to retrain the whole network. The frozen base already recognizes edges, shapes, eyes and fur.
- **Whole images, no center crop.** A photo is resized to 224 × 224 without cropping. A center crop cut off dogs near the edge.
- **The base network's own normalization.** Other values make the answers worse without an error message.
- **Common photo formats only.** Pillow can start other programs for some formats, such as EPS, and the images come from the internet.
- **`weights_only` when a model loads.** A swapped model file cannot run code.

## Training

- **The same images give the same result.** The random seed and the file order are fixed, so that runs can be compared.
- **Broken images fail early.** Every image opens before training starts. A broken file is skipped at once instead of stopping the run after twenty minutes.
- **Copies are skipped.** An exact copy in one folder is skipped. The same image in both folders stops the run, because the right answer is unknown.
- **Groups stay together.** Photos named `bella__1.jpg` and `bella__2.jpg` go to the same side of the split. Two underscores are needed, because datasets and cameras use one (`n02085620_1`, `IMG_2023_1`). The same dog on both sides would make the test easier than real use.
- **`train_only/` never enters the test.** The base network has seen ImageNet images, so they would make the result look better than it is.
- **Chihuahuas weigh more.** There are more no-images than yes-images. Without the weight, answering no almost always pays off.
- **The test runs after every epoch.** It never changes the weights, and it does not change the random numbers of the next epoch.
- **Every run is saved.** A failed run is saved too, also after **Ctrl+C**, so that the reason stays visible.
- **Files are swapped, never half written.** The model is written to a temporary file first and then swapped in. Windows refuses the swap while a server reads the file, so the swap retries for a few seconds.

## The dashboard and the terminal

`monitor/terminal.py` reads the runs and computes every number. The web page and the terminal show the same results because they share this code. Nothing is estimated: a value that an older run did not save is shown as "not saved".

- **Charts start at 0.** A cut axis makes small differences look large. The exact values are printed next to the chart.
- **Only one training at a time.** A start writes `progress.json` at once. PyTorch takes up to a minute to load after a restart, and a second training could start in that gap before.
- **A training survives the dashboard.** It runs in its own process group, so **Q** or **Ctrl+C** in the terminal does not stop it.
- **Silence means stopped.** Loading and testing take well under two minutes, so no update for two minutes means that the training has stopped.

## Publishing

- **A locked model for visitors.** A training never changes `published.pt`. Only **Publish** does, after you see the result.
- **The model file must match the run.** Publishing refuses if `chihuahua.pt` is older than the run on screen. Otherwise a different model than the one you checked would go out.
- **The previous model is kept** as `published.previous.pt`, so you can go back by hand.

## Security

- **A secret key for the training dashboard.** The dashboard has no login. It may be reached through a tunnel, so the key in the link is the only protection. Without the key, every page answers 404, so the page does not reveal that it exists.
- **The key is remembered in a cookie.** The cookie is `HttpOnly` and `SameSite=Strict`. It is set only for a valid key, and it never follows a request from another website.
- **Requests from other websites are refused.** Starting a training or publishing needs the `X-Chihuahua` header, which another website cannot send.
- **The public page is a separate app.** What does not exist in it cannot be reached from outside. It accepts at most about 32 million pixels, enough for a 24 MP phone photo, and checks at most two photos at a time.
- **The Vercel copy has no paths.** Paths on the training computer show the user name, so the export removes the project folder and the home folder. Pillow writes paths with double backslashes, so both forms are removed. The project folder alone was not enough: an export from a second checkout left every path in. `lint/no_local_paths.py` fails if a path or the user name is still in `dashboard/`.

## The Vercel copy

`dashboard/` is a static copy of the training dashboard, without buttons and without images. The page reads `data.json` from its own folder instead of asking `monitor.app`. A failed export never stops a training or a publish, because both are done by then.
