
<p align="center">
⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜<br>
⬜🟫🟫🟫🟫⬜🟫⬜⬜🟫⬜🟫🟫🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜⬜🟫🟫⬜⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜⬜🟫🟫⬜⬜<br>
⬜🟫⬜⬜⬜⬜🟫⬜⬜🟫⬜⬜🟫⬜⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜<br>
⬜🟫⬜⬜⬜⬜🟫🟫🟫🟫⬜⬜🟫⬜⬜🟫🟫🟫🟫⬜🟫⬜⬜🟫⬜🟫🟫🟫🟫⬜🟫🟫🟫🟫⬜🟫⬜⬜🟫⬜🟫🟫🟫🟫⬜<br>
⬜🟫⬜⬜⬜⬜🟫⬜⬜🟫⬜⬜🟫⬜⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜<br>
⬜🟫🟫🟫🟫⬜🟫⬜⬜🟫⬜🟫🟫🟫⬜🟫⬜⬜🟫⬜🟫🟫🟫🟫⬜🟫⬜⬜🟫⬜🟫⬜⬜🟫⬜🟫🟫🟫🟫⬜🟫⬜⬜🟫⬜<br>
⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜<br>
⬜⬜⬜⬜⬜⬜⬜⬜🟧🟧🟧🟧⬜🟧🟧🟧⬜🟧⬜⬜⬜🟧⬜🟧🟧🟧⬜⬜🟧🟧🟧🟧⬜🟧🟧🟧⬜⬜⬜⬜⬜⬜⬜⬜⬜<br>
⬜⬜⬜⬜⬜⬜⬜⬜🟧⬜⬜⬜⬜⬜🟧⬜⬜🟧🟧⬜⬜🟧⬜🟧⬜⬜🟧⬜🟧⬜⬜⬜⬜🟧⬜⬜🟧⬜⬜⬜⬜⬜⬜⬜⬜<br>
⬜⬜⬜⬜⬜⬜⬜⬜🟧🟧🟧⬜⬜⬜🟧⬜⬜🟧⬜🟧⬜🟧⬜🟧⬜⬜🟧⬜🟧🟧🟧⬜⬜🟧🟧🟧⬜⬜⬜⬜⬜⬜⬜⬜⬜<br>
⬜⬜⬜⬜⬜⬜⬜⬜🟧⬜⬜⬜⬜⬜🟧⬜⬜🟧⬜⬜🟧🟧⬜🟧⬜⬜🟧⬜🟧⬜⬜⬜⬜🟧⬜🟧⬜⬜⬜⬜⬜⬜⬜⬜⬜<br>
⬜⬜⬜⬜⬜⬜⬜⬜🟧⬜⬜⬜⬜🟧🟧🟧⬜🟧⬜⬜⬜🟧⬜🟧🟧🟧⬜⬜🟧🟧🟧🟧⬜🟧⬜⬜🟧⬜⬜⬜⬜⬜⬜⬜⬜<br>
⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜
</p>

<p align="center">🐾 🐕 🐾</p>

# ChihuahuaFinder






# Chihuahua or not?

A small image model that answers one question: does this photo show a chihuahua? You train it on your own computer, follow the training on a dashboard, and publish a model to a public page when you are happy with it.

- [How the parts fit together](docs/architecture.md) explains the design and the reasons behind it.
- [Reference](docs/reference.md) lists every folder, file, command, page and key.

## Install

You need Python 3.12. Run these commands in the project folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run every command below from the project folder. Each feature runs as a module, for example `python -m training.train`.

## Add images

1. Put photos with a clear chihuahua in `data/chihuahua/`. Leave out mixed breeds.
2. Put everything else in `data/inte_chihuahua/` ("not chihuahua"): other breeds, cats and photos without a dog.
3. Put images that the base network may already know, such as ImageNet or Stanford Dogs, in a `train_only/` folder inside either folder. They are used for training and never for the test.
4. Name several photos of the same dog `bella__1.jpg`, `bella__2.jpg`, with two underscores, so that they all land on the same side of the test.

To sort a dataset whose file names already say the breed, such as `chihuahua_166.jpg`:

```powershell
.\.venv\Scripts\python.exe -m dataset.sort_images "$HOME\Downloads\images.tar.gz" --per-breed 6
```

## Train and follow the training

Start the training dashboard:

```powershell
.\.venv\Scripts\python.exe -m monitor.app
```

Open the link that it prints. The link holds a secret key. After the first visit, `http://127.0.0.1:5000` is enough in the same browser. Click **Train on all images** to start a training.

To follow the training in the terminal instead, run the command below. Press **T** to train and **Q** to quit.

```powershell
.\.venv\Scripts\python.exe -m monitor.terminal
```

To train without a dashboard:

```powershell
.\.venv\Scripts\python.exe -m training.train
```

## Publish a model

The public page uses `published.pt`, a locked copy of the model. Training never changes it.

1. Check the latest run on the dashboard.
2. Click **Publish**, or press **P** in the terminal.
3. Confirm. The previous model is kept as `published.previous.pt`.

## Run the public page

```powershell
.\.venv\Scripts\python.exe -m public_site.app
```

Open `http://127.0.0.1:8000`. Never put `monitor.app` online. It can start trainings and publish models.

## Update the dashboard on Vercel

`dashboard/` is a read-only copy of the training dashboard. Every training and every publish rewrites it. Run `python -m lint.no_local_paths` before you commit it: the folder is public, and the check fails if a path from your computer is in it. Then commit and push `dashboard/` to update Vercel. To write it by hand:

```powershell
.\.venv\Scripts\python.exe -m monitor.terminal --export
```

In Vercel, set **Root Directory** to `dashboard` and **Framework Preset** to `Other`.

## Run the checks

Run the lint check and the tests before every commit:

```powershell
.\.venv\Scripts\python.exe -m lint.no_comments
.\.venv\Scripts\python.exe -m lint.test_no_comments
.\.venv\Scripts\python.exe -m lint.no_local_paths
.\.venv\Scripts\python.exe -m lint.test_no_local_paths
.\.venv\Scripts\python.exe -m training.test_train
.\.venv\Scripts\python.exe -m dataset.test_sort_images
.\.venv\Scripts\python.exe -m monitor.test_app
.\.venv\Scripts\python.exe -m monitor.test_terminal
.\.venv\Scripts\python.exe -m public_site.test_app
```

Each test prints `OK` when it passes.
