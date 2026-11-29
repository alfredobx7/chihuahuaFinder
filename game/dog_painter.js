import { beanie, sweater } from "./clothes.js";
import { TAU, gradient, lines, litBall, oval } from "./obstacles.js";

const COAT = {
  rust: "#C27A3E",
  apricot: "#D6955A",
  gold: "#E6B176",
  light: "#F1CB97",
  cream: "#F3E2C3",
  white: "#FCF6EA",
  shade: "#D9C29E",
  earInside: "#EFC4AC",
  eye: "#1D1411",
  nose: "#231917",
};
const DEG = Math.PI / 180;
const HIP_Y = -14;
const LEGS = [
  { hipX: 12, phase: 0, hind: true, near: false },
  { hipX: 33, phase: Math.PI, hind: false, near: false },
  { hipX: 15, phase: Math.PI, hind: true, near: true },
  { hipX: 36, phase: 0, hind: false, near: true },
];
const EARS = [
  { from: [34.5, -38], tip: [31.5, -52], to: [41.5, -41.5], edge: 0, outward: 195 },
  { from: [45, -41.5], tip: [55.5, -50.5], to: [51.5, -36.5], edge: 1, outward: -20 },
];

const jitter = (i) => {
  const value = Math.sin(i * 12.9898) * 43758.5453;
  return value - Math.floor(value);
};

function ring(cx, cy, rx, ry, from, to, count, length, width, droop, weight = 0.7) {
  return Array.from({ length: count }, (_, i) => {
    const angle = from + ((to - from) * i) / (count - 1);
    const pointing = angle + (90 - angle) * droop;
    return [cx + Math.cos(angle * DEG) * rx, cy + Math.sin(angle * DEG) * ry, pointing, length * (0.75 + jitter(i + cx) * 0.5), width, weight];
  });
}

const RUFF_BACK = ring(38.5, -24, 6.5, 8.5, -40, 165, 15, 7, 3.4, 0.35);
const RUFF_FRONT = ring(39.5, -22.5, 5, 6.5, -20, 150, 11, 5.5, 2.8, 0.45, 0.85);
const CHEEKS = [[36, -29, 160, 5.5, 2, 0.6], [37, -26, 125, 6, 2.2, 0.6], [52.5, -28, 15, 4.5, 1.8, 0.6], [51, -25.5, 55, 5, 2, 0.6]];
const BELLY = ring(24, -13, 10, 0.5, 185, -5, 11, 6.5, 2, 0.85, 0.9);
const BACK = [[16, -26.5, 185, 7, 1.8, 0.4], [22, -27.3, 182, 7, 1.8, 0.4], [28, -27.4, 178, 6.5, 1.7, 0.4], [33, -27.6, 176, 6, 1.6, 0.4]];
const BREECHES = [[5, -19, 150, 7, 2.4, 0.8], [5.5, -15.5, 130, 8, 2.4, 0.8], [8, -12.5, 112, 7.5, 2.2, 0.8]];

function motion({ mode, phase, rise }) {
  const running = mode !== "idle";
  const trotting = mode === "run";
  const airborne = mode === "air";
  return {
    stride: phase,
    running,
    airborne,
    bob: trotting ? -Math.abs(Math.sin(phase)) * 1.6 : 0,
    tilt: rise * 0.12,
    beat: phase,
    swing: running ? 0.24 : 0.1,
    windX: (running ? -0.3 : 0) + (airborne ? -0.55 : 0),
    windY: -rise * 0.9 + (trotting ? Math.cos(phase * 2) * 0.35 : 0),
  };
}

function strandTip(m, [x, y, angle, length, , weight], phase) {
  const bent = angle * DEG + Math.sin(m.beat + phase) * m.swing * weight;
  const dx = Math.cos(bent) + m.windX * weight;
  const dy = Math.sin(bent) + m.windY * weight;
  const size = Math.hypot(dx, dy) || 1;
  return [x + (dx / size) * length, y + (dy / size) * length];
}

function fur(ctx, m, color, tufts) {
  ctx.fillStyle = color;
  ctx.beginPath();
  tufts.forEach((tuft, i) => {
    const [x, y, angle, length, width] = tuft;
    const [tipX, tipY] = strandTip(m, tuft, i * 1.9);
    const cos = Math.cos(angle * DEG);
    const sin = Math.sin(angle * DEG);
    const midX = x + cos * length * 0.5;
    const midY = y + sin * length * 0.5;
    ctx.moveTo(x - sin * width, y + cos * width);
    ctx.quadraticCurveTo(midX - sin * width * 0.6, midY + cos * width * 0.6, tipX, tipY);
    ctx.quadraticCurveTo(midX + sin * width * 0.6, midY - cos * width * 0.6, x + sin * width, y - cos * width);
  });
  ctx.fill();
}

function wisps(ctx, m, color, tufts) {
  ctx.strokeStyle = color;
  ctx.lineWidth = 0.7;
  ctx.beginPath();
  tufts.forEach((tuft, i) => {
    const [x, y, angle, length] = tuft;
    const [tipX, tipY] = strandTip(m, tuft, i * 2.3 + 1);
    ctx.moveTo(x, y);
    ctx.quadraticCurveTo(x + Math.cos(angle * DEG) * length * 0.5, y + Math.sin(angle * DEG) * length * 0.5, tipX, tipY);
  });
  ctx.stroke();
}

function legPose(leg, m) {
  if (m.airborne) return leg.hind ? [leg.hipX - 7, -4] : [leg.hipX + 7, -5];
  if (!m.running) return [leg.hipX, 0];
  const cycle = m.stride + leg.phase;
  return [leg.hipX + Math.sin(cycle) * 5, -m.bob - Math.max(0, Math.cos(cycle)) * 3.5];
}

function legs(ctx, m, near) {
  const feathering = [];
  for (const leg of LEGS.filter((candidate) => candidate.near === near)) {
    const [pawX, pawY] = legPose(leg, m);
    const kneeX = (leg.hipX + pawX) / 2 + (leg.hind ? -3 : 1.5);
    const kneeY = (HIP_Y + pawY) / 2;
    ctx.strokeStyle = near ? COAT.cream : COAT.shade;
    ctx.lineWidth = near ? 3.4 : 3;
    ctx.beginPath();
    ctx.moveTo(leg.hipX, HIP_Y);
    ctx.quadraticCurveTo(kneeX, kneeY, pawX, pawY);
    ctx.stroke();
    oval(ctx, near ? COAT.white : COAT.cream, pawX + 1, pawY - 1.1, 2.5, 1.5);
    feathering.push([kneeX - 1.2, kneeY - 2.5, 140, 4.5, 1.5, 0.8], [kneeX - 1, kneeY + 1, 130, 3.5, 1.2, 0.8]);
  }
  fur(ctx, m, near ? COAT.white : COAT.shade, feathering);
}

function bodyPath(ctx) {
  ctx.beginPath();
  ctx.ellipse(23, -19.5, 15.5, 7.5, -0.04, 0, TAU);
  ctx.moveTo(19, -19);
  ctx.arc(11, -19, 8, 0, TAU);
  ctx.moveTo(42, -20);
  ctx.arc(34, -20, 8, 0, TAU);
}

function body(ctx, m) {
  fur(ctx, m, COAT.cream, BELLY);
  fur(ctx, m, COAT.cream, BREECHES);
  bodyPath(ctx);
  ctx.fillStyle = gradient(ctx, 0, -28, 0, -11, COAT.apricot, COAT.gold, COAT.cream);
  ctx.fill();
  fur(ctx, m, COAT.apricot, BACK);
}

function bezier([a, b, c, d], t) {
  const u = 1 - t;
  const weights = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t];
  return [0, 1].map((axis) => weights[0] * a[axis] + weights[1] * b[axis] + weights[2] * c[axis] + weights[3] * d[axis]);
}

function tail(ctx, m) {
  const wag = Math.sin(m.beat) * (m.running ? 1.5 : 2.5);
  const back = m.windX * 6;
  const lift = m.windY * 5;
  const spine = [[8, -25], [-1 + back * 0.4, -41 + lift * 0.3], [13 + wag + back * 0.8, -57 + lift * 0.7], [22 + wag + back, -45 + lift]];
  const centerX = spine.reduce((sum, [x]) => sum + x, 0) / 4;
  const centerY = spine.reduce((sum, [, y]) => sum + y, 0) / 4 + 3;
  const outer = [];
  const inner = [];
  for (let i = 0; i < 14; i++) {
    const t = 0.1 + (0.9 * i) / 13;
    const [x, y] = bezier(spine, t);
    const dx = x - centerX;
    const dy = y - centerY;
    const size = Math.hypot(dx, dy);
    const outward = Math.atan2(dy / size + 0.6, dx / size - 0.45) / DEG;
    outer.push([x, y, outward, 5 + 8 * t, 3.2, 0.5 + t * 0.5]);
    if (t > 0.45) inner.push([x, y, Math.atan2(-dy / size + 0.8, -dx / size) / DEG, 3 + 4 * t, 2.6, 0.6]);
  }
  ctx.beginPath();
  ctx.moveTo(...spine[0]);
  ctx.bezierCurveTo(...spine[1], ...spine[2], ...spine[3]);
  ctx.strokeStyle = COAT.cream;
  ctx.lineWidth = 10;
  ctx.stroke();
  ctx.strokeStyle = COAT.gold;
  ctx.lineWidth = 5;
  ctx.stroke();
  fur(ctx, m, COAT.gold, inner);
  fur(ctx, m, COAT.gold, outer.map(([x, y, angle, length, width, weight]) => [x, y, angle, length * 0.7, width + 0.8, weight]));
  fur(ctx, m, COAT.cream, outer.slice(2));
  wisps(ctx, m, COAT.white, outer.slice(7).map(([x, y, angle, length, width, weight]) => [x, y, angle + 10, length * 1.05, width, weight]));
}

function ruff(ctx, m) {
  fur(ctx, m, COAT.cream, RUFF_BACK);
  oval(ctx, COAT.cream, 38.5, -24, 6.8, 8.8);
  fur(ctx, m, COAT.white, RUFF_FRONT);
  fur(ctx, m, COAT.cream, CHEEKS);
}

function ears(ctx, m) {
  const fringe = [];
  for (const { from, tip, to, edge, outward } of EARS) {
    const tipX = tip[0] + m.windX * 0.8;
    const tipY = tip[1] + m.windY * 0.8;
    ctx.fillStyle = COAT.gold;
    ctx.beginPath();
    ctx.moveTo(...from);
    ctx.quadraticCurveTo(from[0] - 1, (from[1] + tipY) / 2, tipX, tipY);
    ctx.quadraticCurveTo(to[0] + 1, (to[1] + tipY) / 2, ...to);
    ctx.fill();
    oval(ctx, COAT.earInside, (from[0] + to[0] + tipX) / 3, (from[1] + to[1] + tipY) / 3 + 1, 2.2, 4.5, (tipX - (from[0] + to[0]) / 2) * 0.08);
    const base = edge ? to : from;
    for (let i = 1; i <= 4; i++) {
      const t = i / 5;
      fringe.push([base[0] + (tipX - base[0]) * t, base[1] + (tipY - base[1]) * t, outward + (edge ? 1 : -1) * 15 * t, 4 - t * 1.5, 1.3, 1]);
    }
  }
  fur(ctx, m, COAT.light, fringe);
}

function head(ctx) {
  oval(ctx, litBall(ctx, 42, -35, 10, COAT.light, COAT.apricot), 43, -33, 9, 8.6);
  oval(ctx, COAT.cream, 45.5, -28.6, 7.2, 4.6);
  oval(ctx, COAT.white, 45.7, -36.6, 1.7, 4.8, 0.08);
  oval(ctx, COAT.white, 47.6, -28.4, 3.9, 2.9);
  oval(ctx, COAT.eye, 42.2, -33.1, 2.5, 2.6);
  oval(ctx, COAT.eye, 49.6, -32.7, 2.2, 2.4);
  oval(ctx, COAT.white, 41.5, -34, 0.8, 0.8);
  oval(ctx, COAT.white, 49, -33.5, 0.7, 0.7);
  oval(ctx, COAT.nose, 48.4, -30, 1.7, 1.25);
  lines(ctx, COAT.rust, 0.7, [[46.6, -27.2, 48.3, -26.6], [48.3, -26.6, 50, -27.3]]);
}

export function paintDog(ctx, pose, dressed) {
  const m = motion(pose);
  ctx.translate(24, m.bob - 20);
  ctx.rotate(m.tilt);
  ctx.translate(-24, 20);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  legs(ctx, m, false);
  tail(ctx, m);
  body(ctx, m);
  if (dressed) sweater(ctx, bodyPath);
  legs(ctx, m, true);
  ruff(ctx, m);
  ears(ctx, m);
  head(ctx);
  if (dressed) beanie(ctx);
}
