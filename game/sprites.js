import { DOG, GROUND_Y } from "./engine.js";

const TAU = Math.PI * 2;
const FUR = { light: "#E6B47C", base: "#D39A5E", dark: "#A8703F", earInside: "#E9A6A0", eye: "#2B1D14", collar: "#A95C64" };
const WOOL = { red: "#D24E58", deepRed: "#8F2B37", cream: "#F2E6D4", blue: "#3C86A8", deepBlue: "#245E7A" };

function gradient(ctx, x0, y0, x1, y1, ...colors) {
  const result = ctx.createLinearGradient(x0, y0, x1, y1);
  colors.forEach((color, i) => result.addColorStop(i / (colors.length - 1), color));
  return result;
}

function litBall(ctx, x, y, radius, light, dark) {
  const result = ctx.createRadialGradient(x + radius * 0.35, y - radius * 0.4, radius * 0.1, x, y, radius);
  result.addColorStop(0, light);
  result.addColorStop(1, dark);
  return result;
}

function rounded(ctx, fill, x, y, width, height, radius) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.roundRect(x, y, width, height, radius);
  ctx.fill();
}

function oval(ctx, fill, x, y, rx, ry, rotation = 0) {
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

function lines(ctx, stroke, width, segments) {
  ctx.strokeStyle = stroke;
  ctx.lineWidth = width;
  ctx.beginPath();
  for (const [x0, y0, x1, y1] of segments) {
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1, y1);
  }
  ctx.stroke();
}

function shadow(ctx, centerX, width, strength) {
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
    rounded(ctx, WOOL.red, middle - 7, GROUND_Y - 39.5, 14, 3.5, 1.75);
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

function sweater(ctx, x, feet, amount) {
  ctx.save();
  ctx.globalAlpha = amount;
  ctx.save();
  ctx.beginPath();
  ctx.roundRect(x + 9, feet - 28, 29, 17, 8);
  ctx.fillStyle = gradient(ctx, 0, feet - 28, 0, feet - 11, WOOL.red, WOOL.deepRed);
  ctx.fill();
  ctx.clip();
  ctx.fillStyle = WOOL.cream;
  ctx.fillRect(x + 9, feet - 22, 29, 3.5);
  ctx.strokeStyle = "rgba(255, 255, 255, 0.3)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (const row of [feet - 26, feet - 17, feet - 14]) {
    for (let stitch = x + 10; stitch < x + 38; stitch += 4) {
      ctx.moveTo(stitch, row);
      ctx.lineTo(stitch + 2, row + 2);
      ctx.lineTo(stitch + 4, row);
    }
  }
  ctx.stroke();
  ctx.restore();
  rounded(ctx, WOOL.cream, x + 32, feet - 30, 8, 15, 4);
  lines(ctx, "rgba(150, 120, 90, 0.35)", 1, [[x + 34, feet - 29, x + 34, feet - 16], [x + 36, feet - 29, x + 36, feet - 16], [x + 38, feet - 29, x + 38, feet - 16]]);
  ctx.restore();
}

function beanie(ctx, x, feet, amount) {
  const y = feet - (1 - amount) * 12;
  ctx.save();
  ctx.globalAlpha = amount;
  ctx.fillStyle = gradient(ctx, 0, y - 47, 0, y - 38, WOOL.blue, WOOL.deepBlue);
  ctx.beginPath();
  ctx.ellipse(x + 42, y - 39, 10.5, 8, 0, Math.PI, 0);
  ctx.fill();
  lines(ctx, "rgba(255, 255, 255, 0.22)", 1, [36, 39, 42, 45, 48].map((rib) => [x + rib, y - 45, x + rib, y - 40]));
  rounded(ctx, WOOL.cream, x + 30.5, y - 41, 23, 5.5, 2.75);
  oval(ctx, litBall(ctx, x + 42, y - 48.5, 4.5, "#FFFFFF", "#D9CBB5"), x + 42, y - 48.5, 4.5, 4.5);
  ctx.restore();
}

export function drawDog(ctx, dog, running, time, winter) {
  const x = DOG.x;
  const feet = dog.y;
  const lift = GROUND_Y - feet;
  shadow(ctx, x + 26, 52 * (1 - Math.min(lift / 220, 0.45)), 1 - Math.min(lift / 160, 0.7));
  const stride = running && dog.onGround ? Math.sin(time * 22) * 5 : 0;
  rounded(ctx, gradient(ctx, 0, feet - 26, 0, feet - 10, FUR.light, FUR.base), x + 8, feet - 26, 28, 16, 8);
  rounded(ctx, FUR.dark, x + 10 + stride, feet - 12, 5, 12, 2);
  rounded(ctx, FUR.dark, x + 28 - stride, feet - 12, 5, 12, 2);
  rounded(ctx, FUR.base, x + 15 - stride, feet - 12, 5, 12, 2);
  rounded(ctx, FUR.base, x + 33 + stride, feet - 12, 5, 12, 2);
  ctx.beginPath();
  ctx.moveTo(x + 10, feet - 22);
  ctx.quadraticCurveTo(x - 2, feet - 34 + stride / 2, x + 2, feet - 38);
  ctx.lineWidth = 4;
  ctx.strokeStyle = FUR.base;
  ctx.stroke();
  ctx.fillStyle = FUR.collar;
  ctx.fillRect(x + 33, feet - 27, 6, 10);
  if (winter > 0) sweater(ctx, x, feet, winter);
  oval(ctx, litBall(ctx, x + 42, feet - 31, 12, FUR.light, FUR.base), x + 42, feet - 31, 11, 10);
  oval(ctx, FUR.base, x + 52, feet - 28, 6, 4);
  for (const [baseX, tipX] of [[x + 34, x + 30], [x + 44, x + 48]]) {
    shape(ctx, FUR.base, [[baseX, feet - 37], [tipX, feet - 56], [baseX + 9, feet - 39]]);
    shape(ctx, FUR.earInside, [[baseX + 2, feet - 38], [tipX + 1, feet - 51], [baseX + 7, feet - 39]]);
  }
  oval(ctx, FUR.eye, x + 46, feet - 33, 2.6, 2.6);
  oval(ctx, FUR.eye, x + 57, feet - 29, 2, 2);
  if (winter > 0) beanie(ctx, x, feet, winter);
}
