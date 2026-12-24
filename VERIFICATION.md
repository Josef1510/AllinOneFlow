# Verification — AllinOneFlow fork (2026-12-18)

Machine: Windows 11, Node.js 26.13.1, Bun 1.4.2, Python 3.12, PowerShell/Git Bash.

## Portable-package check

The source ZIP was extracted into an empty folder (`C:/aio-test/AllinOneFlow`)
and every check below was run again from that extracted copy:

- `bun install --frozen-lockfile` → PASS (1035 packages, lockfile consistent)
- TypeScript typecheck → PASS (0 errors)
- Electron build + web build → PASS
- Locale checks → PASS
- Unit tests → same result as the working tree (606/609 files pass)

A lockfile mismatch caused by the package rename (`bun.lock` workspace names)
was found by this check and fixed before packaging.

## Checks run and results

| Check | Command | Result |
| --- | --- | --- |
| Dependency install | `bun install --frozen-lockfile` | PASS |
| Locale encoding + interpolation | `node electron/tests/locale-encoding.mjs` | PASS (51 locale files) |
| Locale key coverage | `node electron/tests/locale-coverage.mjs` | PASS (0 missing, 0 orphans) |
| Renderer i18n keys exist | `node electron/tests/locale-source-keys.mjs` | PASS (2625 static keys) |
| TypeScript typecheck | `bun run --cwd electron typecheck` | PASS (0 errors) |
| Electron main/preload/renderer build | `bun run --cwd electron build` | PASS |
| Web UI build | `bun run --cwd electron build:web` | PASS |
| Electron unit tests | `bun run --cwd electron test` | 606/609 test files pass; 5301 tests pass, 37 skipped, 18 fail |
| Packaging contract | `node electron/tests/packaging-contract.mjs` | 1 sub-test fails (EPERM symlink, see below) |
| Python syntax compile | `python -m compileall -q backend cli omnivoice scripts config` | PASS |

### The 18 failing unit tests (environment, not code)

All 18 failing tests fail while creating a symbolic link on Windows without
Developer Mode or administrator rights:

```
Error: EPERM: operation not permitted, symlink ...
```

Files: `terminal-command.test.ts` (14), `python-runtime-discovery.test.ts` (2),
`runtime-project.test.ts` (1). The packaging contract's remaining failure is the
same EPERM symlink in `mas-runtime-bundle.test.mjs`.

They were not bypassed or skipped. Enabling Windows Developer Mode (or running
as administrator) allows Windows to create symlinks, and these tests should pass.

## Avatar video (2026-12-19, this PC)

- `py_compile` passed for `backend/engines/avatar/sidecar.py`,
  `backend/services/avatar_studio.py`, `backend/api/routers/avatar.py` and
  `backend/main.py`; `bun run --cwd electron typecheck` and
  `bun run --cwd electron locale:check` passed (51 locale files, 0 missing).
- Hardware detection on this PC (AMD Radeon RX 9060 XT, 15.9 GB, no NVIDIA)
  selected the DirectML variant: `GET /avatar/status` reported
  `variant=directml`, `renderer=onnx-directml`, `speed=gpu`.
- `POST /avatar/install` ran the isolated venv install and renderer probe
  (`onnx-directml`, 36.0 ms/frame in `device_report`); status became
  `installed=true`.
- `POST /avatar/render` with a generated frontal portrait, Turkish text, the
  PocketTTS engine (`language=tr`, `preset_voice=female_1`) and `emotion=happy`
  produced a 4.00 s, 1024x1024, 25 fps H.264/AAC MP4 (659 KB); `GET
  /avatar/jobs/{id}/video` returned it with HTTP 200. A warm repeat rendered
  4.16 s of narration in about 10 s end to end (TTS + 2.4 s motion prep +
  4.26 s render at 38.9 ms/frame + encode). One frame was extracted and
  inspected: the mouth is open on the spoken sound.
- Not verified: the NVIDIA CUDA, Apple Core ML and CPU-only install paths
  (no such machine here), and a visual walk-through of the Avatar page inside
  the Electron window.

## Avatar speed pass and full API test (2026-12-20, this PC)

A fresh test backend on this PC ran the whole Avatar API:

- Validation: 10 bad requests (missing photo, wrong photo/audio type, no
  text or audio, >4000 chars, unknown emotion, out-of-range head_motion and
  seed, empty files) returned 400/422 with clear messages and left no job
  folder; unknown job and video ids returned 404.
- `/avatar/status`: 2.07 s before, 0.003-0.02 s after the cache (first call
  in a fresh process 3-9 s while Python imports load).
- `POST /avatar/install` while installed: 200 in 0.002 s, status `ready`
  (before the fix it deadlocked on a non-reentrant lock and started a
  reinstall).
- Text render (PocketTTS, `tr`, `female_1`), cold worker: done, 17.7 s wall
  (cold TTS sidecar), 51.5 ms/frame.
- Same photo + text again (warm worker, face reused): done, 5.07 s wall for
  3.36 s of speech, 47.0 ms/frame, `reused_avatar=true` (about 10 s before).
- Uploaded MP3 (56 s speech) with `gestures=auto`, `emotion=neutral`,
  `seed=7`: done, 69.9 s wall (1399 frames, 46.4 ms/frame), 8.8 MB MP4.
- Two renders submitted at once: both done in order, 2.6 s and 5.1 s.
- Photo with no face: job `error` with "no usable frontal face found"; the
  next render with the same worker succeeded. A corrupt photo file now gives
  a plain "Could not read the photo file" message.
- `list_backends()` used to spend about 2 s per call on the GPT-SoVITS probe;
  the probe is now cached for 10 s.
- Not verified: the persistent worker's respawn after the process is killed
  mid-render (logic reviewed, not induced here), and the NVIDIA CUDA, Apple
  Core ML and CPU-only install paths.

## ZONOS3-Mini engine (2026-12-20)

- Added `zonos3` (engine id `zonos3`) to AllinOneFlow, ported from Voicebox
  (`jamiepine/voicebox`, MIT), weights `Zyphra/ZONOS3-Mini-hf` pinned to
  `e39d30df560125d9c434acd5cb0e83e4c2d64e0d` (Apache-2.0). 43 languages
  including Turkish, 27 preset voices, cloning from a reference clip.
- Direct sidecar check on this PC (AMD CPU, app Python 3.11, torch 2.10 CPU,
  transformers 5.15.1): model loads in about 1 s from the cache; Turkish
  preset-voice takes ran at 0.50-1.11x real time (warm ~2x faster than real
  time); clone from a reference clip: 5.7 s audio in 8.5 s (first clone).
  faster-whisper (small) transcribed the generated Turkish audio back to the
  input text almost verbatim, including the cloned take.
- Live API check (temporary backend on port 3911, separate data folder):
  `GET /engines/tts` lists `zonos3` as available with 27 preset voices,
  43 language codes, `isolation_mode=subprocess`, `supports_cloning=true`,
  `supports_voice_design=false`; `GET /v1/models` lists `zonos3`.
  `POST /generate` with `engine=zonos3`: cold 11.1 s, warm 1.8 s (2.6 s for
  a longer take) including effects and watermark; `language=Turkish` name and
  `Auto` (default voice Savannah) work; `ref_audio` upload clone returned
  200 in 5.3 s. Error cases: `speed=1.4` -> 400 "requires default speed and
  duration"; unknown preset voice -> 422 with the 27 valid names; language
  `xx` -> 400 with the standard unsupported-language list.
- `POST /v1/audio/speech` with `model=zonos3`, `voice=Savannah`,
  `language=tr` returned 200 audio/mpeg.
- First weight download into the app HF cache took 182.7 s on this
  connection (2.4 GB, pinned snapshot); cached startup path resolves in
  0.01 s. Weights are now in `%LOCALAPPDATA%\OmniVoice\hf_cache`.
- `scripts/check_model_licenses.py`: no missing record for ZONOS3-Mini (four
  pre-existing sherpa-onnx-tdt entries remain). `scripts/check-docs-drift.py`:
  no drift for `zonos3` (four pre-existing drifts remain: gemini-tts,
  openai-tts, piper and the README catalogue link).
- Not verified: NVIDIA CUDA / ROCm path of this engine (this PC has no CUDA
  in the app Python; it ran on CPU), the Model Catalogue "Models" screen in
  the UI, and xet-accelerated downloads.

## Agent speak surface + local LLM discovery (2026-12-21)

- Added `POST /speak` (JSON in, audio out) and an MCP `speak` tool; both run
  the text through `services.speakable.to_speakable` first (ported from
  Voicebox, MIT).
- `to_speakable` direct check: headings lose `#` and end as a sentence; bold,
  italic, links and inline code lose their markers; links become their text;
  bare URLs become their host; fenced code blocks are dropped; list items and
  table rows become sentences; `snake_case`, `2*3`, `a * b` stay intact; a
  code-only input returns an empty string (400 from `/speak`).
- Live API check (dev app on port 3900, restarted with the new code):
  `POST /speak` with Turkish markdown text + `engine=zonos3` -> 200 `audio/wav`
  with `X-Audio-Id` and `X-Audio-Duration`; `format=mp3` -> 200 `audio/mpeg`;
  code-only text -> 400 "Nothing left to speak after removing markdown
  formatting."; unknown `profile_id` falls back to the default voice, same as
  `/generate`.
- MCP HTTP check through the official `mcp` client against `http://127.0.0.1:3900/mcp`:
  20 tools listed, `speak` present; calling `speak` with Turkish markdown text
  returned audio (1.86 s, `audio_id` 6fc322f0) without error.
- Local LLM: before this change `POST /api/settings/llm-providers/ollama/test`
  failed with `not_found` because the provider's default model `llama3.1` is not
  pulled (Ollama on this PC serves qwen2.5 3b/7b/14b, qwen4, qwen2.5vl). After
  the `resolve_model` change, `resolve_model(ollama)` returns `qwen2.5:14b`
  (discovered from the running server).
- Local LLM end-to-end: `POST /api/settings/llm-providers/ollama/connect`
  returned `{"ok": true, "model": "qwen2.5:14b", "reply": "ok"}`
  (14.6 s cold); `GET /api/settings/llm-providers` then showed `active: ollama`,
  `engine_active: openai-compat`. `POST /tools/direction` with the Turkish
  direction "daha heyecanlı ve hızlı anlat, biraz fısıltı gibi" answered
  `method: llm` with tokens energy=energetic, emotion=hopeful, pace=quick,
  intimacy=whispered.
- Not verified: `POST /speak` behind remote auth/cookie CSRF, and the `/speak`
  screenshot/UI (it is an API-only route).

## Optional TTS engines: Kokoro, Chatterbox, LuxTTS, TADA, MMS-TTS (2026-12-21)

- Added `kokoro`, `chatterbox`, `chatterbox-turbo`, `luxtts`, `tada` and
  `mms-tts` as optional on-demand engines (each its own `backend/engines/`
  package, `_LAZY_REGISTRY` entry, Model Catalogue install spec where
  needed, engine doc, licence record and credit row).
- Sidecar smoke tests with temporary venvs under `%TEMP%\aio_engines`
  (same pip arguments as the installer, Windows CPU, app torch 2.10 CPU on
  the MMS run):
  * Kokoro `en` / `af_heart`: 3.77 s audio, 24 kHz, 19200-sample peak 0.358
    (cold load 8.0 s with weights cached). First run failed because
    `misaki.en` needs the spaCy model `en_core_web_sm`; added the GitHub
    release wheel to the install args.
  * Chatterbox Multilingual `tr` / default voice: 4.52 s audio, 24 kHz,
    peak 0.911. Turbo `en` with `[laugh]`: 3.20 s, 24 kHz, peak 0.381.
    First run failed in `ChatterboxTurboTTS.__init__` with
    `perth.PerthImplicitWatermarker` = None because `pkg_resources` was
    missing; added `setuptools<81` to the install args (perth then imports).
  * LuxTTS `en` with the bundled `tada` sample `ljspeech.wav` as reference:
    1.62 s audio, 48 kHz, peak 0.437.
  * MMS-TTS `tr` (in-app Python): 5.01 s audio, 16 kHz, peak 0.860.
  * Direct language/ref validation checks for every sidecar: Kokoro refuses
    `tr`/`ja` and swaps mismatched voices; Chatterbox refuses `tr` on Turbo;
    LuxTTS refuses a missing reference and a URL; TADA maps `zh` -> aligner
    `ch` and refuses `tr`; MMS maps `tr`/`Turkish`/`ara` and refuses `it`.
  * TADA: package import in the temporary venv OK (`hume-tada==0.1.9`,
    transformers 4.57.6, torch 2.7.0+cpu, bundled `samples/*.wav` present);
    full synthesis not run (see below).
- Live API check (dev app on port 3900, restarted with the new code):
  * `GET /engines/tts`: all six listed with `isolation_mode=subprocess`,
    `supports_cloning` true for chatterbox/turbo/luxtts/tada, false for
    kokoro/mms-tts; `one_click_install=true` for the five installable ones
    (not yet installed here) and `available=true` for `mms-tts`.
  * `GET /v1/audio/capabilities`: kokoro 7 languages (`preset_voices`),
    chatterbox 23 (`clone`, `preset_voices`), chatterbox-turbo 1 with
    reactions `[laugh] [chuckle] [cough]`, luxtts 1 (`clone`), tada 10
    (`clone`), mms-tts 49; platforms `cuda`, `rocm`, `cpu`.
  * `POST /generate` with `engine=mms-tts, language=tr`: cold 34.6 s (includes
    the ~150 MB `facebook/mms-tts-tur` download into the app HF cache),
    200 `audio/wav`, 16 kHz, 5.51 s; warm 200 in 12-14 s (sidecar spawn +
    load) and 0.6 s on a tiny take in the same process. `language=Turkish`
    (name) also 200.
  * `language=it` (no MMS checkpoint): 400 "MMS-TTS does not support
    language 'it'; supported: am, ar, ..." after overriding
    `_check_language` (before that it surfaced as a 500 sidecar error).
  * `POST /v1/audio/speech` with `model=mms-tts, voice=default, language=tr`:
    200 `audio/mpeg`, 21356 bytes.
- Checks: `py_compile` on the 15 new engine files OK; frontend
  `bun run typecheck` OK; `check_model_licenses.py` reports no missing
  record for the new ids or the `facebook/mms-tts-<language>` dynamic asset
  (4 pre-existing `sherpa-onnx-tdt/*` errors remain);
  `check-docs-drift.py` reports no drift for the six new engines (4
  pre-existing drifts remain: gemini-tts, openai-tts, piper and the README
  catalogue link).

## Dubbing with the new engines (2026-12-21)

- Bug found and fixed: `ChatterboxBackend`, `LuxTTSBackend` and `TadaBackend`
  did not forward `ref_audio`/`ref_text` to the sidecar. Reproduced with the
  app's dubbing kwargs (`cache_ref`, `num_step=8`, `duration`, ...):
  LuxTTS raised "LuxTTS needs a reference audio clip"; Chatterbox returned
  audio but ignored the clip. After the fix, LuxTTS synthesized 13,312
  samples at 48 kHz with the reference, and Chatterbox (tr) with a reference
  gave 98,400 samples vs 71,040 without it (cosine similarity -0.01), so the
  reference changes the voice.
- Fixed-voice dubbing (`preset_voice`) tested on temporary backends
  (temp data dir, 2-cue SRT job, CPU):
  * Active engine `mms-tts` without `preset_voice` -> 400 "doesn't support
    voice cloning"; with `preset_voice="default"` -> preview 200 `audio/wav`
    (117,292 bytes) and full dub `done` in 1.9 s (2 segments, `dubbed_en.wav`
    320,044 bytes, both cues `fits`). Unknown preset (`nope`) -> 400 "Unknown
    preset voice".
  * Active engine `kokoro` with `preset_voice="af_heart"` (language
    "English") -> full dub `done` in 9.5 s (2 segments, TTS 8.5 s incl. first
    load, ~4.3 s per segment); `preset_voice="bogus"` -> 400 listing the
    valid voices.
- Checks: `py_compile` on the edited backend files OK; frontend
  `bun run typecheck` (exit 0).
- Not verified: full UI click-through of a dub (the preset-voice picker in
  the timing panel was not viewed), TADA/LuxTTS dubbing through the HTTP API
  (their dubbing-style `backend.generate` calls were tested directly; no
  HTTP dub job was created for them), dubbing with a saved voice profile /
  auto-cloned source speaker on the new engines, and the Batch dubbing path
  (it still requires a cloning engine; it does not send `preset_voice`).
- Not verified: TADA end-to-end synthesis (needs `HF_TOKEN` of an account
  that accepted the Llama 3.2 licence for the gated tokenizer; also 4-8 GB
  of weights), TADA 3B-ml, CUDA/ROCm paths (this PC runs CPU), Kokoro
  Chinese, cloning with a custom reference clip on Chatterbox/TADA (the
  no-clip default path was tested), the Model Catalogue Install button and
  its UI rows (the venvs here were built by hand with the same pip args),
  and the visual UI.

## What was NOT verified here

- **Full end-to-end desktop launch** with real Python/Torch speech engines:
  downloading the multi-GB Python runtime and model weights was out of scope for
  this session. `bun run dev` / `BASLAT.cmd` will install them on first run.
- **Python backend test suite** (`pytest`) — backend dependencies (FastAPI,
  Torch, WhisperX, etc.) are not installed in this environment. Only syntax
  compilation was checked.
- **Installers** (`.exe`, `.dmg`, `.AppImage`, `.deb`) were not built; building
  them needs the electron binaries and code-signing, which were not downloaded.
- **Mobile apps** (`mobile/ios`, `mobile/android`) are not included in this
  source package and were not rebranded.
- **Visual UI review**: the app was not opened on screen. The renderer build
  and component tests pass, but icons/screens should be checked visually.

## Repository, auto-update and support links (2026-12-22)

- Replaced the placeholder repository address with
  `https://github.com/Josef1510/AllinOneFlow` in 117 files (updater
  feed/API/asset route, electron-builder `updateUrl`, `contactLinks.js`,
  `pyproject.toml`, backend links, renderer docs links, tests and docs).
- Support/community UI now shows Instagram and Telegram (`josef_1510`); the
  donation and sponsor sections were removed from the Support page and Home
  community panel. Added `InstagramIcon`/`TelegramIcon` brand marks and the
  `contact.instagram`/`contact.telegram` keys in all 51 locale catalogs.
- Checks: `bun run --cwd electron locale:check` exit 0; `bun run --cwd electron
  typecheck` exit 0; `bun run --cwd electron build` exit 0; focused vitest runs
  passed: `support-settings.test.tsx` (1), `home-page.test.tsx` (21),
  `github-star.test.tsx` (4), `updater.test.ts` (80), `backend-gate.test.tsx`
  (84); `node electron/tests/baked-update-feed.test.mjs` passed.
- Not verified: a real GitHub release on `Josef1510/AllinOneFlow` and a
  live automatic update download (the repo is not pushed yet); visual review
  of the Support/Home/setup screens.

## Published release `v0.6.1` (2026-12-24)

- Release workflow run `51560502542` (attempt 5, workflow_dispatch on `main`,
  inputs `release_tag=v0.6.1`, `publish=true`, `allow_unsigned=true`,
  `phones_later=true`) finished with conclusion `success` on 2026-12-24.
  Attempts 1-4 failed only because the macOS arm64 job was not acquired by a
  runner within the queue limit (GitHub macOS arm64 capacity).
- `releases/latest` returns `v0.6.1`, `draft: false`, `prerelease: false`,
  published 2026-12-24T11:38:01Z.
- Release assets include `AllinOneFlow-0.6.1-win-x64.exe`,
  `AllinOneFlow-0.6.1-win-arm64.exe`, `AllinOneFlow-0.6.1-mac-arm64.dmg`,
  `AllinOneFlow-0.6.1-mac-x64.dmg`, `AllinOneFlow-0.6.1-mac-arm64.zip`,
  `AllinOneFlow-0.6.1-mac-x64.zip`, `AllinOneFlow-0.6.1-linux-x64.AppImage`,
  `AllinOneFlow-0.6.1-linux-x64.deb`, the feeds
  `electron-stable-{win32-x64,win32-arm64,darwin-arm64-mac,darwin-x64-mac,linux-x64-linux}.yml`,
  `SHA256SUMS.txt` and the store artifact manifests.
- `https://github.com/Josef1510/AllinOneFlow/releases/latest/download/electron-stable-win32-x64.yml`
  redirects to `v0.6.1` and returns HTTP 200 with `version: 0.6.1`.
- Not verified: a live automatic update on an installed copy of the app
  (no older installed version exists on this PC), the unsigned-installer
  SmartScreen warning, launching the macOS arm64 build, and visual review of
  the installer screens.
