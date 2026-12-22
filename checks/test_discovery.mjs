import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';

const folder = mkdtempSync(join(tmpdir(), 'suite-discovery-'));
try {
  for (const file of ['feature/nested/test_future.js', '.agents/test_ignored.js', 'node_modules/test_ignored.js']) {
    mkdirSync(join(folder, file, '..'), { recursive: true });
    writeFileSync(join(folder, file), 'console.log("Suite executed");');
  }
  const run = spawnSync(process.execPath, [fileURLToPath(new URL('./run-test.mjs', import.meta.url))], { cwd: folder, encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.match(run.stdout, /Suite executed/);
  assert.doesNotMatch(run.stdout, /test_ignored/);
} finally {
  rmSync(folder, { recursive: true, force: true });
}
