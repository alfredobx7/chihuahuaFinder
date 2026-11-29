// Shows /monitor/data. Nothing is estimated here: missing values are shown as "not saved".
const $ = id => document.getElementById(id);
const MISSING = "Not saved for this run. Measured from the next training.";
// On the training computer the page asks app.py; the copy on Vercel reads the exported file.
const STATIC = !location.pathname.startsWith("/monitor");
let data, chosen = null, shown = "";

// textContent, never innerHTML: file names come from downloaded images.
function el(tag, text, ...children) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  node.append(...children);
  return node;
}
function svg(tag, attrs, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const k in attrs) node.setAttribute(k, attrs[k]);
  node.append(...children);
  return node;
}
const num = n => n.toLocaleString("en-US");
const pct = v => v == null ? "–" : v.toFixed(1) + "%";
const time = s => s == null ? "not saved" : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`;
const when = r => new Date(r.time).toLocaleString("sv-SE", { dateStyle: "short", timeStyle: "short" });
const done = r => "tested" in r;
const total = r => r.images ? r.images.chihuahua + r.images.inte_chihuahua : null;
function graded(v, tag = "span") {
  const node = el(tag, pct(v));
  if (v != null) node.className = v >= data.goal ? "good" : "bad";
  return node;
}

function shape(i, x, y) {
  return i ? svg("rect", { x: x - 5, y: y - 5, width: 10, height: 10, class: "mark s1" })
           : svg("circle", { cx: x, cy: y, r: 5, class: "mark s0" });
}

// Even steps from 0 to just above the highest value: [step, number of steps].
function scale(top) {
  if (!(top > 0)) return [1, 1];
  const base = 10 ** Math.floor(Math.log10(top));
  const step = base * [.1, .2, .5, 1].find(p => top / (base * p) <= 10);
  return [step, Math.max(1, Math.ceil(top / step - 1e-9))];
}

// series: [[name, values]], at most two. Marks are measured values; lines only connect them.
function chart(box, series, percent, xName, labels) {
  const all = series.flatMap(s => s[1]).filter(v => v != null);
  if (!all.length) return box.replaceChildren(el("p", MISSING));
  // One unit is one pixel, so text and marks keep the same size in every chart.
  const W = Math.max(280, box.clientWidth), H = 340, L = 56, R = 14, T = 20, B = 34, n = series[0][1].length;
  labels = labels || series[0][1].map((_, i) => String(i + 1));
  const [step, steps] = percent ? [10, 10] : scale(Math.max(...all));
  const low = 0, high = step * steps;
  const X = i => n === 1 ? L + (W - L - R) / 2 : L + 28 + i * (W - L - R - 56) / (n - 1);
  const Y = v => T + (high - v) / (high - low) * (H - T - B);
  const label = v => percent ? pct(v) : v.toFixed(3);
  const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", tabindex: 0,
    "aria-label": series.map(([name, v]) => `${name}: ${v.map(x => x == null ? "–" : label(x)).join(", ")}`).join(". ") });
  for (let k = 0; k <= steps; k++) {
    const v = step * k;
    const t = svg("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "tick" });
    t.textContent = percent ? v + "%" : v.toFixed(Math.max(0, -Math.floor(Math.log10(step) + 1e-9)));
    root.append(svg("line", { x1: L, x2: W - R, y1: Y(v), y2: Y(v), class: "gridline" }), t);
  }
  const every = Math.ceil(n / 16);
  for (let i = 0; i < n; i += every) {
    const t = svg("text", { x: X(i), y: H - 12, "text-anchor": "middle", class: "tick" });
    t.textContent = labels[i];
    root.append(t);
  }
  series.forEach(([, v], s) => {
    root.append(svg("polyline", { class: "s" + s, points: v.map((y, i) => y == null ? "" : `${X(i)},${Y(y)}`).join(" ") }));
    v.forEach((y, i) => {
      if (y == null) return;
      root.append(shape(s, X(i), Y(y)));
      if (n > 13) return;
      // The higher of two values gets its label above, the lower one below.
      const other = series[1 - s]?.[1][i], above = other == null || y > other || (y === other && s === 0);
      const t = svg("text", { x: X(i), y: Y(y) + (above ? -9 : 19), "text-anchor": "middle", class: "value" });
      t.textContent = percent ? y.toFixed(1) : y.toFixed(3);
      root.append(t);
    });
  });
  const cross = svg("line", { y1: T, y2: H - B, class: "cross", visibility: "hidden" });
  root.append(cross);
  let at = n - 1;
  const point = (i, x, y) => {
    at = Math.max(0, Math.min(n - 1, i));
    cross.setAttribute("x1", X(at)); cross.setAttribute("x2", X(at)); cross.setAttribute("visibility", "visible");
    const tip = $("tip");
    tip.textContent = `${xName} ${labels[at]}\n` + series.map(([name, v]) => `${name}: ${v[at] == null ? "–" : label(v[at])}`).join("\n");
    tip.hidden = false;
    tip.style.left = Math.max(4, Math.min(x + 14, innerWidth - tip.offsetWidth - 8)) + "px";
    tip.style.top = Math.max(4, y - tip.offsetHeight - 10) + "px";
  };
  const hide = () => { $("tip").hidden = true; cross.setAttribute("visibility", "hidden"); };
  root.onpointermove = e => {
    const b = root.getBoundingClientRect(), x = (e.clientX - b.left) / b.width * W;
    point(n === 1 ? 0 : Math.round((x - L - 28) / ((W - L - R - 56) / (n - 1))), e.clientX, e.clientY);
  };
  root.onpointerleave = root.onblur = hide;
  root.onkeydown = e => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!step) return;
    e.preventDefault();
    const b = root.getBoundingClientRect();
    point(at + step, b.left + b.width / 2, b.top + 40);
  };
  const parts = [root];
  if (series.length > 1) {
    const key = el("div");
    key.className = "key";
    series.forEach(([name], s) => key.append(el("span", null, svg("svg", { viewBox: "0 0 14 14", "aria-hidden": true }, shape(s, 7, 7)), name)));
    key.append(el("span", "At equal values the second mark covers the first."));
    parts.push(key);
  }
  box.replaceChildren(...parts);
}

const pair = results => [["Chihuahuas found", results.map(r => r.metrics.found)], ["Correct yes answers", results.map(r => r.metrics.correct)]];

function table(node, head, rows) {
  const tr = (cells, tag) => el("tr", null, ...cells.map(c => c instanceof Node ? el(tag, null, c) : el(tag, c)));
  node.replaceChildren(el("thead", null, tr(head, "th")), el("tbody", null, ...rows.map(r => tr(r, "td"))));
  return node;
}

function overview() {
  const ready = data.runs.filter(done), last = ready.at(-1), before = ready.at(-2);
  $("status").hidden = !data.status;
  $("status").textContent = data.status;
  $("tiles").replaceChildren(...(last ? [["Chihuahuas found", "found", true], ["Correct yes answers", "correct", true], ["Right overall", "right", false]].map(([name, key, goal]) => {
    const now = last.metrics[key], old = before?.metrics[key], tile = el("div", null, el("span", name));
    tile.className = "tile";
    tile.append(goal ? graded(now, "strong") : el("strong", pct(now)));
    const small = el("span", old == null || now == null ? "" : `${now - old >= 0 ? "+" : ""}${(now - old).toFixed(1)} points vs previous run`);
    small.className = "soft";
    tile.append(small);
    return tile;
  }) : [el("p", "No finished training yet.")]));
  $("note").textContent = last ? `Latest finished run. Goal: at least ${data.goal}% on the first two. The test images change when images are added, so differences between runs are not only due to the model.` : "";
  // Same numbers as in the table, also when a failed run sits in between.
  const numbers = data.runs.map((r, i) => done(r) ? String(i + 1) : null).filter(Boolean);
  if (ready.length) chart($("overTime"), pair(ready), true, "Run", numbers);
  else $("overTime").replaceChildren(el("p", "No finished training yet."));
  table($("runs"), ["Run", "Start", "Images", "Trained on", "Last loss", "Found", "Yes correct", "Right", "Wrong", "Time"], data.runs.map((r, i) => {
    const b = el("button", "Run " + (i + 1));
    b.onclick = () => { chosen = r.time; draw(); $("picked").scrollIntoView(); };
    const state = r.error ? "failed" : done(r) ? null : "running";
    return [b, when(r), total(r) == null ? "–" : num(total(r)), r.trained ? num(r.trained) : "–", r.losses?.length ? r.losses.at(-1).toFixed(3) : "–",
      ...(state ? [state, "–", "–", "–"] : [graded(r.metrics.found), graded(r.metrics.correct), pct(r.metrics.right), `${r.tested - r.right} of ${r.tested}`]),
      "seconds" in r ? time(r.seconds) : "–"];
  }));
}

function detail(run, index) {
  $("picked").textContent = `Run ${index + 1}, ${when(run)}`;
  [...$("runs").tBodies[0].rows].forEach((row, i) => row.classList.toggle("on", i === index));
  const facts = [], laps = run.losses?.length || 0, epochs = run.epochs || [];
  if (run.error) facts.push("Failed: " + run.error);
  if (run.images) facts.push(`Images: ${num(run.images.chihuahua)} chihuahua, ${num(run.images.inte_chihuahua)} not chihuahua`);
  if (run.trained) facts.push(`Training images: ${num(run.trained)} × ${laps} finished epochs = ${num(run.trained * laps)} showings`);
  if (epochs.length) {
    const steps = epochs.reduce((a, e) => a + e.steps, 0), spent = epochs.reduce((a, e) => a + e.seconds, 0);
    facts.push(`Weight updates: ${num(steps)} (batches of up to ${run.batch} images)`);
    if (spent) facts.push(`Training time without test: ${time(spent)}, ${Math.round(run.trained * epochs.length / spent)} images per second`);
  } else facts.push("Weight updates and time per epoch: not saved for this run");
  if ("seconds" in run) facts.push("Whole run: " + time(run.seconds));
  if (done(run)) facts.push(`Tested on ${num(run.tested)} images: found ${run.found} of ${run.real} chihuahuas, missed ${run.metrics.missed}, ${run.metrics.false_yes} false yes`);
  $("data").replaceChildren(...facts.map(f => el("li", f)));
  chart($("loss"), [["Loss", run.losses || []]], false, "Epoch");
  if (epochs.length) chart($("perEpoch"), pair(epochs), true, "Epoch");
  else $("perEpoch").replaceChildren(el("p", MISSING));
  if (run.layers) {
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
      if (STATIC) {  // the images stay on the training computer
        photos.append(el("figure", null, el("figcaption", `${w.file.split("/").pop()}: guessed ${(100 * w.score).toFixed(1)}% chihuahua`)));
        continue;
      }
      const img = el("img");
      img.loading = "lazy"; img.alt = "";
      img.src = "/image/" + w.file.split("/").map(encodeURIComponent).join("/");
      photos.append(el("figure", null, img, el("figcaption", `${w.file.split("/").pop()}: guessed ${(100 * w.score).toFixed(1)}% chihuahua, is ${w.file.startsWith("chihuahua/") ? "chihuahua" : "not chihuahua"}`)));
    }
  }
  $("wrong").replaceChildren(el("p", !wrong ? "Available when the run is finished." : wrong.length ? `${wrong.length} images, worst first.` : "None."), photos);
  $("log").textContent = run.log || "The full log is saved when the run is finished.";
}

// "Stopped?" is also a status, but then nothing runs and a new training is allowed.
const running = () => data.status.startsWith("Training");

async function post(url) {
  try {
    return await (await fetch(url, { method: "POST", headers: { "X-Chihuahua": "1" } })).json();
  } catch {
    return { error: "No contact with app.py." };
  }
}

function publishPanel() {
  if (STATIC) {
    $("trainButton").hidden = $("publishButton").hidden = true;
    $("publishNote").textContent = `Read-only copy, updated ${when({ time: data.exported })}. Train and publish on the training computer.`;
  }
  const ready = data.runs.filter(done), run = ready.at(-1), now = data.published;
  if (STATIC) return;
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
  $("publicNow").textContent = now ? `The public page uses run ${now.number ?? "?"}, published ${when(now)}: found ${pct(now.metrics.found)}, correct yes ${pct(now.metrics.correct)}.`
                                   : "No model is published. The public page answers \"not ready\".";
  const button = $("publishButton");
  button.hidden = !run;
  if (!run) return;
  const number = data.runs.indexOf(run) + 1;
  button.textContent = `Publish run ${number}`;
  button.disabled = running() || now?.run === run.time;
  button.title = running() ? "A training is running." : now?.run === run.time ? "This run is already published." : "";
  button.onclick = async () => {
    const m = run.metrics, below = m.found < data.goal || m.correct == null || m.correct < data.goal;
    const question = `Publish run ${number} to the public page?\n\nThis run: found ${pct(m.found)}, correct yes ${pct(m.correct)}, right ${pct(m.right)}` +
      (now ? `\nPublished now: found ${pct(now.metrics.found)}, correct yes ${pct(now.metrics.correct)}` : "\nPublished now: nothing") +
      (below ? `\n\nBelow the ${data.goal}% goal.` : "");
    if (!confirm(question)) return;
    button.disabled = true;
    const r = await post("/publish");
    $("publishNote").textContent = r.error || r.message;
    shown = ""; refresh.key = null;  // read again at once, so the page shows what is published
  };
}

function draw() {
  publishPanel();
  overview();
  let index = data.runs.findIndex(r => r.time === chosen);
  if (index < 0) index = data.runs.length - 1;
  if (index >= 0) detail(data.runs[index], index);
}

async function refresh() {
  try {
    const text = await (await fetch(STATIC ? "data.json" : "/monitor/data")).text();
    if (text !== shown) {
      data = JSON.parse(text);
      // Only the status line changes between batches; keep the rest still while reading.
      const key = JSON.stringify([data.published?.time, data.runs.map(r => [r.time, r.losses?.length, r.epochs?.length, done(r), r.error])]);
      if (key !== refresh.key) { draw(); refresh.key = key; }
      $("status").hidden = !data.status;
      $("status").textContent = data.status;
      publishPanel();  // a training that starts or ends turns the button off or on
      shown = text;
    }
  } catch {
    $("status").hidden = false;
    $("status").textContent = "No contact with app.py.";
    shown = "";
  }
  setTimeout(refresh, 2000);
}
// Charts are drawn in pixels, so redraw when the width changes, also from 0 when the page
// was opened in a hidden tab.
let drawnWidth;
new ResizeObserver(([entry]) => {
  const width = Math.round(entry.contentRect.width);
  if (data && width && width !== drawnWidth) { drawnWidth = width; draw(); }
}).observe(document.querySelector("main"));
refresh();
