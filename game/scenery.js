import { GROUND_Y, HEIGHT, WIDTH, worldWeight } from "./engine.js";
import { LANDSCAPES, hash, lerp } from "./landscapes.js";

const TAU = Math.PI * 2;
const PALETTES = {
  desert: palette({ skyTop: "#4F8FCB", skyMid: "#A9CDE3", skyHorizon: "#F4DDB2", sun: "#FFF8E4", glow: "#FFD889", sunX: 640, sunY: 60, sunSize: 24, glowSize: 170 }),
  jungle: palette({ skyTop: "#5F9C93", skyMid: "#B4D5BD", skyHorizon: "#E3ECCB", sun: "#FFF4CF", glow: "#F3E29C", sunX: 600, sunY: 54, sunSize: 20, glowSize: 210 }),
  antarctica: palette({ skyTop: "#7CA7D4", skyMid: "#C4DBEE", skyHorizon: "#F2F2EC", sun: "#FFFDF5", glow: "#FFDDBB", sunX: 670, sunY: 122, sunSize: 18, glowSize: 190 }),
};
const layers = [];

function palette(values) {
  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return Object.fromEntries(Object.entries(values).map(([key, value]) => [key, typeof value === "string" ? rgb(value) : value]));
}

const css = ([r, g, b], alpha = 1) => `rgba(${Math.round(r)}, ${Math.round(g)}, ${Math.round(b)}, ${alpha})`;
const wrap = (value, size) => ((value % size) + size) % size;

function mixPalette(a, b, t) {
  const mixValue = (key) => (Array.isArray(a[key]) ? a[key].map((v, i) => lerp(v, b[key][i], t)) : lerp(a[key], b[key], t));
  return Object.fromEntries(Object.keys(a).map((key) => [key, mixValue(key)]));
}

function sky(ctx, p) {
  const gradient = ctx.createLinearGradient(0, 0, 0, GROUND_Y);
  [p.skyTop, p.skyMid, p.skyHorizon].forEach((color, i) => gradient.addColorStop(i / 2, css(color)));
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  const glow = ctx.createRadialGradient(p.sunX, p.sunY, 0, p.sunX, p.sunY, p.glowSize);
  glow.addColorStop(0, css(p.glow, 0.85));
  glow.addColorStop(0.25, css(p.glow, 0.35));
  glow.addColorStop(1, css(p.glow, 0));
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  ctx.fillStyle = css(p.sun);
  ctx.beginPath();
  ctx.arc(p.sunX, p.sunY, p.sunSize, 0, TAU);
  ctx.fill();
}

function freshLayer(context, index) {
  const { width, height } = context.canvas;
  layers[index] ??= document.createElement("canvas").getContext("2d");
  const layer = layers[index];
  if (layer.canvas.width !== width || layer.canvas.height !== height) Object.assign(layer.canvas, { width, height });
  layer.setTransform(1, 0, 0, 1, 0, 0);
  layer.globalAlpha = 1;
  layer.globalCompositeOperation = "source-over";
  layer.clearRect(0, 0, width, height);
  layer.setTransform(context.getTransform());
  return layer;
}

export function drawScenery(context, { from, to, mix }, travelled, clock) {
  sky(context, mixPalette(PALETTES[from], PALETTES[to], mix));
  if (mix === 0) return LANDSCAPES[from](context, travelled, clock);
  const outgoing = freshLayer(context, 0);
  LANDSCAPES[from](outgoing, travelled, clock);
  const incoming = freshLayer(context, 1);
  LANDSCAPES[to](incoming, travelled, clock);
  outgoing.setTransform(1, 0, 0, 1, 0, 0);
  outgoing.globalCompositeOperation = "destination-in";
  outgoing.fillStyle = `rgba(0, 0, 0, ${1 - mix})`;
  outgoing.fillRect(0, 0, outgoing.canvas.width, outgoing.canvas.height);
  outgoing.globalCompositeOperation = "lighter";
  outgoing.globalAlpha = mix;
  outgoing.drawImage(incoming.canvas, 0, 0);
  context.drawImage(outgoing.canvas, 0, 0, WIDTH, HEIGHT);
}

export function drawWeather(context, blend, travelled, clock) {
  const amount = worldWeight(blend, "antarctica");
  if (amount === 0) return;
  context.fillStyle = "#FFFFFF";
  for (let i = 0; i < 90; i++) {
    const depth = 0.3 + hash(i * 3.1) * 0.7;
    const x = wrap(hash(i) * WIDTH - travelled * depth * 0.15 - clock * 20 * depth + Math.sin(clock * 1.3 + i) * 12, WIDTH + 20) - 10;
    const y = wrap(hash(i + 0.5) * HEIGHT + clock * 45 * depth, HEIGHT + 10) - 5;
    context.globalAlpha = amount * (0.35 + depth * 0.6);
    context.beginPath();
    context.arc(x, y, 0.8 + depth * 1.8, 0, TAU);
    context.fill();
  }
  context.globalAlpha = 1;
}
