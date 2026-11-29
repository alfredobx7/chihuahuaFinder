import { GROUND_Y } from "./engine.js";

export const TAU = Math.PI * 2;
const SCARF_RED = "#D24E58";

export function gradient(ctx, x0, y0, x1, y1, ...colors) {
  const result = ctx.createLinearGradient(x0, y0, x1, y1);
  colors.forEach((color, i) => result.addColorStop(i / (colors.length - 1), color));
  return result;
}

export function litBall(ctx, x, y, radius, light, dark) {
  const result = ctx.createRadialGradient(x + radius * 0.35, y - radius * 0.4, radius * 0.1, x, y, radius);
  result.addColorStop(0, light);
  result.addColorStop(1, dark);
  return result;
}

export function rounded(ctx, fill, x, y, width, height, radius) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.roundRect(x, y, width, height, radius);
  ctx.fill();
}

export function oval(ctx, fill, x, y, rx, ry, rotation = 0) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.ellipse(x, y, rx, ry, rotation, 0, TAU);
  ctx.fill();
}

function shape(ctx, fill, points) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  points.forEach(([x, y]) => ctx.lineTo(x, y));
  ctx.closePath();
  ctx.fill();
}

export function lines(ctx, stroke, width, segments) {
  ctx.strokeStyle = stroke;
  ctx.lineWidth = width;
  ctx.beginPath();
  for (const [x0, y0, x1, y1] of segments) {
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1, y1);
  }
  ctx.stroke();
}

export function shadow(ctx, centerX, width, strength) {
  ctx.save();
  ctx.translate(centerX - 4, GROUND_Y + 1);
  ctx.scale(1, 0.2);
  const fade = ctx.createRadialGradient(0, 0, 0, 0, 0, width / 2);
  fade.addColorStop(0, `rgba(40, 28, 36, ${0.4 * strength})`);
  fade.addColorStop(1, "rgba(40, 28, 36, 0)");
  ctx.fillStyle = fade;
  ctx.beginPath();
  ctx.arc(0, 0, width / 2, 0, TAU);
  ctx.fill();
  ctx.restore();
}

function cactus(ctx, x, width, height, arms) {
  const column = (left, top, w, h) => rounded(ctx, gradient(ctx, left, 0, left + w, 0, "#2E6237", "#5E9E57", "#3F7D44"), left, top, w, h, w / 2);
  const middle = x + width / 2;
  if (arms) {
    column(x, GROUND_Y - height * 0.7, 8, height * 0.35);
    column(x + width - 8, GROUND_Y - height * 0.85, 8, height * 0.4);
    rounded(ctx, "#3F7D44", x + 3, GROUND_Y - height * 0.42, width - 6, 6, 3);
  }
  column(middle - 6, GROUND_Y - height, 12, height);
  lines(ctx, "rgba(25, 60, 30, 0.35)", 1, [[middle - 2, GROUND_Y - height + 4, middle - 2, GROUND_Y], [middle + 2.5, GROUND_Y - height + 4, middle + 2.5, GROUND_Y]]);
}

function boulder(ctx, x, width, height, light, dark) {
  ctx.lineJoin = "round";
  ctx.lineWidth = 3;
  ctx.strokeStyle = dark;
  shape(ctx, litBall(ctx, x + width / 2, GROUND_Y - height / 2, width * 0.6, light, dark), [[x + 1, GROUND_Y], [x + width * 0.08, GROUND_Y - height * 0.6], [x + width * 0.35, GROUND_Y - height + 1], [x + width * 0.75, GROUND_Y - height * 0.88], [x + width - 1, GROUND_Y - height * 0.35], [x + width * 0.95, GROUND_Y]]);
  ctx.stroke();
}

function snowball(ctx, x, y, radius) {
  oval(ctx, litBall(ctx, x, y, radius, "#FFFFFF", "#C2D5E8"), x, y, radius, radius);
}

const OBSTACLE_ART = {
  cactus: (ctx, x, w, h) => cactus(ctx, x, w, h, true),
  tallCactus: (ctx, x, w, h) => cactus(ctx, x, w, h, true),
  twinCactus: (ctx, x, w, h) => {
    cactus(ctx, x, w / 2, h, false);
    cactus(ctx, x + w / 2, w / 2, h * 0.8, false);
  },
  rock: (ctx, x, w, h) => boulder(ctx, x, w, h, "#D8BE9C", "#8A6C50"),
  stone: (ctx, x, w, h) => {
    boulder(ctx, x, w, h, "#AEB3A4", "#636A5E");
    oval(ctx, "rgba(92, 130, 60, 0.75)", x + w * 0.3, GROUND_Y - h * 0.78, w * 0.22, 3.5, -0.3);
  },
  log: (ctx, x, w, h) => {
    const top = GROUND_Y - h;
    rounded(ctx, gradient(ctx, 0, top, 0, GROUND_Y, "#9A6B45", "#6E4628", "#4B2F1B"), x, top, w, h, h / 2);
    lines(ctx, "rgba(40, 24, 12, 0.4)", 1, [[x + 8, top + 7, x + 30, top + 6], [x + 14, top + 14, x + 40, top + 15], [x + 6, top + 20, x + 26, top + 21]]);
    oval(ctx, "#D2A874", x + w - 7, top + h / 2, 6, h / 2 - 1.5);
    ctx.strokeStyle = "#A97E4E";
    ctx.beginPath();
    ctx.ellipse(x + w - 7, top + h / 2, 3, h / 4, 0, 0, TAU);
    ctx.stroke();
  },
  stump: (ctx, x, w, h) => {
    const top = GROUND_Y - h;
    shape(ctx, "#4A2E19", [[x - 5, GROUND_Y], [x + 2, GROUND_Y - 10], [x + w - 2, GROUND_Y - 10], [x + w + 5, GROUND_Y]]);
    rounded(ctx, gradient(ctx, x, 0, x + w, 0, "#4A2E19", "#7A5232", "#5A3820"), x, top + 3, w, h - 3, 4);
    oval(ctx, "#D0A36C", x + w / 2, top + 4, w / 2 - 1, 4);
    ctx.strokeStyle = "rgba(140, 95, 50, 0.6)";
    ctx.beginPath();
    ctx.ellipse(x + w / 2, top + 4, w / 4, 2, 0, 0, TAU);
    ctx.stroke();
    oval(ctx, "rgba(92, 140, 60, 0.8)", x + 5, top + h * 0.6, 4, 7);
  },
  bush: (ctx, x, w, h) => {
    const top = GROUND_Y - h;
    for (const [dx, dy, r] of [[12, 14, 13], [36, 15, 12], [24, 8, 15]]) oval(ctx, litBall(ctx, x + dx, top + dy + 6, r, "#78AE58", "#2F5A25"), x + dx, top + dy + 6, r, r);
  },
  iceBlock: (ctx, x, w, h) => {
    const top = GROUND_Y - h;
    const depth = 6;
    shape(ctx, "#ECF9FF", [[x, top + depth], [x + depth, top], [x + w, top], [x + w - depth, top + depth]]);
    shape(ctx, "#A9DCF2", [[x + w - depth, top + depth], [x + w, top], [x + w, GROUND_Y - depth], [x + w - depth, GROUND_Y]]);
    shape(ctx, gradient(ctx, 0, top, 0, GROUND_Y, "#D4F1FC", "#86C2DF", "#5C9FC6"), [[x, top + depth], [x + w - depth, top + depth], [x + w - depth, GROUND_Y], [x, GROUND_Y]]);
    lines(ctx, "rgba(255, 255, 255, 0.75)", 1, [[x + 1, top + depth + 1, x + w - depth - 1, top + depth + 1], [x + 8, top + 12, x + 14, top + 19], [x + 14, top + 19, x + 12, top + 26]]);
  },
  snowman: (ctx, x, w) => {
    const middle = x + w / 2;
    lines(ctx, "#6B4A2E", 1.6, [[middle - 8, GROUND_Y - 32, middle - 14, GROUND_Y - 39], [middle + 8, GROUND_Y - 32, middle + 14, GROUND_Y - 38]]);
    snowball(ctx, middle, GROUND_Y - 13, 13);
    snowball(ctx, middle, GROUND_Y - 32, 9.5);
    snowball(ctx, middle, GROUND_Y - 44, 6.5);
    rounded(ctx, SCARF_RED, middle - 7, GROUND_Y - 39.5, 14, 3.5, 1.75);
    for (const [cx, cy] of [[middle - 3, GROUND_Y - 46], [middle + 2, GROUND_Y - 46], [middle - 1, GROUND_Y - 33], [middle - 1, GROUND_Y - 28]]) oval(ctx, "#2A2A2E", cx, cy, 1.2, 1.2);
    shape(ctx, "#F08A24", [[middle - 1, GROUND_Y - 44.5], [middle - 9, GROUND_Y - 43], [middle - 1, GROUND_Y - 42.5]]);
  },
  iceSpikes: (ctx, x, w, h) => {
    for (const [at, width, tall] of [[0, 0.3, 0.6], [0.2, 0.32, 1], [0.48, 0.28, 0.7], [0.68, 0.32, 0.85]]) {
      const left = x + at * w;
      const right = left + width * w;
      shape(ctx, gradient(ctx, left, 0, right, 0, "#7FB4D6", "#CFEAF8", "#F2FBFF"), [[left, GROUND_Y], [(left + right) / 2, GROUND_Y - tall * h], [right, GROUND_Y]]);
    }
  },
  penguin: (ctx, x, w) => {
    const middle = x + w / 2;
    oval(ctx, "#F08A24", middle - 4, GROUND_Y - 1.5, 5, 2);
    oval(ctx, "#F08A24", middle + 4, GROUND_Y - 1.5, 5, 2);
    oval(ctx, gradient(ctx, x, 0, x + w, 0, "#11151D", "#2C3546"), middle, GROUND_Y - 19, 11, 19);
    oval(ctx, gradient(ctx, x, 0, x + w, 0, "#C9D1DA", "#F6F8FA"), middle - 2, GROUND_Y - 15, 7, 13);
    oval(ctx, "#1A202B", middle + 7, GROUND_Y - 19, 3, 10, 0.3);
    oval(ctx, "#F5C542", middle + 1, GROUND_Y - 31, 3, 2);
    oval(ctx, "#FFFFFF", middle - 4, GROUND_Y - 31, 2, 2);
    oval(ctx, "#111111", middle - 4.5, GROUND_Y - 31, 1, 1);
    shape(ctx, "#E07B22", [[middle - 7, GROUND_Y - 30], [middle - 13, GROUND_Y - 28], [middle - 7, GROUND_Y - 27]]);
  },
};

export function drawObstacle(ctx, obstacle) {
  shadow(ctx, obstacle.x + obstacle.width / 2, obstacle.width * 1.4, 1);
  OBSTACLE_ART[obstacle.kind](ctx, obstacle.x, obstacle.width, obstacle.height);
}
