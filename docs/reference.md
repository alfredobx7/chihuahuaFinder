# Reference

## Folders

| Folder | Contents |
| --- | --- |
| `model/` | `network.py`: the network, `load_image`, `predict`, `MODEL_FILE` |
| `training/` | `train.py`: the training run. `test_only.py`: scores `chihuahua.pt` on the test images without training. `test_train.py` |
| `dataset/` | `sort_images.py`: sorts a dataset by file name. `test_sort_images.py` |
| `monitor/` | `app.py`: the training dashboard. `terminal.py`: the terminal view, runs, publishing and the Vercel export. `runs.py`: test-only runs and the training and test logs. `glossary.py`: the words explained in the terminal's Index view (key 6). `monitor.html`, `static/`. `test_app.py`, `test_terminal.py` |
| `public_site/` | `app.py`: the public page. `public.html`, `static/`. `test_app.py` |
| `lint/` | `no_comments.py`: fails on comments and docstrings. `no_local_paths.py`: fails on a path from this computer in `dashboard/`. A test for each |
| `dashboard/` | The read-only copy for Vercel, written by the export |
| `data/` | The images. `chihuahua/` and `inte_chihuahua/`, each with an optional `train_only/` |
| `docs/` | This reference and the architecture explanation |

## Files in the project root

| File | Written by | Ignored by Git |
| --- | --- | --- |
| `chihuahua.pt` | `training.train` | No |
| `history.jsonl` | `training.train` and `training.test_only`, one line per run | No |
| `published.pt` | Publish | No |
| `published.previous.pt` | Publish | No |
| `published.json` | Publish: the run and its results | No |
| `progress.json` | A running training | Yes |
| `train.log` | A training started from the dashboard or the terminal | Yes |
| `monitor.key` | `monitor.app` on first start | Yes |

## Commands

| Command | Does |
| --- | --- |
| `python -m training.train [--data DIR] [--epochs N] [--out FILE]` | Trains. Defaults: `data/`, 12 epochs, `chihuahua.pt` |
| `python -m training.test_only [--data DIR] [--model FILE]` | Scores the model on the test images without training and saves it as a test-only run. Defaults: `data/`, `chihuahua.pt` |
| `python -m dataset.sort_images SOURCE [--per-breed N] [--data DIR]` | Copies images from a folder or a tar archive into `data/` |
| `python -m monitor.app` | Starts the training dashboard on port 5000 and prints the link with the key |
| `python -m monitor.terminal` | Opens the terminal view |
| `python -m monitor.terminal --once` | Prints every view once and exits |
| `python -m monitor.terminal --export` | Writes `dashboard/` |
| `python -m public_site.app` | Starts the public page on port 8000 |
| `python -m lint.no_comments` | Lists comments and docstrings and exits with 1 if it finds any |
| `python -m lint.no_local_paths` | Lists files in `dashboard/` that hold a path or the user name from this computer, and exits with 1 if it finds any |

## Terminal keys

| Key | Does |
| --- | --- |
| `1`–`5` | Overview, Run, Weights, Errors, Log |
| `←` `→` | Previous or next run |
| `↑` `↓` `PgUp` `PgDn` | Scroll |
| `T`, then `Y` | Start a training |
| `E`, then `Y` | Run the test only on `chihuahua.pt` |
| `P`, then `Y` | Publish the latest finished run |
| `Q` | Quit. A running training goes on |

## Training dashboard (`monitor.app`)

Every request needs the key from `monitor.key`, as `?key=` once or as the `key` cookie after that.

| Method and path | Returns |
| --- | --- |
| `GET /` | A redirect to `/monitor` |
| `GET /monitor` | The dashboard page |
| `GET /monitor/data` | The runs, the goal, the published model and the training status, as JSON |
| `POST /train` | Starts a training. 409 if a training or test is running. Needs the `X-Chihuahua: 1` header |
| `POST /test` | Starts a test-only run. 409 if a training or test is running or `chihuahua.pt` is missing. Needs the `X-Chihuahua: 1` header |
| `POST /publish` | Publishes the latest finished run. 409 with the reason if refused. Needs the `X-Chihuahua: 1` header |
| `GET /image/<path>` | An image from `data/` |

## Public page (`public_site.app`)

| Method and path | Returns |
| --- | --- |
| `GET /` | The page |
| `POST /predict` | `{"chihuahua": bool, "probability": float}` for the `image` file. 400 for an unreadable file or too many pixels. 413 above 15 MB. 503 with no published model |
