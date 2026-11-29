export const WIDTH = 800;
export const HEIGHT = 300;
export const GROUND_Y = 250;
export const DOG = { x: 80, width: 46, height: 36 };
export const POINTS_PER_WORLD = 500;
export const WORLDS = ["desert", "jungle"];

const GRAVITY = 2600;
const JUMP_SPEED = 860;
const SHORT_HOP_SPEED = 380;
const START_SPEED = 360;
const MAX_SPEED = 900;
const SPEED_GAIN_PER_SECOND = 9;
const PIXELS_PER_POINT = 10;
const HITBOX_MARGIN = 6;

const OBSTACLES = {
  desert: [
    { kind: "cactus", width: 22, height: 42 },
    { kind: "tallCactus", width: 26, height: 58 },
    { kind: "twinCactus", width: 48, height: 40 },
    { kind: "rock", width: 36, height: 24 },
  ],
  jungle: [
    { kind: "log", width: 54, height: 26 },
    { kind: "stump", width: 30, height: 42 },
    { kind: "bush", width: 46, height: 34 },
    { kind: "stone", width: 34, height: 28 },
  ],
};

export function seededRandom(seed) {
  let value = seed >>> 0;
  return () => {
    value = (value + 0x6d2b79f5) >>> 0;
    let mixed = Math.imul(value ^ (value >>> 15), 1 | value);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

export function createGame(random = Math.random, best = 0) {
  return {
    phase: "ready",
    random,
    best,
    time: 0,
    speed: START_SPEED,
    distance: 0,
    dog: { y: GROUND_Y, vy: 0, onGround: true },
    obstacles: [],
    nextObstacleIn: 1.2,
  };
}

export const score = (game) => Math.floor(game.distance / PIXELS_PER_POINT);
export const world = (game) => WORLDS[Math.floor(score(game) / POINTS_PER_WORLD) % WORLDS.length];

export function press(game) {
  if (game.phase === "over") return createGame(game.random, game.best);
  if (game.phase === "ready") game.phase = "running";
  if (game.dog.onGround) {
    game.dog.vy = -JUMP_SPEED;
    game.dog.onGround = false;
  }
  return game;
}

export function release(game) {
  if (!game.dog.onGround && game.dog.vy < -SHORT_HOP_SPEED) game.dog.vy = -SHORT_HOP_SPEED;
  return game;
}

function spawnObstacle(game) {
  const choices = OBSTACLES[world(game)];
  const shape = choices[Math.floor(game.random() * choices.length)];
  game.obstacles.push({ ...shape, x: WIDTH + shape.width });
  const secondsBetween = 0.75 + game.random() * 0.9;
  game.nextObstacleIn = secondsBetween * Math.max(0.6, START_SPEED / game.speed) + 0.25;
}

export function collides(dog, obstacle) {
  const dogLeft = DOG.x + HITBOX_MARGIN;
  const dogRight = DOG.x + DOG.width - HITBOX_MARGIN;
  const dogBottom = dog.y - HITBOX_MARGIN / 2;
  const obstacleTop = GROUND_Y - obstacle.height + HITBOX_MARGIN;
  return dogRight > obstacle.x + HITBOX_MARGIN && dogLeft < obstacle.x + obstacle.width - HITBOX_MARGIN && dogBottom > obstacleTop;
}

export function step(game, seconds) {
  if (game.phase !== "running") return game;
  game.time += seconds;
  game.speed = Math.min(MAX_SPEED, game.speed + SPEED_GAIN_PER_SECOND * seconds);
  game.distance += game.speed * seconds;

  const dog = game.dog;
  if (!dog.onGround) {
    dog.vy += GRAVITY * seconds;
    dog.y += dog.vy * seconds;
    if (dog.y >= GROUND_Y) {
      dog.y = GROUND_Y;
      dog.vy = 0;
      dog.onGround = true;
    }
  }

  for (const obstacle of game.obstacles) obstacle.x -= game.speed * seconds;
  game.obstacles = game.obstacles.filter((obstacle) => obstacle.x + obstacle.width > -10);
  game.nextObstacleIn -= seconds;
  if (game.nextObstacleIn <= 0) spawnObstacle(game);

  if (game.obstacles.some((obstacle) => collides(dog, obstacle))) {
    game.phase = "over";
    game.best = Math.max(game.best, score(game));
  }
  return game;
}
