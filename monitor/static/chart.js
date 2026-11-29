function svg(tag, attrs, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const k in attrs) node.setAttribute(k, attrs[k]);
  node.append(...children);
  return node;
}

function shape(i, x, y) {
  return i ? svg("rect", { x: x - 5, y: y - 5, width: 10, height: 10, class: "mark s1" })
           : svg("circle", { cx: x, cy: y, r: 5, class: "mark s0" });
}

function scale(top) {
  if (!(top > 0)) return [1, 1];
  const base = 10 ** Math.floor(Math.log10(top));
  const step = base * [.1, .2, .5, 1].find(p => top / (base * p) <= 10);
  return [step, Math.max(1, Math.ceil(top / step - 1e-9))];
}

function chart(box, series, percent, xName, labels) {
  const all = series.flatMap(s => s[1]).filter(v => v != null);
  if (!all.length) return box.replaceChildren(el("p", MISSING));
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
