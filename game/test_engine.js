import assert from "node:assert/strict";
import {
  DOG, GROUND_Y, OBSTACLES, POINTS_PER_WORLD, TRANSITION_POINTS, WORLDS,
  collides, createGame, obstacleWorld, press, release, score, seededRandom, step, world, worldBlend, worldWeight,
} from "./engine.js";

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

const at = (points) => createGame(seededRandom(7), 0, points);
const blendAt = (points) => worldBlend(at(points));

{
  assert.equal(score(at(440)), 440, "a game can start at a given score");
  const crashed = press(at(440));
  crashed.obstacles = [{ kind: "rock", width: 36, height: 24, x: DOG.x + 10 }];
  crashed.dog = { y: GROUND_Y, vy: 0, onGround: true };
  step(crashed, 1 / 60);
  assert.equal(score(press(crashed)), 440, "running again starts from the same score");
}

{
  assert.deepEqual(WORLDS, ["desert", "jungle", "antarctica"]);
  assert.deepEqual(blendAt(0), { from: "desert", to: "desert", mix: 0 });
  const fadeStart = POINTS_PER_WORLD - TRANSITION_POINTS;
  assert.deepEqual(blendAt(fadeStart - 1), { from: "desert", to: "desert", mix: 0 });
  const middle = blendAt(fadeStart + TRANSITION_POINTS / 2);
  assert.equal(middle.from, "desert");
  assert.equal(middle.to, "jungle");
  assert.ok(middle.mix > 0 && middle.mix < 1, "the mix is partway inside a transition");
  assert.deepEqual(blendAt(POINTS_PER_WORLD), { from: "jungle", to: "jungle", mix: 0 });
  let previous = 0;
  for (let points = fadeStart; points < POINTS_PER_WORLD; points += 0.5) {
    const { mix } = blendAt(points);
    assert.ok(mix >= previous, "the mix only rises during a transition");
    previous = mix;
  }
  assert.ok(previous > 0.99, "the mix reaches the next world before the boundary");
}

{
  const cycle = [0, 1, 2, 3].map((n) => world(at(n * POINTS_PER_WORLD)));
  assert.deepEqual(cycle, ["desert", "jungle", "antarctica", "desert"]);
  assert.equal(world(at(POINTS_PER_WORLD - 1)), "desert");
  const intoIce = blendAt(2 * POINTS_PER_WORLD - 30);
  assert.equal(intoIce.from, "jungle");
  assert.equal(intoIce.to, "antarctica");
  const backToSand = blendAt(3 * POINTS_PER_WORLD - 30);
  assert.equal(backToSand.from, "antarctica");
  assert.equal(backToSand.to, "desert");
  for (const points of [0, 470, 970, 1200, 1470, 2600]) assert.equal(blendAt(points).from, world(at(points)));
  assert.equal(obstacleWorld(at(460)), "desert", "obstacles stay in the old world early in a fade");
  assert.equal(obstacleWorld(at(480)), "jungle", "obstacles follow the new world once it shows more");
  assert.equal(obstacleWorld(at(980)), "antarctica", "no jungle logs on snow");
}

{
  const winter = (points) => worldWeight(blendAt(points), "antarctica");
  assert.equal(winter(0), 0);
  assert.equal(winter(939), 0);
  assert.ok(winter(970) > 0 && winter(970) < 1, "winter clothes fade in on the way into Antarctica");
  assert.equal(winter(1000), 1);
  assert.equal(winter(1439), 1);
  assert.ok(winter(1470) > 0 && winter(1470) < 1, "winter clothes fade out on the way out of Antarctica");
  assert.equal(winter(1500), 0);
  for (const points of [0, 470, 1200, 1490]) {
    const blend = blendAt(points);
    const total = WORLDS.reduce((sum, name) => sum + worldWeight(blend, name), 0);
    assert.ok(Math.abs(total - 1) < 1e-9, "the world weights always add up to one");
  }
}

{
  const game = press(at(2 * POINTS_PER_WORLD));
  for (let i = 0; i < 40; i++) {
    game.nextObstacleIn = 0;
    step(game, 1 / 60);
  }
  const kinds = new Set(game.obstacles.map((o) => o.kind));
  const icy = new Set(OBSTACLES.antarctica.map((o) => o.kind));
  assert.equal(game.phase, "running");
  assert.ok(kinds.size >= 3, "several Antarctica obstacles appear");
  for (const kind of kinds) assert.ok(icy.has(kind), `${kind} belongs in Antarctica`);
}

{
  const jump = press(fresh());
  jump.nextObstacleIn = 99;
  let top = GROUND_Y;
  for (let i = 0; i < 60; i++) top = Math.min(top, step(jump, 1 / 60).dog.y);
  const apex = GROUND_Y - top;
  const secondsToApex = 0.33;
  for (const [name, shapes] of Object.entries(OBSTACLES)) {
    for (const shape of shapes) {
      assert.ok(shape.height < apex, `${name} ${shape.kind} is lower than the jump apex`);
      const game = press(fresh());
      game.nextObstacleIn = 99;
      const centred = DOG.x + DOG.width / 2 - shape.width / 2;
      game.obstacles = [{ ...shape, x: centred + game.speed * secondsToApex }];
      run(game, 1.2);
      assert.equal(game.phase, "running", `a full jump clears ${name} ${shape.kind}`);
    }
  }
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
