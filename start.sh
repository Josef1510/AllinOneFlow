#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"

if ! command -v bun >/dev/null 2>&1; then
  echo "Bun is missing. Install it first: https://bun.sh/docs/installation"
  exit 1
fi

if [ ! -d node_modules ]; then
  echo "Installing dependencies..."
  bun install --frozen-lockfile
fi

if [ ! -f electron/node_modules/electron/dist/electron ] 2>/dev/null; then
  if [ -d electron/node_modules/electron ]; then
    echo "Downloading Electron..."
    (cd electron && bun node_modules/electron/install.js) || true
  fi
fi

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is missing. Install it first: https://docs.astral.sh/uv/"
  exit 1
fi

if [ ! -x .venv/bin/python ] 2>/dev/null; then
  echo "Setting up the Python backend (first run)..."
  bun run setup:api
fi

echo "Starting AllinOneFlow..."
bun run --cwd electron dev
