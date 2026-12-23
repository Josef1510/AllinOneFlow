// Copy the uv on PATH to electron/build/uv/, where electron-builder.config.mjs
// picks it up as the installer's bundled uv. Run from the repository root with
// VOICESTUDIO_RUST_TARGET set to the package target; a runner of another OS or
// architecture fails here instead of shipping the wrong binary. A macOS runner
// may build the other macOS architecture: it takes the pinned uv build for the
// target from the uv release instead of copying the host binary.
// Used by the release, the packaging rehearsal and the PR release smoke.
import { execFileSync } from 'node:child_process';
import { chmodSync, copyFileSync, mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const expected = process.env.VOICESTUDIO_RUST_TARGET;
const targets = {
  'linux-x64': 'x86_64-unknown-linux-gnu',
  'win32-x64': 'x86_64-pc-windows-msvc',
  'win32-arm64': 'aarch64-pc-windows-msvc',
  'darwin-arm64': 'aarch64-apple-darwin',
  'darwin-x64': 'x86_64-apple-darwin',
};
const host = targets[`${process.platform}-${process.arch}`];
const macCross =
  process.platform === 'darwin' &&
  expected !== host &&
  (expected === 'aarch64-apple-darwin' || expected === 'x86_64-apple-darwin');
let source;
if (host === expected) {
  source = execFileSync(process.platform === 'win32' ? 'where.exe' : 'which', ['uv'], {
    encoding: 'utf8',
  })
    .trim()
    .split(/\r?\n/)[0];
} else if (macCross) {
  const version = execFileSync('uv', ['--version'], { encoding: 'utf8' }).trim().split(/\s+/)[1];
  const url = `https://github.com/astral-sh/uv/releases/download/${version}/uv-${expected}.tar.gz`;
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Could not download ${url}: HTTP ${response.status}`);
  const dir = mkdtempSync(join(tmpdir(), 'uv-cross-'));
  const archive = join(dir, 'uv.tar.gz');
  writeFileSync(archive, Buffer.from(await response.arrayBuffer()));
  execFileSync('tar', ['-xzf', archive, '-C', dir]);
  source = join(dir, `uv-${expected}`, 'uv');
} else {
  throw new Error('Runner architecture does not match package target');
}
const dir = 'electron/build/uv';
mkdirSync(dir, { recursive: true });
const destination = join(dir, `uv-${expected}${process.platform === 'win32' ? '.exe' : ''}`);
copyFileSync(source, destination);
if (process.platform !== 'win32') chmodSync(destination, 0o755);
