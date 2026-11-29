import assert from "node:assert/strict";
import { DOG, GROUND_Y, POINTS_PER_WORLD, collides, createGame, press, release, score, seededRandom, step, world } from "./engine.js";

const run = (game, seconds, frame = 1 / 60) => {
  for (let t = 0; t < seconds; t += frame) step(game, frame);
  return game;
};
const fresh = () => createGame(seededRandom(7));

{
  const game = fresh();
  run(game, 2);
  assert.equal(game.phase, "ready");
  assert.equal(score(game), 0);
}

{
  const game = press(fresh());
  assert.equal(game.phase, "running");
  assert.ok(game.dog.vy < 0 && !game.dog.onGround);
  game.obstacles = [];
  game.nextObstacleIn = 99;
  let highest = GROUND_Y;
  for (let i = 0; i < 120; i++) {
    step(game, 1 / 60);
    highest = Math.min(highest, game.dog.y);
  }
  assert.ok(GROUND_Y - highest > 100, "a full jump clears the tallest obstacle");
  assert.ok(game.dog.onGround && game.dog.y === GROUND_Y, "the dog lands again");
}

{
  const full = press(fresh());
  const short = release(press(fresh()));
  full.nextObstacleIn = short.nextObstacleIn = 99;
  let fullTop = GROUND_Y, shortTop = GROUND_Y;
  for (let i = 0; i < 60; i++) {
    fullTop = Math.min(fullTop, step(full, 1 / 60).dog.y);
    shortTop = Math.min(shortTop, step(short, 1 / 60).dog.y);
  }
  assert.ok(shortTop > fullTop + 40, "letting go early gives a lower hop");
}

{
  const game = press(fresh());
  game.dog = { y: GROUND_Y, vy: 0, onGround: true };
  game.obstacles = [{ kind: "rock", width: 36, height: 24, x: DOG.x + 10 }];
  step(game, 1 / 60);
  assert.equal(game.phase, "over");
  assert.equal(game.best, score(game));
  const again = press(game);
  assert.equal(again.phase, "ready");
  assert.equal(again.best, game.best);
  assert.equal(again.obstacles.length, 0);
}

{
  const obstacle = { width: 36, height: 24, x: DOG.x };
  assert.ok(!collides({ y: GROUND_Y - 60 }, obstacle), "jumping over clears it");
  assert.ok(!collides({ y: GROUND_Y }, { ...obstacle, x: DOG.x + DOG.width + 5 }), "a gap in front is no hit");
}

{
  const game = press(fresh());
  game.distance = POINTS_PER_WORLD * 10 - 1;
  assert.equal(world(game), "desert");
  game.distance = POINTS_PER_WORLD * 10;
  assert.equal(world(game), "jungle");
  game.distance = POINTS_PER_WORLD * 20;
  assert.equal(world(game), "desert");
}

{
  const game = press(fresh());
  const start = game.speed;
  game.dog.onGround = true;
  let seen = new Set();
  for (let i = 0; i < 60 * 20 && game.phase === "running"; i++) {
    game.obstacles.forEach((o) => seen.add(o.kind));
    if (game.obstacles.some((o) => o.x < DOG.x + DOG.width + 40 && o.x > DOG.x - 20) && game.dog.onGround) press(game);
    step(game, 1 / 60);
  }
  assert.ok(game.speed > start, "the run speeds up");
  assert.ok(seen.size >= 2, "several kinds of obstacles appear");
}
console.log("OK");
