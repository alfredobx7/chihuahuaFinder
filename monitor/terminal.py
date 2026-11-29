"""Terminalgränssnitt för träningen. Allt som visas är uppmätt eller räknat ur history.jsonl
och progress.json. Det som inte sparades i en äldre träning visas som "not saved".

Kör: python terminal.py          (interaktivt)
     python terminal.py --once   (skriver ut allt en gång)
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
# Samma mål som train.py skriver ut.
GOAL = 90
# Inläsning tog 16 s och testet efter ett varv ungefär lika länge; längre tystnad betyder att något stannat.
SILENT = 120
MODEL_NAME, PUBLISHED_NAME, RECORD_NAME = "chihuahua.pt", "published.pt", "published.json"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
TABS = ["Overview", "Run", "Weights", "Errors", "Log"]
BOLD, DIM, INVERSE = "1", "90", "7"
BASE = "\x1b[0;97;40m"  # vitt på svart


def paint(code, text):
    return f"\x1b[{code}m{text}{BASE}"


def clip(line, width):
    """Kortar raden till bredden utan att räkna färgkoder."""
    out, used = [], 0
    for part in re.split(r"(\x1b\[[0-9;]*m)", line):
        if ANSI.fullmatch(part):
            out.append(part)
        else:
            out.append(part[:max(0, width - used)])
            used += len(out[-1])
    return BASE + "".join(out) + BASE


def safe(text):
    """Filnamn och loggar får inte styra terminalen."""
    # Ett filnamn från nätet kan innehålla styrkoder.
    return "".join(c if c.isprintable() else " " for c in str(text))


# ---------- läsa ----------

def load(root=ROOT):
    """Alla körningar, äldst först. En pågående träning ligger sist med "now"."""
    runs = []
    try:
        lines = (root / "history.jsonl").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        lines = []
    for line in lines:
        try:
            runs.append(json.loads(line))
        except ValueError:
            continue
    try:
        live = json.loads((root / "progress.json").read_text(encoding="utf-8", errors="replace"))
        if not any(r["time"] == live["time"] for r in runs):
            runs.append(live)
    except (OSError, ValueError):
        pass
    return runs


# ---------- räkna ----------

def share(a, b):
    return None if not b else 100 * a / b


def finished(run):
    return "tested" in run


def metrics(result):
    return {"found": share(result["found"], result["real"]),
            "correct": share(result["found"], result["yes"]),
            "right": share(result["right"], result["tested"]),
            "missed": result["real"] - result["found"],
            "false_yes": result["yes"] - result["found"]}


def percent(value):
    return "–" if value is None else f"{value:.1f} %"


def graded(value):
    return percent(value) if value is None or value >= GOAL else paint(INVERSE, percent(value))


def number(value):
    return f"{value:,}".replace(",", " ")


def duration(seconds):
    if seconds is None:
        return "not saved"
    return f"{int(seconds) // 60} min {int(seconds) % 60:02} s"


def clock(run):
    return datetime.fromisoformat(run["time"]).strftime("%Y-%m-%d %H:%M")


# ---------- publicera ----------

def start_training(root=ROOT):
    """Startar train.py i bakgrunden. Loggen hamnar i train.log, som träningssidan läser."""
    # Markera direkt att en träning startar. train.py skriver själv först när PyTorch har laddats,
    # och efter en omstart av datorn kan det ta en minut; då hann en andra träning starta.
    (root / "progress.json").write_text(json.dumps(
        {"time": datetime.now().astimezone().isoformat(timespec="seconds"), "now": {"starting": True},
         "updated": time.time()}), encoding="utf-8")
    with (root / "train.log").open("wb") as log:
        # Egen processgrupp: Q eller Ctrl+C här ska inte avbryta träningen. -u så att loggen syns direkt.
        return subprocess.Popen([sys.executable, "-u", "-m", "training.train"], cwd=root,
                                stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))


def published(root=ROOT):
    """Vilken körning den publika sidan använder, eller None."""
    try:
        return json.loads((root / RECORD_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def candidate(runs):
    return next((r for r in reversed(runs) if finished(r)), None)


def training_now(runs):
    return bool(runs) and "now" in runs[-1] and time.time() - runs[-1]["updated"] < SILENT


def publish(runs, root=ROOT):
    """Kopierar den senast tränade modellen till den låsta filen som besökarna får."""
    run, model = candidate(runs), root / MODEL_NAME
    if run is None or not model.exists():
        raise ValueError("No finished training to publish.")
    if training_now(runs):
        raise ValueError("A training is running. Publish when it is done.")
    # Modellfilen måste vara från den körning som visas, annars publiceras något annat än det du såg.
    if model.stat().st_mtime < datetime.fromisoformat(run["time"]).timestamp():
        raise ValueError("chihuahua.pt is older than the latest run. Train again before publishing.")
    target, unfinished = root / PUBLISHED_NAME, root / (PUBLISHED_NAME + ".tmp")
    shutil.copyfile(model, unfinished)
    if target.exists():
        shutil.copyfile(target, root / "published.previous.pt")  # för att kunna gå tillbaka för hand
    for attempt in range(10):
        try:
            os.replace(unfinished, target)
            break
        except PermissionError:
            # Windows vägrar byta en fil som den publika sidan läser just nu; det tar ett ögonblick.
            if attempt == 9:
                raise
            time.sleep(0.5)
    record = {"time": datetime.now().astimezone().isoformat(timespec="seconds"), "run": run["time"],
              "metrics": metrics(run)}
    (root / RECORD_NAME).write_text(json.dumps(record), encoding="utf-8")
    try:
        export_dashboard(root)
    except Exception:
        pass  # modellen är redan publicerad; en kopia som inte gick att skriva får inte ändra det
    return runs.index(run) + 1


def dashboard_data(root=ROOT):
    """Det som /monitor visar. Räknas här, så sidan, terminalen och Vercel-kopian aldrig skiljer sig."""
    runs = load(root)
    for run in runs:
        for result in [run] * finished(run) + run.get("epochs", []):
            result["metrics"] = metrics(result)
    record = published(root)
    return {"runs": runs, "goal": GOAL, "published": record and {**record, "number": number_of(runs, record)},
            "status": ANSI.sub("", " ".join(status(runs[-1], 0)[:1])) if runs else ""}


def export_dashboard(root=ROOT):
    """Skriver en kopia av /monitor till dashboard/, som Vercel visar. Bara läsning, inga knappar."""
    out = root / "dashboard"
    out.mkdir(exist_ok=True)
    data = dashboard_data(root)
    data.update(status="", exported=datetime.now().astimezone().isoformat(timespec="seconds"))
    for run in data["runs"]:
        if run.get("log"):
            # Sökvägar på datorn visar användarnamnet och hör inte hemma på en publik sida.
            # Felmeddelanden från Pillow skriver sökvägen med dubbla snedstreck, så båda formerna tas bort.
            for form in (str(root), str(root).replace("\\", "\\\\")):
                run["log"] = run["log"].replace(form, "")
    page = (HERE / "monitor.html").read_text(encoding="utf-8")
    page = page.replace('href="/static/monitor.css"', 'href="monitor.css"').replace('src="/static/monitor.js"', 'src="monitor.js"')
    (out / "index.html").write_text(page, encoding="utf-8", newline="\n")
    for name in ("monitor.css", "monitor.js"):
        shutil.copyfile(HERE / "static" / name, out / name)
    (out / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def number_of(runs, record):
    return next((i + 1 for i, r in enumerate(runs) if record and r["time"] == record["run"]), None)


def confirm_lines(runs, root=ROOT, asking_for="publish"):
    """Det du ser innan du trycker Y: vad som publiceras och mot vad."""
    if asking_for == "train":
        found = [sum(1 for p in (root / "data" / f).iterdir() if p.is_file() and p.name != ".gitkeep")
                 for f in ("chihuahua", "inte_chihuahua")] if (root / "data").exists() else [0, 0]
        return [paint("1;7", " START A NEW TRAINING? "),
                f"  On all images in data/: {number(found[0])} chihuahua, {number(found[1])} not chihuahua.",
                "  The public page is not changed. Publish afterwards with P.",
                paint(BOLD, "  Y = start   any other key = cancel")]
    run = candidate(runs)
    if run is None:
        return [paint(INVERSE, " No finished training to publish. Press any key. ")]
    m, now = metrics(run), published(root)
    lines = [paint("1;7", f" PUBLISH RUN {runs.index(run) + 1} ({clock(run)}) TO THE PUBLIC PAGE? "),
             f"  This run:        found {graded(m['found'])}   correct yes {graded(m['correct'])}   right {percent(m['right'])}"]
    if now:
        n, old = number_of(runs, now), now["metrics"]
        lines.append(f"  Published now:   found {graded(old['found'])}   correct yes {graded(old['correct'])}   "
                     f"right {percent(old['right'])}   (run {n or '?'})")
    else:
        lines.append("  Published now:   nothing")
    if any(v is None or v < GOAL for v in (m["found"], m["correct"])):
        lines.append(paint(INVERSE, f" Below the {GOAL} % goal. "))
    lines.append(paint(BOLD, "  Y = publish   any other key = cancel"))
    return lines


# ---------- rita ----------

def title(text, width):
    return paint(BOLD, f"── {text.upper()} ") + "─" * max(0, width - len(text) - 4)


def bar(value, width):
    done = round(width * max(0, min(1, value)))
    return "█" * done + paint(DIM, "░" * (width - done))


def scale(top):
    """Jämna steg från 0 till strax över det högsta värdet: (steg, antal steg)."""
    step = 10 ** math.floor(math.log10(top)) if top > 0 else 1
    for part in (0.1, 0.2, 0.5, 1):
        if top / (step * part) <= 10:
            break
    step *= part
    return step, max(1, math.ceil(top / step - 1e-9))


def chart(series, width, unit="", labels=None):
    """Linjediagram med axel från 0. Procent går alltid till 100. series är [(namn, märke, [tal
    eller None])]. Märkena är uppmätta värden; linjen mellan dem är bara en rak förbindelse."""
    values = [v for *_, vs in series for v in vs if v is not None]
    if not values:
        return [paint(DIM, "  No saved values to draw.")]
    # Axel från 0, för en avklippt axel får små skillnader att se stora ut.
    step, steps = (10, 10) if unit else scale(max(values))
    high = step * steps
    h = steps * 2 + 1  # två rader per steg
    margin = 9
    w = max(10, width - margin - 2)
    grid = [[" "] * w for _ in range(h)]
    count = max(len(vs) for *_, vs in series)
    labels = labels or [str(i + 1) for i in range(count)]

    def spot(i, v):
        x = w // 2 if count == 1 else 3 + round(i * (w - 7) / (count - 1))
        return x, round((high - v) / high * (h - 1))

    for n, (_, _, vs) in enumerate(series):
        points = [spot(i, v) for i, v in enumerate(vs) if v is not None]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            length = max(x1 - x0, abs(y1 - y0), 1)
            for k in range(1, length):
                x, y = round(x0 + (x1 - x0) * k / length), round(y0 + (y1 - y0) * k / length)
                if grid[y][x] == " ":
                    grid[y][x] = paint(DIM, "·-"[n % 2])
    for _, mark, vs in series:
        for i, v in enumerate(vs):
            if v is not None:
                x, y = spot(i, v)
                grid[y][x] = paint(BOLD, mark)
    lines = []
    for row in range(h):
        if row % 2:
            lines.append(" " * (margin - 1) + " │" + "".join(grid[row]))
        else:
            value = high - step * (row // 2)
            label = f"{value:.0f}{unit}" if unit else f"{value:.{max(0, -math.floor(math.log10(step)))}f}"
            lines.append(f"{label:>{margin - 1}} ┤" + "".join(grid[row]))
    lines.append(" " * (margin - 1) + " └" + "─" * w)
    axis = [" "] * w
    for i in (range(count) if count <= w // 4 else (0, count - 1)):
        text = labels[i]
        x = min(spot(i, 0)[0], w - len(text))
        axis[x:x + len(text)] = text
    lines.append(" " * (margin + 1) + "".join(axis))
    # De exakta värdena under grafen, så inget behöver läsas av på ett ungefär.
    show = min(count, max(1, (w - 14) // 7))
    for name, mark, vs in series:
        cells = "".join(f"{'–' if v is None else format(v, '.1f' if unit else '.3f'):>7}" for v in vs[-show:])
        lines.append(f" {mark} {name:<20}{cells}")
    if show < count:
        lines.append(paint(DIM, f"   Values shown for the last {show}."))
    return lines


# ---------- skärmar ----------

def status(run, width):
    now = run.get("now")
    if now is None:
        return []
    age = time.time() - run["updated"]
    if age > SILENT:
        return [paint(INVERSE, f"Stopped? The training from {clock(run)} has written nothing for {duration(age)}.")]
    epoch, planned = len(run.get("losses", [])), run.get("planned")
    if planned is None:
        return [paint(BOLD, "Training: starting …" if now.get("starting") else "Training: reading images …")]
    if now.get("testing"):
        part, text = epoch / planned, f"measuring on the test images after epoch {epoch} of {planned}"
    elif "step" in now:
        part = (epoch + now["step"] / now["steps"]) / planned
        text = f"epoch {epoch + 1} of {planned}, batch {now['step']} of {now['steps']}, loss so far {now['loss']:.3f}"
    else:
        part, text = epoch / planned, f"epoch {min(epoch + 1, planned)} of {planned}"
    return [paint(BOLD, "Training: ") + text, bar(part, max(10, width - 8)) + f" {part:.0%}"]


def overview(runs, pick, width):
    done = [r for r in runs if finished(r)]
    out = []
    if done:
        last = metrics(done[-1])
        before = metrics(done[-2]) if len(done) > 1 else None

        def delta(key):
            if not before or last[key] is None or before[key] is None:
                return ""
            return paint(DIM, f" ({last[key] - before[key]:+.1f} points vs previous)")
        out += [title("Latest finished run", width),
                f"  Chihuahuas found     {graded(last['found'])}{delta('found')}",
                f"  Correct yes answers  {graded(last['correct'])}{delta('correct')}",
                f"  Right overall        {percent(last['right'])}{delta('right')}",
                paint(DIM, f"  Inverted = below the goal. Goal: at least {GOAL} % on the first two."),
                paint(DIM, "  The test images change when images are added, so compare runs with care."), ""]
        rows = [metrics(r) for r in done]
        numbers = [str(i + 1) for i, r in enumerate(runs) if finished(r)]
        out += [title("Result run by run (%)", width),
                *chart([("Chihuahuas found", "●", [m["found"] for m in rows]),
                        ("Correct yes answers", "□", [m["correct"] for m in rows])], width, " %", numbers),
                paint(DIM, "  Number = run number in the table below. Failed and running runs are left out."), ""]
    out += [title("All runs", width),
            paint(BOLD, "    #  Start             Images   Train  Last loss    Found   Yes ok     Right  Wrong         Time")]
    for i, r in enumerate(runs):
        images = number(sum(r["images"].values())) if "images" in r else "–"
        head = f"{'▶' if i == pick else ' '} {i + 1:>3}  {clock(r)}  {images:>6}  {number(r['trained']) if 'trained' in r else '–':>6}"
        loss = f"{r['losses'][-1]:.3f}" if r.get("losses") else "–"
        if finished(r):
            m = metrics(r)
            cells = "  ".join(" " * (8 - len(percent(m[k]))) + graded(m[k]) for k in ("found", "correct"))
            tail = f"{cells}  {percent(m['right']):>8}  {r['tested'] - r['right']:>4} of {r['tested']:<4}  {duration(r.get('seconds'))}"
        elif "error" in r:
            tail = paint(INVERSE, "failed: " + safe(r["error"]))
        else:
            tail = paint(BOLD, "running")
        out.append(f"{head}  {loss:>9}  {tail}")
    return out


def detail(run, width):
    out = [title("Data", width)]
    if "images" in run:
        out.append(f"  Images: {number(run['images']['chihuahua'])} chihuahua, {number(run['images']['inte_chihuahua'])} not chihuahua")
    if "trained" in run:
        laps = len(run.get("losses", []))
        out.append(f"  Training images: {number(run['trained'])} × {laps} finished epochs = {number(run['trained'] * laps)} showings")
    if run.get("epochs"):
        steps = sum(e["steps"] for e in run["epochs"])
        spent = sum(e["seconds"] for e in run["epochs"])
        shown = run["trained"] * len(run["epochs"])
        out.append(f"  Batches of up to {run['batch']} images: {number(steps)} = times the weights were adjusted")
        out.append(f"  Training time without test: {duration(spent)}, {shown / spent:.0f} images per second" if spent else "")
    else:
        out.append(paint(DIM, "  Batches and time per epoch: not saved for this run"))
    if "seconds" in run:
        out.append(f"  Whole run: {duration(run['seconds'])}")
    out += ["", title("Loss per epoch on the training images (lower is better)", width)]
    out += chart([("Loss", "●", run.get("losses", []))], width)
    out += ["", title("Result on the test images after each epoch (%)", width)]
    if run.get("epochs"):
        rows = [metrics(e) for e in run["epochs"]]
        out += chart([("Chihuahuas found", "●", [m["found"] for m in rows]),
                      ("Correct yes answers", "□", [m["correct"] for m in rows])], width, " %")
    else:
        out.append(paint(DIM, "  Not saved. Measured from the next training."))
    if finished(run):
        m = metrics(run)
        out += ["", title("Final result", width),
                f"  Chihuahuas found:    {run['found']} of {run['real']} ({graded(m['found'])}), missed {m['missed']}",
                f"  Correct yes answers: {run['found']} of {run['yes']} ({graded(m['correct'])}), false yes {m['false_yes']}",
                f"  Right overall:       {run['right']} of {run['tested']} ({percent(m['right'])})"]
    if "error" in run:
        out += ["", paint(INVERSE, "  Failed: " + safe(run["error"]))]
    return out


def adjustments(run, width):
    if not run.get("layers"):
        return [title("What was adjusted", width), paint(DIM, "  Not saved for this run. Measured from the next training.")]
    trained = sum(run["layers"].values())
    out = [title("What was adjusted", width),
           f"  Trained weights: {number(trained)} of {number(trained + run['frozen'])} ({percent(share(trained, trained + run['frozen']))})",
           f"  Frozen weights:  {number(run['frozen'])} (base network, never changed)",
           f"  Learning rate: {run['learning_rate']}    Extra weight on chihuahuas: {run['pos_weight']} times",
           "", title("Change per layer and epoch (% of the layer size before the epoch)", width)]
    epochs = run["epochs"]
    if not epochs:
        return out + [paint(DIM, "  The first epoch is not finished.")]
    first = max(0, len(epochs) - max(1, (width - 36) // 8))
    out.append(paint(DIM, f"  {'Layer':<12}{'Weights':>10}  " + "".join(f"{'e' + str(i + 1):>8}" for i in range(first, len(epochs)))))
    for name, size in run["layers"].items():
        out.append(f"  {name:<12}{number(size):>10}  " + "".join(f"{100 * e['changed'][name]:>8.2f}" for e in epochs[first:]))
    out.append("")
    out += [title("The same change as a chart (%)", width)]
    out += chart([(name, "●□▲◆"[i % 4], [100 * e["changed"][name] for e in epochs])
                  for i, name in enumerate(run["layers"])], width)
    return out


def errors(run, width):
    out = [title("Wrongly guessed test images", width)]
    wrong = run.get("wrong")
    if wrong is None:
        return out + [paint(DIM, "  Available when the run is finished.")]
    if not wrong:
        return out + ["  None."]
    kinds = {}
    for w in wrong:
        name = w["file"].split("/")[-1].rsplit(".", 1)[0]
        missed = w["file"].startswith("chihuahua/")
        kind = "missed chihuahua" if missed else re.sub(r"[-_]?\d+$", "", name)
        kinds[kind] = kinds.get(kind, 0) + 1
    out.append(paint(DIM, "  Count per kind (read from the file name)"))
    for kind, n in sorted(kinds.items(), key=lambda k: -k[1]):
        out.append(f"  {safe(kind)[:28]:<28} {'█' * min(n, 40)}{'+' if n > 40 else ''} {n}")
    out += ["", paint(DIM, "  Worst first: how far the model was from the right answer")]
    for w in sorted(wrong, key=lambda w: -abs(w["score"] - w["file"].startswith("chihuahua/"))):
        truth = "chihuahua" if w["file"].startswith("chihuahua/") else "not chihuahua"
        out.append(f"  guessed {100 * w['score']:>5.1f} % chihuahua, right answer: {truth:<15} {safe(w['file'])}")
    return out


def raw_log(run, width):
    text = run.get("log")
    if text is None:
        return [title("Log", width), paint(DIM, "  The full log is saved when the run is finished.")]
    return [title("Log", width)] + ["  " + safe(line) for line in text.splitlines()]


def screen(runs, pick, tab, width):
    if not runs:
        return ["", "  No training yet. Press T, or run python -m training.train."]
    run = runs[pick]
    return [lambda: overview(runs, pick, width), lambda: detail(run, width), lambda: adjustments(run, width),
            lambda: errors(run, width), lambda: raw_log(run, width)][tab]()


# ---------- program ----------

def frame(runs, pick, tab, scroll, width, height, notice=None):
    """Hela skärmen som rader, och hur långt det går att rulla."""
    tabs = "  ".join(paint("1;7", f" {i + 1} {t.upper()} ") if i == tab else paint(DIM, f" {i + 1} {t} ") for i, t in enumerate(TABS))
    head = [paint(BOLD, "CHIHUAHUA TRAINING MONITOR"), tabs]
    if runs:
        head.append(paint(DIM, "Selected run: ") + f"{pick + 1} of {len(runs)}, {clock(runs[pick])}")
        head += status(runs[-1], width)
        record = published()
        head.append(paint(DIM, "Public page uses: ") + (f"run {number_of(runs, record) or '?'}, published {clock(record)}"
                                                         if record else "no published model yet"))
    head += notice or []
    head.append("")
    body = screen(runs, pick, tab, width)
    room = max(1, height - len(head) - 1)
    most = max(0, len(body) - room)
    scroll = min(scroll, most)
    view = body[scroll:scroll + room]
    view += [""] * (room - len(view))
    more = f"  line {scroll + 1}–{min(len(body), scroll + room)} of {len(body)}" if most else ""
    foot = paint(DIM, "1-5 view   ←/→ run   ↑/↓ PgUp/PgDn scroll   T train   P publish   Q quit" + more)
    return [clip(line, width - 1) for line in (head + view + [foot])[:height]], most


def read_key():
    import msvcrt  # finns bara på Windows
    if not msvcrt.kbhit():
        return None
    key = msvcrt.getwch()
    if key in ("\x00", "\xe0"):
        return {"H": "up", "P": "down", "K": "left", "M": "right", "I": "pgup", "Q": "pgdn"}.get(msvcrt.getwch())
    return key.lower()


def interactive():
    os.system("")  # slår på färgkoder i äldre Windows-konsoler
    pick, tab, scroll, follow, shown, read = 0, 0, 0, True, None, 0
    asking, notice, started = None, None, None
    runs = load()
    # Egen skärmyta, så användarens tidigare text finns kvar efteråt.
    sys.stdout.write("\x1b[?1049h\x1b[?25l")
    try:
        while True:
            if time.time() - read > 1:
                runs, read = load(), time.time()
            pick = max(0, len(runs) - 1) if follow else min(pick, max(0, len(runs) - 1))
            width, height = shutil.get_terminal_size()
            width = min(width, 121)  # längre rader är svåra att läsa
            lines, most = frame(runs, pick, tab, scroll, width, height,
                                confirm_lines(runs, asking_for=asking) if asking else notice)
            scroll = min(scroll, most)
            if lines != shown:
                sys.stdout.write(BASE + "\x1b[H" + "\n".join(line + "\x1b[K" for line in lines) + "\x1b[J")
                sys.stdout.flush()
                shown = lines
            key = read_key()
            if key is None:
                time.sleep(0.05)
            elif asking == "train":
                asking, notice = None, [paint(BOLD, "  Cancelled. No training was started.")]
                # Den egna processen räknas också, för progress.json skrivs först efter några sekunder.
                if key == "y" and (training_now(runs) or (started and started.poll() is None)):
                    notice = [paint(INVERSE, " A training is already running. ")]
                elif key == "y":
                    started, follow, tab = start_training(), True, 1
                    notice = [paint("1;7", " Training started. It shows here in a few seconds. ")]
            elif asking:
                asking, notice = None, [paint(BOLD, "  Cancelled. Nothing was published.")]
                if key == "y":
                    try:
                        notice = [paint("1;7", f" Published run {publish(runs)}. The public page uses it from the next photo. ")]
                    except (ValueError, OSError) as e:
                        notice = [paint(INVERSE, " Not published: " + safe(e) + " ")]
            elif key in ("p", "t"):
                asking, notice = {"p": "publish", "t": "train"}[key], None
            elif key in ("q", "\x1b", "\x03"):
                return
            elif key in "12345":
                tab, scroll = int(key) - 1, 0
            elif key in ("left", "right"):
                pick = max(0, min(len(runs) - 1, pick + (1 if key == "right" else -1)))
                follow, scroll = pick == len(runs) - 1, 0
            elif key in ("up", "down", "pgup", "pgdn"):
                step = {"up": -1, "down": 1, "pgup": -15, "pgdn": 15}[key]
                scroll = max(0, min(most, scroll + step))
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--export" in sys.argv:
        export_dashboard()
        print("Wrote dashboard/. Commit and push it to update Vercel.")
    elif "--once" in sys.argv or not sys.stdout.isatty():
        runs, width = load(), shutil.get_terminal_size((110, 40)).columns
        for tab in range(len(TABS)):
            for line in screen(runs, len(runs) - 1, tab, width):
                print(ANSI.sub("", line))
            print()
    else:
        interactive()


if __name__ == "__main__":
    main()
