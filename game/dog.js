import { DOG, GROUND_Y } from "./engine.js";
import { paintDog } from "./dog_painter.js";
import { TAU, shadow } from "./obstacles.js";

const STRIDE_RATE = 21;
const IDLE_RATE = 2.4;
const TOP_SPEED = 860;
const FRAMES = { run: 12, idle: 16, air: 11 };
const SPRITE = { left: -10, top: -70, width: 72, height: 74 };
const sprites = new Map();
let spriteScale = 0;

function poseAt(mode, frame) {
  const key = `${mode}${frame}`;
  if (mode === "air") return { key, mode, phase: 0, rise: (frame / (FRAMES.air - 1)) * 2 - 1 };
  return { key, mode, phase: (frame / FRAMES[mode]) * TAU, rise: 0 };
}

const POSES = Object.entries(FRAMES).flatMap(([mode, count]) => Array.from({ length: count }, (_, frame) => poseAt(mode, frame)));

function poseOf(dog, running, time) {
  if (!dog.onGround) {
    const rise = Math.max(-1, Math.min(1, dog.vy / TOP_SPEED));
    return poseAt("air", Math.round(((rise + 1) / 2) * (FRAMES.air - 1)));
  }
  const mode = running ? "run" : "idle";
  const turns = (time * (running ? STRIDE_RATE : IDLE_RATE)) / TAU;
  return poseAt(mode, Math.floor((turns - Math.floor(turns)) * FRAMES[mode]));
}

function render(pose, dressed, scale) {
  const canvas = document.createElement("canvas");
  canvas.width = Math.ceil(SPRITE.width * scale);
  canvas.height = Math.ceil(SPRITE.height * scale);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(scale, 0, 0, scale, -SPRITE.left * scale, -SPRITE.top * scale);
  paintDog(ctx, pose, dressed);
  return canvas;
}

function sprite(pose, dressed, scale) {
  if (scale !== spriteScale) {
    sprites.clear();
    spriteScale = scale;
  }
  const key = pose.key + dressed;
  if (!sprites.has(key)) sprites.set(key, render(pose, dressed, scale));
  return sprites.get(key);
}

function warmNext(dressed, scale) {
  const missing = POSES.find((pose) => !sprites.has(pose.key + dressed));
  if (missing) sprite(missing, dressed, scale);
}

export function drawDog(ctx, dog, running, time, winter) {
  const lift = GROUND_Y - dog.y;
  shadow(ctx, DOG.x + 26, 54 * (1 - Math.min(lift / 220, 0.45)), 1 - Math.min(lift / 160, 0.7));
  const { a, b } = ctx.getTransform();
  const scale = Math.hypot(a, b);
  const pose = poseOf(dog, running, time);
  const top = Math.round((dog.y + SPRITE.top) * scale) / scale;
  const place = (image) => ctx.drawImage(image, DOG.x + SPRITE.left, top, SPRITE.width, SPRITE.height);
  if (winter < 1) place(sprite(pose, false, scale));
  if (winter > 0) {
    ctx.save();
    ctx.globalAlpha = winter;
    place(sprite(pose, true, scale));
    ctx.restore();
  }
  warmNext(winter > 0, scale);
}
