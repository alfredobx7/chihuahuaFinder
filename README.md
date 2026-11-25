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

Without a model yet, the page asks what the picture is instead. Judged pictures
become part of the project, so they follow along if you commit `data/`.
