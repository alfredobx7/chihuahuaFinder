import { GROUND_Y, HEIGHT, WIDTH } from "./engine.js";

const TAU = Math.PI * 2;

export const lerp = (a, b, t) => a + (b - a) * t;
export const hash = (n) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};

function noise(x) {
  const cell = Math.floor(x);
  const f = x - cell;
  return lerp(hash(cell), hash(cell + 1), f * f * (3 - 2 * f));
}

function vertical(ctx, top, bottom, ...colors) {
  const gradient = ctx.createLinearGradient(0, top, 0, bottom);
  colors.forEach((color, i) => gradient.addColorStop(i / (colors.length - 1), color));
  return gradient;
}

function horizontal(ctx, left, right, ...colors) {
  const gradient = ctx.createLinearGradient(left, 0, right, 0);
  colors.forEach((color, i) => gradient.addColorStop(i / (colors.length - 1), color));
  return gradient;
}

function polygon(ctx, fill, points) {
  ctx.beginPath();
  points.forEach(([x, y]) => ctx.lineTo(x, y));
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
}

function tiles(shift, spacing, draw) {
  for (let i = Math.floor(shift / spacing) - 1; i * spacing - shift < WIDTH + spacing; i++) draw(i * spacing - shift, i);
}

function groundRows(travelled, spacing, draw) {
  for (let row = 0; row < 5; row++) {
    const depth = 1 + row * 0.22;
    tiles(travelled * depth, spacing * depth, (x, i) => draw(x + hash(i * 7 + row) * spacing, GROUND_Y + 7 + row * 9 + hash(i + row * 31) * 5, depth, i + row * 1000));
  }
}

function ridge(ctx, shift, base, rise, scale, seed, fill, crest) {
  ctx.beginPath();
  ctx.moveTo(-10, GROUND_Y + 10);
  for (let x = -10; x <= WIDTH + 10; x += 6) {
    const u = (x + shift) / scale + seed;
    ctx.lineTo(x, base - rise * (0.7 * noise(u) + 0.3 * noise(u * 3.1 + 17)));
  }
  ctx.lineTo(WIDTH + 10, GROUND_Y + 10);
  ctx.fillStyle = fill;
  ctx.fill();
  if (!crest) return;
  ctx.strokeStyle = crest;
  ctx.lineWidth = 1.5;
  ctx.stroke();
}

function haze(ctx, rgb, alpha, top, bottom) {
  ctx.fillStyle = vertical(ctx, top, bottom, `rgba(${rgb}, 0)`, `rgba(${rgb}, ${alpha})`);
  ctx.fillRect(0, top, WIDTH, bottom - top);
}

function ground(ctx, top, bottom, edge) {
  ctx.fillStyle = vertical(ctx, GROUND_Y, HEIGHT, top, bottom);
  ctx.fillRect(0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y);
  ctx.fillStyle = edge;
  ctx.fillRect(0, GROUND_Y, WIDTH, 2);
}

function pyramid(ctx, x, width) {
  const base = GROUND_Y - 24;
  const top = base - width * 0.6;
  const apex = x + width * 0.46;
  const edge = x + width * 0.64;
  polygon(ctx, "#C29A74", [[x, base], [apex, top], [edge, base]]);
  polygon(ctx, "#ECCD9C", [[edge, base], [apex, top], [x + width, base]]);
  ctx.beginPath();
  for (let y = top + 6; y < base; y += 4.5) {
    const t = (y - top) / (base - top);
    ctx.moveTo(lerp(apex, x, t), y);
    ctx.lineTo(lerp(apex, x + width, t), y);
  }
  ctx.strokeStyle = "rgba(120, 85, 55, 0.16)";
  ctx.lineWidth = 1;
  ctx.stroke();
}

function desert(ctx, travelled, clock) {
  ridge(ctx, travelled * 0.03, GROUND_Y - 44, 64, 240, 3, "#D3BFB6");
  haze(ctx, "244, 221, 178", 0.7, GROUND_Y - 120, GROUND_Y - 40);
  tiles(travelled * 0.09, 560, (x, i) => {
    if (hash(i) < 0.3) return;
    const left = x + hash(i + 1) * 200;
    pyramid(ctx, left, 110 + hash(i + 2) * 70);
    if (hash(i + 3) > 0.4) pyramid(ctx, left + 150, 60 + hash(i + 4) * 35);
  });
  ridge(ctx, travelled * 0.09, GROUND_Y - 20, 10, 300, 8, "#E9D0A4");
  haze(ctx, "244, 221, 178", 0.45, GROUND_Y - 90, GROUND_Y - 20);
  ridge(ctx, travelled * 0.18, GROUND_Y - 8, 44, 210, 11, vertical(ctx, GROUND_Y - 52, GROUND_Y, "#EECB96", "#D8A766"), "rgba(255, 240, 205, 0.7)");
  ctx.strokeStyle = "rgba(255, 244, 222, 0.16)";
  ctx.lineWidth = 3;
  for (let k = 0; k < 4; k++) {
    ctx.beginPath();
    for (let x = 0; x <= WIDTH; x += 10) ctx.lineTo(x, GROUND_Y - 10 - k * 7 + Math.sin(x * 0.045 + clock * (2 + k * 0.6) + k * 2) * 1.6);
    ctx.stroke();
  }
  ridge(ctx, travelled * 0.4, GROUND_Y + 2, 20, 150, 29, vertical(ctx, GROUND_Y - 22, GROUND_Y, "#E9B877", "#CF9352"), "rgba(255, 236, 196, 0.8)");
  ground(ctx, "#E3B572", "#C48A4B", "#F4D7A0");
  for (const [lift, color] of [[0, "rgba(160, 104, 52, 0.4)"], [1.4, "rgba(255, 236, 196, 0.45)"]]) {
    ctx.beginPath();
    groundRows(travelled, 46, (x, y, s) => {
      ctx.moveTo(x, y - lift);
      ctx.quadraticCurveTo(x + 7 * s, y - lift - 2.5 * s, x + 14 * s, y - lift);
    });
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.4;
    ctx.stroke();
  }
}

function trees(ctx, shift, spacing, trunk, color, seed) {
  tiles(shift, spacing, (x, i) => {
    const left = x + hash(i + seed) * spacing * 0.6;
    const width = trunk * (0.7 + hash(i + seed + 1) * 0.6);
    polygon(ctx, color, [[left - width * 0.6, GROUND_Y], [left, GROUND_Y - 30], [left + width * 0.15, 0], [left + width * 0.85, 0], [left + width, GROUND_Y - 30], [left + width * 1.6, GROUND_Y]]);
    for (let k = -1; k <= 1; k++) {
      ctx.beginPath();
      ctx.ellipse(left + width / 2 + k * width * 2, 34 + hash(i + seed + k + 5) * 34, width * 2.6, width * 1.6, 0, 0, TAU);
      ctx.fill();
    }
  });
}

function jungle(ctx, travelled, clock) {
  ridge(ctx, travelled * 0.03, GROUND_Y - 60, 52, 70, 5, "#A3C5AE");
  haze(ctx, "227, 236, 203", 0.6, GROUND_Y - 150, GROUND_Y - 40);
  trees(ctx, travelled * 0.1, 64, 7, "#89B093", 31);
  haze(ctx, "220, 234, 200", 0.5, 0, GROUND_Y - 10);
  for (let k = 0; k < 4; k++) {
    const x = 470 + k * 70 + Math.sin(clock * 0.3 + k) * 8;
    polygon(ctx, vertical(ctx, 0, GROUND_Y, "rgba(255, 246, 200, 0.24)", "rgba(255, 246, 200, 0)"), [[x, 0], [x + 26 + k * 6, 0], [x - 90 + k * 6, GROUND_Y], [x - 150, GROUND_Y]]);
  }
  trees(ctx, travelled * 0.24, 110, 14, "#4C7653", 47);
  ridge(ctx, travelled * 0.45, GROUND_Y + 2, 22, 34, 13, "#3C6A36", "rgba(150, 190, 110, 0.5)");
  tiles(travelled * 0.6, 420, (x, i) => {
    if (hash(i + 61) < 0.55) return;
    const left = x + hash(i + 62) * 200;
    polygon(ctx, horizontal(ctx, left, left + 34, "#1F3320", "#2E4A2E", "#5D7F45"), [[left - 14, GROUND_Y + 4], [left, GROUND_Y - 40], [left + 3, 0], [left + 31, 0], [left + 34, GROUND_Y - 40], [left + 48, GROUND_Y + 4]]);
  });
  const shift = travelled * 0.5;
  ctx.beginPath();
  ctx.moveTo(-10, -10);
  for (let x = -10; x <= WIDTH + 10; x += 6) ctx.lineTo(x, 18 + 26 * noise((x + shift) / 40 + 9) + 8 * noise((x + shift) / 13));
  ctx.lineTo(WIDTH + 10, -10);
  ctx.fillStyle = vertical(ctx, 0, 52, "#1F3A24", "#2F5533");
  ctx.fill();
  tiles(shift, 90, (x, i) => {
    if (hash(i + 71) < 0.4) return;
    const length = 50 + hash(i + 72) * 110;
    const sway = Math.sin(clock * 1.2 + i) * 6;
    ctx.beginPath();
    ctx.moveTo(x, 24);
    ctx.quadraticCurveTo(x + sway + 10, 24 + length / 2, x + sway, 24 + length);
    ctx.strokeStyle = "#35603A";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = "#3F7A42";
    for (let k = 1; k <= 4; k++) {
      ctx.beginPath();
      ctx.ellipse(x + sway * (k / 4) + (k % 2 ? 4 : -4), 24 + length * (k / 4.4), 5, 2.2, k % 2 ? 0.6 : -0.6, 0, TAU);
      ctx.fill();
    }
  });
  ground(ctx, "#5B6F35", "#3A3A22", "#82A04F");
  const leafColors = ["#7A8F3A", "#8E6B32", "#4F6E2E"];
  groundRows(travelled, 22, (x, y, s, i) => {
    ctx.fillStyle = leafColors[i % 3];
    ctx.beginPath();
    ctx.ellipse(x, y, 4 * s, 1.7 * s, hash(i + 3) * Math.PI, 0, TAU);
    ctx.fill();
  });
}

function iceberg(ctx, x, width, height) {
  const water = GROUND_Y - 34;
  const points = [[x, water], [x + width * 0.1, water - height * 0.75], [x + width * 0.32, water - height], [x + width * 0.58, water - height * 0.94], [x + width * 0.82, water - height * 0.62], [x + width, water]];
  polygon(ctx, "rgba(221, 235, 245, 0.28)", points.map(([px, py]) => [px, water + (water - py) * 0.4]));
  polygon(ctx, horizontal(ctx, x, x + width, "#9FBFD8", "#F7FBFF"), points);
  polygon(ctx, "rgba(110, 150, 190, 0.35)", [[x, water], [x + width * 0.1, water - height * 0.75], [x + width * 0.32, water - height], [x + width * 0.26, water]]);
  ctx.fillStyle = "rgba(160, 220, 230, 0.6)";
  ctx.fillRect(x, water - 1, width, 2);
}

function antarctica(ctx, travelled, clock) {
  ridge(ctx, travelled * 0.025, GROUND_Y - 50, 90, 200, 7, vertical(ctx, GROUND_Y - 140, GROUND_Y - 50, "#EEF4FA", "#BCD2E6"));
  haze(ctx, "242, 242, 236", 0.55, GROUND_Y - 110, GROUND_Y - 46);
  ctx.fillStyle = vertical(ctx, GROUND_Y - 52, GROUND_Y, "#6E93B2", "#3F6788");
  ctx.fillRect(0, GROUND_Y - 52, WIDTH, 52);
  for (let k = 0; k < 12; k++) {
    ctx.fillStyle = `rgba(255, 250, 235, ${0.25 + 0.25 * Math.sin(clock * 3 + k * 1.9)})`;
    ctx.fillRect(670 + Math.sin(k * 7.1) * 18 * (1 + k * 0.3), GROUND_Y - 49 + k * 3.5, 6 + k, 1);
  }
  tiles(travelled * 0.12, 240, (x, i) => {
    if (hash(i + 41) > 0.35) iceberg(ctx, x + hash(i + 42) * 100, 50 + hash(i + 43) * 90, 18 + hash(i + 44) * 34);
  });
  ridge(ctx, travelled * 0.34, GROUND_Y + 2, 30, 170, 19, vertical(ctx, GROUND_Y - 32, GROUND_Y, "#FBFDFF", "#D6E4EF"), "rgba(255, 255, 255, 0.9)");
  ground(ctx, "#F6F9FC", "#CBDCEA", "#FFFFFF");
  ctx.beginPath();
  groundRows(travelled, 52, (x, y, s) => {
    ctx.moveTo(x, y);
    ctx.bezierCurveTo(x + 6 * s, y - 2 * s, x + 12 * s, y + 2 * s, x + 20 * s, y);
  });
  ctx.strokeStyle = "rgba(140, 175, 210, 0.45)";
  ctx.lineWidth = 1.3;
  ctx.stroke();
  groundRows(travelled, 30, (x, y, s, i) => {
    const sparkle = Math.sin(clock * 5 + i * 1.7);
    if (sparkle < 0.6) return;
    ctx.fillStyle = `rgba(255, 255, 255, ${sparkle})`;
    ctx.fillRect(x - s, y, 2 * s, 1);
    ctx.fillRect(x - 0.5, y - s + 0.5, 1, 2 * s);
  });
}

export const LANDSCAPES = { desert, jungle, antarctica };
