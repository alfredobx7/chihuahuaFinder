import { DOG, GROUND_Y, HEIGHT, WIDTH, createGame, press, release, score, step, world } from "./engine.js";

const BEST_SCORE_KEY = "chihuahua-run-best";
const LONGEST_FRAME_SECONDS = 1 / 20;
const THEMES = {
  desert: { skyTop: "#F9E6C3", skyBottom: "#F2C68A", sun: "#F6A04D", far: "#E9B676", near: "#DDA05A", ground: "#D9A35E", groundLine: "#B97E3E" },
  jungle: { skyTop: "#D6EBC8", skyBottom: "#A9CF94", sun: "#F4D35E", far: "#6F9E58", near: "#4E7F3F", ground: "#5E7A35", groundLine: "#3F5524" },
};
const COLORS = { fur: "#D9A066", furDark: "#A8703F", earInside: "#E9A6A0", eye: "#2B1D14", collar: "#A95C64", ink: "#3B2A1F" };

const canvas = document.getElementById("game");
const context = canvas.getContext("2d");
const scoreText = document.getElementById("score");
const bestText = document.getElementById("best");

function readBest() {
  try {
    return Number(localStorage.getItem(BEST_SCORE_KEY)) || 0;
  } catch {
    return 0;
  }
}

function saveBest(value) {
  try {
    localStorage.setItem(BEST_SCORE_KEY, String(value));
  } catch {}
}

let game = createGame(Math.random, readBest());

function fitCanvas() {
  const ratio = window.devicePixelRatio || 1;
  canvas.width = WIDTH * ratio;
  canvas.height = HEIGHT * ratio;
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
}

function hills(color, height, spacing, offset, peak) {
  context.fillStyle = color;
  context.beginPath();
  context.moveTo(0, GROUND_Y);
  for (let x = -spacing - (offset % spacing); x <= WIDTH + spacing; x += spacing / 4) {
    const wave = Math.sin(((x + offset) / spacing) * Math.PI * 2);
    context.lineTo(x, GROUND_Y - height - wave * peak);
  }
  context.lineTo(WIDTH, GROUND_Y);
  context.fill();
}

function trees(color, offset) {
  context.fillStyle = color;
  for (let x = -120 - (offset % 120); x < WIDTH + 120; x += 120) {
    context.fillRect(x + 54, GROUND_Y - 70, 10, 70);
    context.beginPath();
    context.ellipse(x + 59, GROUND_Y - 82, 44, 30, 0, 0, Math.PI * 2);
    context.fill();
  }
}

function drawBackground(theme, name, travelled) {
  const sky = context.createLinearGradient(0, 0, 0, GROUND_Y);
  sky.addColorStop(0, theme.skyTop);
  sky.addColorStop(1, theme.skyBottom);
  context.fillStyle = sky;
  context.fillRect(0, 0, WIDTH, HEIGHT);
  context.fillStyle = theme.sun;
  context.beginPath();
  context.arc(660, 70, 34, 0, Math.PI * 2);
  context.fill();
  hills(theme.far, 60, 420, travelled * 0.15, 18);
  if (name === "jungle") trees(theme.near, travelled * 0.4);
  else hills(theme.near, 28, 260, travelled * 0.35, 10);
  context.fillStyle = theme.ground;
  context.fillRect(0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y);
  context.fillStyle = theme.groundLine;
  context.fillRect(0, GROUND_Y, WIDTH, 3);
  for (let x = -(travelled % 60); x < WIDTH; x += 60) context.fillRect(x, GROUND_Y + 16 + ((x / 60) % 2) * 14, 18, 3);
}

function roundedRect(x, y, width, height, radius) {
  context.beginPath();
  context.roundRect(x, y, width, height, radius);
  context.fill();
}

function drawCactus(x, width, height, arms) {
  context.fillStyle = "#4F8A4B";
  roundedRect(x + width / 2 - 6, GROUND_Y - height, 12, height, 6);
  if (arms) {
    roundedRect(x, GROUND_Y - height * 0.7, 8, height * 0.35, 4);
    roundedRect(x + width - 8, GROUND_Y - height * 0.85, 8, height * 0.4, 4);
    context.fillRect(x + 4, GROUND_Y - height * 0.42, width - 8, 6);
  }
}

function drawObstacle(obstacle) {
  const { x, width, height } = obstacle;
  const top = GROUND_Y - height;
  if (obstacle.kind === "cactus") drawCactus(x, width, height, true);
  else if (obstacle.kind === "tallCactus") drawCactus(x, width, height, true);
  else if (obstacle.kind === "twinCactus") {
    drawCactus(x, width / 2, height, false);
    drawCactus(x + width / 2, width / 2, height * 0.8, false);
  } else if (obstacle.kind === "rock" || obstacle.kind === "stone") {
    context.fillStyle = obstacle.kind === "rock" ? "#A7896B" : "#7E8478";
    context.beginPath();
    context.ellipse(x + width / 2, GROUND_Y - height / 2 + 2, width / 2, height / 2, 0, 0, Math.PI * 2);
    context.fill();
  } else if (obstacle.kind === "log") {
    context.fillStyle = "#7A5233";
    roundedRect(x, top, width, height, 12);
    context.fillStyle = "#B88A5A";
    context.beginPath();
    context.ellipse(x + width - 6, top + height / 2, 6, height / 2 - 2, 0, 0, Math.PI * 2);
    context.fill();
  } else if (obstacle.kind === "stump") {
    context.fillStyle = "#6B4528";
    roundedRect(x, top, width, height, 4);
    context.fillStyle = "#C99A63";
    context.fillRect(x + 3, top, width - 6, 6);
  } else if (obstacle.kind === "bush") {
    context.fillStyle = "#3E6E2F";
    for (const [dx, dy, r] of [[12, 14, 13], [24, 8, 15], [36, 15, 12]]) {
      context.beginPath();
      context.arc(x + dx, top + dy + 6, r, 0, Math.PI * 2);
      context.fill();
    }
  }
}

function drawDog(dog, running, time) {
  const x = DOG.x;
  const feet = dog.y;
  const stride = running && dog.onGround ? Math.sin(time * 22) * 5 : 0;
  context.fillStyle = COLORS.fur;
  roundedRect(x + 8, feet - 26, 28, 16, 8);
  context.fillStyle = COLORS.furDark;
  roundedRect(x + 10 + stride, feet - 12, 5, 12, 2);
  roundedRect(x + 28 - stride, feet - 12, 5, 12, 2);
  context.fillStyle = COLORS.fur;
  roundedRect(x + 15 - stride, feet - 12, 5, 12, 2);
  roundedRect(x + 33 + stride, feet - 12, 5, 12, 2);
  context.beginPath();
  context.moveTo(x + 10, feet - 22);
  context.quadraticCurveTo(x - 2, feet - 34 + stride / 2, x + 2, feet - 38);
  context.lineWidth = 4;
  context.strokeStyle = COLORS.fur;
  context.stroke();
  context.fillStyle = COLORS.collar;
  context.fillRect(x + 33, feet - 27, 6, 10);
  context.fillStyle = COLORS.fur;
  context.beginPath();
  context.ellipse(x + 42, feet - 31, 11, 10, 0, 0, Math.PI * 2);
  context.fill();
  context.beginPath();
  context.ellipse(x + 52, feet - 28, 6, 4, 0, 0, Math.PI * 2);
  context.fill();
  for (const [baseX, tipX] of [[x + 34, x + 30], [x + 44, x + 48]]) {
    context.fillStyle = COLORS.fur;
    context.beginPath();
    context.moveTo(baseX, feet - 37);
    context.lineTo(tipX, feet - 56);
    context.lineTo(baseX + 9, feet - 39);
    context.fill();
    context.fillStyle = COLORS.earInside;
    context.beginPath();
    context.moveTo(baseX + 2, feet - 38);
    context.lineTo(tipX + 1, feet - 51);
    context.lineTo(baseX + 7, feet - 39);
    context.fill();
  }
  context.fillStyle = COLORS.eye;
  context.beginPath();
  context.arc(x + 46, feet - 33, 2.6, 0, Math.PI * 2);
  context.arc(x + 57, feet - 29, 2, 0, Math.PI * 2);
  context.fill();
}

function drawMessage(title, line) {
  context.fillStyle = "rgba(59, 42, 31, 0.78)";
  roundedRect(WIDTH / 2 - 190, 70, 380, 96, 14);
  context.fillStyle = "#FFF8EE";
  context.textAlign = "center";
  context.font = "700 28px system-ui, sans-serif";
  context.fillText(title, WIDTH / 2, 110);
  context.font = "16px system-ui, sans-serif";
  context.fillText(line, WIDTH / 2, 142);
}

function draw() {
  const name = world(game);
  drawBackground(THEMES[name], name, game.distance);
  game.obstacles.forEach(drawObstacle);
  drawDog(game.dog, game.phase === "running", game.time);
  if (game.phase === "ready") drawMessage("Chihuahua Run", "Press Space or tap to jump");
  if (game.phase === "over") drawMessage("Ouch!", "Press Space or tap to run again");
  scoreText.textContent = String(score(game)).padStart(5, "0");
  bestText.textContent = String(game.best).padStart(5, "0");
}

let previousTime = performance.now();
function frame(now) {
  const seconds = Math.min(LONGEST_FRAME_SECONDS, (now - previousTime) / 1000);
  previousTime = now;
  const wasRunning = game.phase === "running";
  step(game, seconds);
  if (wasRunning && game.phase === "over") saveBest(game.best);
  draw();
  requestAnimationFrame(frame);
}

const JUMP_KEYS = new Set(["Space", "ArrowUp", "KeyW"]);
addEventListener("keydown", (event) => {
  if (!JUMP_KEYS.has(event.code)) return;
  event.preventDefault();
  if (!event.repeat) game = press(game);
});
addEventListener("keyup", (event) => {
  if (JUMP_KEYS.has(event.code)) release(game);
});
canvas.addEventListener("pointerdown", (event) => {
  event.preventDefault();
  game = press(game);
});
addEventListener("pointerup", () => release(game));

fitCanvas();
addEventListener("resize", fitCanvas);
requestAnimationFrame(frame);
