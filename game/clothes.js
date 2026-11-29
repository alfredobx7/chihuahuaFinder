import { gradient, lines, litBall, oval, rounded } from "./obstacles.js";

const WOOL = { red: "#D24E58", deepRed: "#8F2B37", cream: "#F2E6D4", blue: "#3C86A8", deepBlue: "#245E7A" };

export function sweater(ctx, outline) {
  ctx.save();
  const base = ctx.getTransform();
  ctx.translate(23, -19.5);
  ctx.scale(1.06, 1.12);
  ctx.translate(-23, 19.5);
  outline(ctx);
  ctx.setTransform(base);
  ctx.clip();
  ctx.fillStyle = gradient(ctx, 0, -29, 0, -10, WOOL.red, WOOL.deepRed);
  ctx.fillRect(13, -30, 30, 22);
  ctx.fillStyle = WOOL.cream;
  ctx.fillRect(13, -22.5, 30, 3.2);
  ctx.fillRect(11, -30, 4, 22);
  ctx.strokeStyle = "rgba(255, 255, 255, 0.3)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (const row of [-26, -17, -14]) {
    for (let stitch = 15; stitch < 42; stitch += 4) {
      ctx.moveTo(stitch, row);
      ctx.lineTo(stitch + 2, row + 2);
      ctx.lineTo(stitch + 4, row);
    }
  }
  ctx.stroke();
  lines(ctx, "rgba(150, 120, 90, 0.35)", 0.8, [[12, -30, 12, -8], [13.8, -30, 13.8, -8]]);
  ctx.restore();
}

export function beanie(ctx) {
  ctx.fillStyle = gradient(ctx, 0, -47, 0, -40, WOOL.blue, WOOL.deepBlue);
  ctx.beginPath();
  ctx.ellipse(44, -40.5, 7, 6.5, 0, Math.PI, 0);
  ctx.fill();
  lines(ctx, "rgba(255, 255, 255, 0.22)", 1, [39.5, 42, 44.5, 47, 49.5].map((rib) => [rib, -45, rib, -41]));
  rounded(ctx, WOOL.cream, 36.5, -42.5, 15, 4.5, 2.25);
  oval(ctx, litBall(ctx, 44, -48, 3.6, "#FFFFFF", "#D9CBB5"), 44, -48, 3.6, 3.6);
}
