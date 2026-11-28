# Chihuahua or not?

Trains a small image network to decide whether a picture shows a chihuahua.

## Install (once)

Requires Python 3.12. Run in the project folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Add pictures

- `data/chihuahua/`: at least one clear chihuahua in the picture, no mixed breeds.
- `data/inte_chihuahua/` ("not chihuahua"): large and small dogs of other breeds,
  plus 20–50 pictures without a dog (cats, muffins …).

Aim for at least 100 pictures per folder. File types: jpg, png, webp, bmp (not HEIC).
Name several pictures of the same dog `bella__1.jpg`, `bella__2.jpg` (two
underscores) so they don't end up in both training and test. Exact copies are
skipped; the same file in both folders stops the training.

## Train

Images in `data/chihuahua/train_only/` and `data/inte_chihuahua/train_only/` are used for training
only, never for the test. Put images there that the base network may already have seen (ImageNet,
Stanford Dogs), so the test result stays honest.

```powershell
.\.venv\Scripts\python.exe train.py
```

The first run downloads about 10 MB of pretrained weights. About 20% of the
pictures are kept out of training and used to measure the result.
The model is saved as `chihuahua.pt`.

## Test a picture

```powershell
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000 and add a picture. The percentage is the model's own
confidence, not a guarantee.

## Teach it from the web page

1. Add a picture and click **Rätt** (right) or **Fel** (wrong). The picture is
   saved in the matching `data/` folder. Clicking again changes your answer.
2. After 10–20 new pictures, click **Träna på alla bilder** (train on all pictures).
   Training restarts from the pretrained network and uses every picture, old and new.

Every training is saved in `history.jsonl` and shown under **Historik**: result,
number of pictures, error per round, wrongly guessed test pictures and the full log.

Without a model yet, the page asks what the picture is instead. Judged pictures
become part of the project, so they follow along if you commit `data/`.

## Sort a dataset by file name

If the file names already say the breed (`chihuahua_166.jpg`, `Ragdoll_145.jpg`), for
example in [Oxford-IIIT Pet](https://www.robots.ox.ac.uk/~vgg/data/pets/) (CC BY-SA 4.0,
photo copyright stays with the owners):

```powershell
.\.venv\Scripts\python.exe sort_images.py "$HOME\Downloads\images.tar.gz" --per-breed 6
```

Chihuahuas are copied to `data/chihuahua`, every other breed to `data/inte_chihuahua`.
`--per-breed` limits the other breeds so the folders stay balanced; leave it out to copy
everything. Names that do not match `breed_number` are skipped.

## Public page

A separate page for visitors (`public.html`, `static/public.css`). It only answers; it has no training, no
history and saves no photos.

```powershell
.\.venv\Scripts\python.exe public_app.py
```

It uses `published.pt`, a locked copy of the model. Training never changes it: train with **Train on all images** or **T**, and click **Publish** on the training
monitor (http://127.0.0.1:5000/monitor) or press **P** in `terminal.py` to publish the latest finished run (it shows the result first and asks Y/N).
The model before it is kept as `published.previous.pt`.

Open http://127.0.0.1:8000. It runs on waitress, a real web server; at most two photos are
checked at a time. `app.py` is the private training page: never put it online.

## Dashboard on Vercel

`dashboard/` is a read-only copy of the training monitor: results, charts, errors and logs, but
no buttons and no images. It is updated after every training and every publish (or with
`python terminal.py --export`). Commit and push `dashboard/` to update Vercel.

Vercel settings: **Root Directory** `dashboard`, **Framework Preset** `Other`, no build command.
The copy has no key: anyone with the Vercel address can read it.

## Secret link

Every page of `app.py` needs a random key, created on first start in `monitor.key` (never in
Git). `app.py` prints the link: open it once, and the browser remembers the key. Without it,
every page answers "not found". New key: delete `monitor.key` and restart `app.py`; the old
link stops working.

## Terminal dashboard

Shows every run, results over time, errors, weight changes and logs, and follows a
training while it runs. Everything comes from `history.jsonl` and `progress.json`.

```powershell
.\.venv\Scripts\python.exe terminal.py
```

The same values are on the web page http://127.0.0.1:5000/monitor while `app.py` runs.
