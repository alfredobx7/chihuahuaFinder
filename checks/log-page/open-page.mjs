import { spawn } from 'node:child_process';

const OPENERS = { win32: ['rundll32', 'url.dll,FileProtocolHandler'], darwin: ['open'], linux: ['xdg-open'] };

function opener() {
  const chosen = process.env.NOSLOP_BROWSER;
  return chosen ? JSON.parse(chosen) : OPENERS[process.platform];
}

export function openPage(path) {
  const askTheUser = () => console.error(`The log page could not be opened. Open it yourself: ${path}`);
  if (process.env.CI) {
    return;
  }
  try {
    const [program, ...args] = opener();
    const child = spawn(program, [...args, path], { detached: true, stdio: 'ignore', windowsHide: true });
    child.on('error', askTheUser);
    child.unref();
  } catch {
    askTheUser();
  }
}
