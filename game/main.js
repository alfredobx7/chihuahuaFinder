import { HEIGHT, WIDTH, createGame, press, release, score, step, worldBlend, worldWeight } from "./engine.js";
import { drawScenery, drawWeather } from "./scenery.js";
import { drawDog } from "./dog.js";
import { drawObstacle } from "./obstacles.js";

const BEST_SCORE_KEY = "chihuahua-run-best";
const LONGEST_FRAME_SECONDS = 1 / 20;
const requestedStart = Number(new URLSearchParams(location.search).get("start"));
const START_POINTS = Number.isFinite(requestedStart) && requestedStart > 0 ? Math.floor(requestedStart) : 0;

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

let game = createGame(Math.random, readBest(), START_POINTS);

function fitCanvas() {
  const ratio = window.devicePixelRatio || 1;
  canvas.width = WIDTH * ratio;
  canvas.height = HEIGHT * ratio;
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
}

function drawMessage(title, line) {
  context.fillStyle = "rgba(59, 42, 31, 0.78)";
  context.beginPath();
  context.roundRect(WIDTH / 2 - 190, 70, 380, 96, 14);
  context.fill();
  context.fillStyle = "#FFF8EE";
  context.textAlign = "center";
  context.font = "700 28px system-ui, sans-serif";
  context.fillText(title, WIDTH / 2, 110);
  context.font = "16px system-ui, sans-serif";
  context.fillText(line, WIDTH / 2, 142);
}

function draw(clock) {
  const blend = worldBlend(game);
  drawScenery(context, blend, game.distance, clock);
  game.obstacles.forEach((obstacle) => drawObstacle(context, obstacle));
  drawDog(context, game.dog, game.phase === "running", clock, worldWeight(blend, "antarctica"));
  drawWeather(context, blend, game.distance, clock);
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
  if (wasRunning && game.phase === "over" && START_POINTS === 0) saveBest(game.best);
  draw(now / 1000);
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
