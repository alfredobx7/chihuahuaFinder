import { spawnSync } from 'node:child_process';
import { readdirSync, readFileSync } from 'node:fs';
import { join, posix } from 'node:path';
import { readSettings } from './settings.mjs';

const { isTest } = readSettings(readFileSync(new URL('./settings.json', import.meta.url), 'utf8'));
const excluded = new Set(['node_modules', '__pycache__', 'venv']);

function findTests(folder) {
  return readdirSync(folder, { withFileTypes: true }).flatMap(entry => {
    if (entry.name.startsWith('.') || excluded.has(entry.name)) return [];
    const file = posix.join(folder, entry.name);
    if (entry.isDirectory()) return findTests(file);
    return entry.isFile() && isTest(file) ? [file] : [];
  });
}

const python = join('.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const requested = process.argv.slice(2);
const files = requested.length ? requested : findTests('.').sort();
if (!files.length) throw new Error('No tests found');
for (const file of files) {
  console.log(file);
  const isPython = file.endsWith('.py');
  const args = isPython ? ['-m', file.slice(0, -3).replaceAll('/', '.')] : [file];
  const result = spawnSync(isPython ? python : process.execPath, args, { stdio: 'inherit' });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
}
