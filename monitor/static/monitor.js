const $ = id => document.getElementById(id);
const MISSING = "Not saved for this run. Measured from the next training.";
const NOT_TRAINED = "This was a test-only run. Nothing was trained.";
let data, chosen = null, shown = "";

function el(tag, text, ...children) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  node.append(...children);
  return node;
}
const num = n => n.toLocaleString("en-US");
const pct = v => v == null ? "–" : v.toFixed(1) + "%";
const time = s => s == null ? "not saved" : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`;
const when = r => new Date(r.time).toLocaleString("sv-SE", { dateStyle: "short", timeStyle: "short" });
const done = r => "tested" in r;
const testOnly = r => r.kind === "test";
const trainedAndTested = r => done(r) && !testOnly(r);
const runName = (r, i) => (testOnly(r) ? "Test " : "Run ") + (i + 1);
const total = r => r.images ? r.images.chihuahua + r.images.inte_chihuahua : null;
function graded(v, tag = "span") {
  const node = el(tag, pct(v));
  if (v != null) node.className = v >= data.goal ? "good" : "bad";
  return node;
}

const mark = (key, v, tag = "span") => data.goal_fields.includes(key) ? graded(v, tag) : el(tag, pct(v));
const valueOf = (r, group, key) => r?.metrics?.[group]?.[key] ?? null;
const pair = results => [["Chihuahuas right", results.map(r => r.metrics.test.chihuahuas_right)], ["Yes correct", results.map(r => r.metrics.test.yes_correct)]];

function table(node, head, rows, groups = []) {
  const tr = (cells, tag) => el("tr", null, ...cells.map(c => c instanceof Node ? el(tag, null, c) : el(tag, c)));
  const groupRow = el("tr", null, ...groups.map(([name, span]) => {
    const th = el("th", name);
    th.colSpan = span;
    th.className = name ? "group" : "";
    return th;
  }));
  node.replaceChildren(el("thead", null, ...(groups.length ? [groupRow] : []), tr(head, "th")), el("tbody", null, ...rows.map(r => tr(r, "td"))));
  return node;
}

function tileRow(last, before, group) {
  const row = el("div", null, ...data.fields.map(([key, label]) => {
    const now = valueOf(last, group, key), old = valueOf(before, group, key), tile = el("div", null, el("span", label));
    tile.className = "tile";
    tile.append(mark(key, now, "strong"));
    const small = el("span", old == null || now == null ? "" : `${now - old >= 0 ? "+" : ""}${(now - old).toFixed(1)} points vs previous training`);
    small.className = "soft";
    tile.append(small);
    return tile;
  }));
  row.className = "tiles";
  return row;
}

function overview() {
  const ready = data.runs.filter(trainedAndTested), last = ready.at(-1), before = ready.at(-2);
  showLive();
  $("tiles").replaceChildren(...(last ? data.groups.flatMap(([group, name]) => [el("h3", name), tileRow(last, before, group)]) : [el("p", "No finished training yet.")]));
  $("note").textContent = last ? `Latest finished training. Goal: at least ${data.goal}% on Chihuahuas right and Yes correct. The test images change when images are added, so differences between runs are not only due to the model.` : "";
  const numbers = data.runs.map((r, i) => trainedAndTested(r) ? String(i + 1) : null).filter(Boolean);
  if (ready.length) chart($("overTime"), pair(ready), true, "Run", numbers);
  else $("overTime").replaceChildren(el("p", "No finished training yet."));
  const labels = data.fields.map(([, label]) => label), blank = data.fields.map(() => "–");
  table($("runs"), ["Run", "Start", "Images", "Trained on", "Last loss", ...labels, ...labels, "Time"], data.runs.map((r, i) => {
    const b = el("button", runName(r, i));
    b.onclick = () => { chosen = r.time; draw(); $("picked").scrollIntoView(); };
    const state = r.error ? (r.error === data.stopped ? "stopped" : "failed") : done(r) ? null : "running";
    const four = group => state ? blank : data.fields.map(([key]) => mark(key, valueOf(r, group, key)));
    const basics = testOnly(r) ? ["–", "–", "–"] : [total(r) == null ? "–" : num(total(r)), r.trained ? num(r.trained) : "–",
      r.losses?.length ? r.losses.at(-1).toFixed(3) : "–"];
    return [b, when(r), ...basics, ...four("training"), ...(state ? [state, ...blank.slice(1)] : four("test")),
      "seconds" in r ? time(r.seconds) : "–"];
  }), [["", 2], ["Training", 3 + labels.length], ["Test", labels.length], ["", 1]]);
}

function resultList(result) {
  return el("ul", null, ...data.fields.map(([key, label]) => {
    const counts = result.counts[key];
    if (!counts) return el("li", `${label}: –`);
    return el("li", `${label}: ${num(counts[0])} of ${num(counts[1])} (`, mark(key, result[key]),
      `)${key === "yes_correct" ? `, ${num(result.false_yes)} false yes` : ""}`);
  }));
}

function detail(run, index) {
  $("picked").textContent = `${runName(run, index)}, ${when(run)}${testOnly(run) ? " (test only)" : ""}`;
  [...$("runs").tBodies[0].rows].forEach((row, i) => row.classList.toggle("on", i === index));
  const facts = [], laps = run.losses?.length || 0, epochs = run.epochs || [];
  if (run.error) facts.push(run.error === data.stopped ? run.error : "Failed: " + run.error);
  if (testOnly(run)) facts.push("Test only: the model chihuahua.pt was scored again. Nothing was trained.");
  if (run.images) facts.push(`Images: ${num(run.images.chihuahua)} chihuahua, ${num(run.images.inte_chihuahua)} not chihuahua`);
  if (run.trained) facts.push(`Training images: ${num(run.trained)} × ${laps} finished epochs = ${num(run.trained * laps)} showings`);
  if (epochs.length) {
    const steps = epochs.reduce((a, e) => a + e.steps, 0), spent = epochs.reduce((a, e) => a + e.seconds, 0);
    facts.push(`Weight updates: ${num(steps)} (batches of up to ${run.batch} images)`);
    if (spent) facts.push(`Training time without test: ${time(spent)}, ${Math.round(run.trained * epochs.length / spent)} images per second`);
  } else if (!testOnly(run)) facts.push("Weight updates and time per epoch: not saved for this run");
  if ("seconds" in run) facts.push("Whole run: " + time(run.seconds));
  $("data").replaceChildren(...facts.map(f => el("li", f)));
  $("result").replaceChildren(...data.groups.map(([group, name]) => el("section", null, el("h3", `${name} result`),
    !done(run) ? el("p", "Available when the run is finished.") : run.metrics[group] ? resultList(run.metrics[group]) : el("p", "Not measured for this run."))));
  if (testOnly(run)) $("loss").replaceChildren(el("p", NOT_TRAINED));
  else chart($("loss"), [["Loss", run.losses || []]], false, "Epoch");
  if (epochs.length) chart($("perEpoch"), pair(epochs), true, "Epoch");
  else $("perEpoch").replaceChildren(el("p", testOnly(run) ? NOT_TRAINED : MISSING));
  if (testOnly(run)) $("weights").replaceChildren(el("p", NOT_TRAINED));
  else if (run.layers) {
    const sum = Object.values(run.layers).reduce((a, b) => a + b, 0), scroll = el("div", null, table(el("table"),
      ["Layer", "Weights", ...epochs.map((_, i) => "Epoch " + (i + 1))],
      Object.entries(run.layers).map(([name, size]) => [name, num(size), ...epochs.map(e => (100 * e.changed[name]).toFixed(2) + "%")])));
    scroll.className = "scroll";
    $("weights").replaceChildren(
      el("p", `Trained weights: ${num(sum)} of ${num(sum + run.frozen)}. The other ${num(run.frozen)} belong to the base network and never change. Learning rate ${run.learning_rate}. Extra weight on chihuahuas: ${run.pos_weight} times.`),
      el("p", "Change in each epoch, as a share of the layer's size before that epoch:"), scroll);
  } else $("weights").replaceChildren(el("p", MISSING));
  const wrong = run.wrong, photos = el("div");
  photos.className = "photos";
  if (wrong) {
    const far = w => Math.abs(w.score - (w.file.startsWith("chihuahua/") ? 1 : 0));
    for (const w of [...wrong].sort((a, b) => far(b) - far(a))) {
      const img = el("img");
      img.loading = "lazy"; img.alt = "";
      img.src = "/image/" + w.file.split("/").map(encodeURIComponent).join("/");
      photos.append(el("figure", null, img, el("figcaption", `${w.file.split("/").pop()}: guessed ${(100 * w.score).toFixed(1)}% chihuahua, is ${w.file.startsWith("chihuahua/") ? "chihuahua" : "not chihuahua"}`)));
    }
  }
  $("wrong").replaceChildren(el("p", !wrong ? "Available when the run is finished." : wrong.length ? `${wrong.length} images, worst first.` : "None."), photos);
  const unsaved = "The logs are saved when the run is finished.";
  $("trainingLog").textContent = !run.logs ? unsaved : testOnly(run) ? NOT_TRAINED : run.logs.training || "Nothing was logged.";
  $("testLog").textContent = !run.logs ? unsaved : run.logs.test || "Nothing was logged.";
  $("log").textContent = run.logs ? run.log || "Nothing was logged." : unsaved;
}

const running = () => /^(Training|Test only):/.test(data.status);

async function post(url) {
  try {
    return await (await fetch(url, { method: "POST", headers: { "X-Chihuahua": "1" } })).json();
  } catch {
    return { error: "No contact with app.py." };
  }
}

function publishPanel() {
  const ready = data.runs.filter(trainedAndTested), run = ready.at(-1), now = data.published;
  const train = $("trainButton");
  train.disabled = running();
  train.title = running() ? "A training is running." : "";
  train.onclick = async () => {
    if (!confirm("Start a new training on all images in data/?\n\nThe public page is not changed. Publish afterwards.")) return;
    train.disabled = true;
    const r = await post("/train");
    $("publishNote").textContent = r.error || "Training started. It shows here in a few seconds.";
    shown = ""; refresh.key = null;
  };
  const test = $("testButton");
  test.disabled = running();
  test.title = running() ? "A training or test is running." : "";
  test.onclick = async () => {
    if (!confirm("Score the current model, chihuahua.pt, on the training images and the test images?\n\nIt takes about 10 minutes. Nothing is trained and the public page is not changed. If the latest training saved this model, its missing training numbers are filled in.")) return;
    test.disabled = true;
    const r = await post("/test");
    $("publishNote").textContent = r.error || "Test started. It shows here in a few seconds.";
    shown = ""; refresh.key = null;
  };
  $("publicNow").textContent = now ? `The public page uses run ${now.number ?? "?"}, published ${when(now)}: chihuahuas right ${pct(now.metrics.test.chihuahuas_right)}, yes correct ${pct(now.metrics.test.yes_correct)}.`
                                   : "No model is published. The public page answers \"not ready\".";
  const button = $("publishButton");
  button.hidden = !run;
  if (!run) return;
  const number = data.runs.indexOf(run) + 1;
  button.textContent = `Publish run ${number}`;
  button.disabled = running() || now?.run === run.time;
  button.title = running() ? "A training is running." : now?.run === run.time ? "This run is already published." : "";
  button.onclick = async () => {
    const m = run.metrics.test, below = data.goal_fields.some(key => m[key] == null || m[key] < data.goal);
    const question = `Publish run ${number} to the public page?\n\nThis run: chihuahuas right ${pct(m.chihuahuas_right)}, yes correct ${pct(m.yes_correct)}, right ${pct(m.right)}` +
      (now ? `\nPublished now: chihuahuas right ${pct(now.metrics.test.chihuahuas_right)}, yes correct ${pct(now.metrics.test.yes_correct)}` : "\nPublished now: nothing") +
      (below ? `\n\nBelow the ${data.goal}% goal.` : "");
    if (!confirm(question)) return;
    button.disabled = true;
    const r = await post("/publish");
    $("publishNote").textContent = r.error || r.message;
    shown = ""; refresh.key = null;
  };
}

function glossaryIndex() {
  $("index").replaceChildren(...data.glossary.map(([heading, entries]) => {
    const terms = el("dl");
    terms.className = "terms";
    terms.append(...entries.flatMap(([term, meaning]) => [el("dt", term), el("dd", meaning)]));
    return el("section", null, el("h3", heading), terms);
  }));
}

function draw() {
  publishPanel();
  overview();
  glossaryIndex();
  let index = data.runs.findIndex(r => r.time === chosen);
  if (index < 0) index = data.runs.length - 1;
  if (index >= 0) detail(data.runs[index], index);
}

async function refresh() {
  try {
    const text = await (await fetch("/monitor/data")).text();
    if (text !== shown) {
      data = JSON.parse(text);
      const key = JSON.stringify([data.published?.time, data.runs.map(r => [r.time, r.losses?.length, r.epochs?.length, done(r), r.error])]);
      if (key !== refresh.key) { draw(); refresh.key = key; }
      showLive();
      publishPanel();
      shown = text;
    }
  } catch {
    hideLive("No contact with app.py.");
    shown = "";
  }
  setTimeout(refresh, 2000);
}
let drawnWidth;
new ResizeObserver(([entry]) => {
  const width = Math.round(entry.contentRect.width);
  if (data && width && width !== drawnWidth) { drawnWidth = width; draw(); }
}).observe(document.querySelector("main"));
refresh();
