# AllinOneFlow — modifications from VoiceStudio

This file records the changes made to the upstream **VoiceStudio** project
(https://github.com/VoiceStudio-Labs/VoiceStudio, AGPL-3.0-only) to create the
**AllinOneFlow** fork. The fork is distributed under the same license, and its
complete corresponding source is this repository.

Date: 2026-12-18
Upstream base: VoiceStudio `main` (version 0.6.1)

## Summary of changes

1. **Rebranding**
   - Product name changed from "VoiceStudio" to "AllinOneFlow" in user-visible
     strings, window/menu titles, docs, packaging metadata and translations.
   - `config/app.json`: `productName` = `AllinOneFlow`, `appId` = `com.allinoneflow.desktop`.
   - `package.json` name `allinoneflow-monorepo`; `electron/package.json` name
     `allinoneflow-electron`; description/homepage/author updated.
   - `pyproject.toml` description/authors updated; package name `omnivoice` and
     the AGPL-3.0-only license are unchanged.
   - Repository/update URLs point to the placeholder organization
     `github.com/Josef1510/AllinOneFlow`.
   - New fork mark: `docs/logo-allinoneflow.svg`.
   - Compatibility identifiers are intentionally kept: Python package
     `omnivoice`, CLI binary `voicestudio`, environment variables
     `OMNIVOICE_*` and `VOICESTUDIO_*`, API headers `X-OmniVoice-*`, data
     directory `omnivoice_data/`, model IDs and engine IDs.

2. **Paid tier and upsells removed**
   - Removed the Pro pricing page (`electron/src/renderer/src/features/pro/`),
     the `/pro` route and navigation/command-palette entries.
   - Removed the "Get Pro" header shortcut, the Pro setup header links, the
     Pro section in Settings → Support, and the "Get Pro" link in the cloud
     sync panel.
   - Removed the `proPage` translations and unused `supportPlans` keys from all
     51 locale catalogs; removed `setupHelp.cloud`.
   - No license checks, usage meters, plan gates or paid feature limits are
     added. Every feature present in this source tree is free and unlimited.

3. **Free/local-first defaults**
   - Upstream cloud account and sync are disabled by default
     (`ALLINONEFLOW_ENABLE_CLOUD=1` plus the existing cloud config is required
     to enable them). Local features are unaffected.
   - Default performance tier is **Fast** for lower first-run latency
     (`backend/services/performance_profiles.py`). Users can still select
     Balanced, Quality or Max.

4. **Docs and notices**
   - `README.md` rewritten; Turkish `README.tr.md` added.
   - This `MODIFICATIONS.md` added; `LICENSE-NOTICE.md` updated to describe the
     fork. `LICENSE` (verbatim AGPL-3.0) and upstream copyright notices are kept.

5. **Lightweight and update additions**
   - `BASLAT.cmd`: bootstrap launcher; installs/checks Node.js (winget), Bun,
     uv, Electron, JS packages and the Python backend on first run.
   - `start.sh`: equivalent launcher checks for macOS/Linux.
   - **Piper engine** (`piper` in `backend/services/tts_backend.py`): fast CPU
     VITS voices (tr_TR x3 + en_US) downloaded from Hugging Face
     (`csukuangfj/vits-piper-*`, pinned revisions) and run through the bundled
     `sherpa-onnx` runtime. Docs: `docs/engines/piper.md`. No new dependency.
   - `.github/workflows/upstream-sync.yml` + `.github/upstream-version`: weekly
     check for a new VoiceStudio release; opens a tracking issue with the
     merge checklist. See `GUNCELLEME.md`.
   - **Gemini-style local voice presets** (`GEMINI_STYLE_PRESETS` in
     `electron/src/shared/utils/constants.js`, shown in Voice Design): 30
     named presets (Zephyr, Puck, Charon, ...) that fill local design
     attributes. They are imitations by name/vibe, not Google's cloud voices.
   - **Quick delivery styles** in the clone Emotion panel
     (`emotion-controls.tsx`): Gemini-style style buttons that fill the
     written direction for engines with `instruct_directs_delivery`.
   - **Gemini TTS engine** (`gemini-tts` in `backend/services/tts_backend.py`):
     optional cloud engine calling Google's Interactions API
     (`gemini-3.8-flash-tts`) with 30 voices and free-text style. Needs internet
     and a Google AI API key (`GEMINI_API_KEY` / `GOOGLE_AI_API_KEY` or the
     Google AI (Gemini) key saved in Settings → Models → LLM). Without a key it
     is listed as unavailable; local engines keep working. Docs:
     `docs/engines/gemini-tts.md`.
   - **OpenAI TTS engine** (`openai-tts` in `backend/services/tts_backend.py`):
     optional cloud engine (`gpt-4o-mini-tts`, 11 voices, free-text style) using
     the OpenAI key from Settings → Models → LLM → OpenAI or `OPENAI_API_KEY`.
     Docs: `docs/engines/openai-tts.md`.
   - **PocketTTS Turkish fine-tune** (`backend/engines/pockettts/main.py`):
     `language=tr` loads `wite-tech/pocket-tts-turkish` (CC-BY-4.0, CPU,
     ~2.6x faster than real time) with 6 built-in voices, voice cloning and
     emotion tags `[mutlu]` `[üzgün]` `[kızgın]` `[şaşkın]` `[sakin]`.
     PocketTTS and Supertonic-3 both install with one click in
     Settings → Models and were tested end-to-end in this fork.
   - **Türkçe dikte modeli** (`sherpa-ufakzeka-kulak` in
     `backend/services/sherpa_dictation.py` + `backend/config/models.yaml`):
     `ufakai/ufakzeka-kulak` (Apache-2.0, 43 MB int8 ONNX, CPU), an offline
     Turkish speech-to-text model for live dictation and transcription.
     Its sherpa files need input gain 8 (`input_gain` on the dictation spec).
     Pinned in `backend/config/model_licenses.json`.
   - **Avatar videosu** (`Avatar` page, `/avatar/*` routes in
     `backend/api/routers/avatar.py` + `backend/services/avatar_studio.py` +
     `backend/engines/avatar/sidecar.py`): one photo + narration text (any
     installed TTS engine) or an audio clip becomes a lip-synced talking-head
     MP4 with Ampixa talkinghead (Apache-2.0, pinned revision). The one-click
     installer picks the runtime from the machine: Core ML on Apple Silicon,
     PyTorch CUDA on NVIDIA, ONNX Runtime DirectML on Windows GPUs (AMD/Intel),
     PyTorch CPU otherwise. Tested on this PC (AMD Radeon RX 9060 XT): DirectML
     real-time path, 38.9 ms/frame warm, 4.16 s Turkish narration rendered in
     about 10 s end to end. A warm sidecar worker (`--serve`) keeps the
     renderer and registered faces loaded between jobs (5.1 s end to end for
     a 3.4 s clip on the second render), `/avatar/status` caches hardware and
     the TTS list (2 s -> 0.02 s), and the shared GPT-SoVITS probe is cached
     for 10 s so engine lists stop waiting on a missing local server.
   - **ZONOS3-Mini engine** (`zonos3` in `backend/services/tts_backend.py` +
     `backend/engines/zonos3/`): ported from Voicebox's experimental engine
     (MIT code, Apache-2.0 weights, pinned revision
     `e39d30df560125d9c434acd5cb0e83e4c2d64e0d`). 43 languages including
     Turkish, 27 preset voices + zero-shot cloning via the speaker encoder,
     44.1 kHz, per-take seed. Runs in a sidecar under the app's own Python
     (no extra install); the 2.4 GB weights download once from Hugging Face.
     Model code vendored under `backend/engines/zonos3/zonos3_mini/` with its
     NOTICE and licence texts. Docs: `docs/engines/zonos3.md`.
   - **Agent `POST /speak` + MCP `speak` tool** (ported from Voicebox, MIT):
     `backend/services/speakable.py` strips markdown from agent-written text
     (headings, code fences, links, emphasis, HTML; URLs become their host)
     and `backend/api/routers/speak.py` exposes one-call JSON speech for agents
     that do not speak MCP (WAV/MP3/Ogg reply, same `X-OmniVoice-Client-Id`
     voice bindings as MCP). The MCP server gains a `speak` tool with the same
     cleaning. Docs: `docs/agentic-voice.md`.
   - **Local LLM model auto-discovery for Ollama** (`services/llm_providers.py`
     `resolve_model`): when the model is still the built-in guess (`llama3.1`)
     and the local Ollama server is reachable, the installed chat model is
     picked automatically instead of failing with "model not found".
   - **Optional on-demand TTS engines: Kokoro, Chatterbox (Multilingual +
     Turbo), LuxTTS, HumeAI TADA, Meta MMS-TTS** (`_LAZY_REGISTRY` entries +
     `backend/engines/{kokoro,chatterbox,luxtts,tada,mms_tts}/` shared sidecar
     installs in `services/sidecar_install.py`). Each engine is picked per use
     in Model Catalogue; the five installable engines create their own venv on
     demand and every weight set downloads once from its pinned HuggingFace
     revision on first synthesis (no manual `pip install`, no up-front
     download):
     * `kokoro` — Kokoro-82M (Apache-2.0): 54 voices, 7 languages (no Turkish),
       24 kHz, CPU-fast; no cloning. Venv: `kokoro==0.9.4`, `misaki[zh]`,
       `en_core_web_sm`, `torch==2.10.0`; ~330 MB weights from
       `hexgrad/Kokoro-82M`.
     * `chatterbox` — Chatterbox Multilingual (MIT, Resemble AI): 23 languages
       incl. Turkish, default built-in voice + cloning, 24 kHz. Venv:
       `chatterbox-tts==0.1.7`, `setuptools<81` (resemble-perth needs
       `pkg_resources`); ~3 GB weights from `ResembleAI/chatterbox`.
     * `chatterbox-turbo` — Chatterbox Turbo (MIT): English, faster,
       `[laugh]` / `[chuckle]` / `[cough]` tags, cloning. Own venv and
       `OMNIVOICE_CHATTERBOX_TURBO_DIR`; ~2 GB weights from
       `ResembleAI/chatterbox-turbo`. Shares the sidecar script with the
       Multilingual engine.
     * `luxtts` — LuxTTS (Apache-2.0, Yatharth Sharma): English, 48 kHz,
       cloning required (no presets), 4 steps. Venv: pinned GitHub revision
       `2f83316…` + LinaCodec with `--no-sources` (its `tool.uv.sources`
       otherwise forces a cu126 torch) + `torch==2.7.0`; ~1 GB weights from
       `YatharthS/LuxTTS`.
     * `tada` — HumeAI TADA (MIT code; weights under Llama 3.2 Community
       Licence): `HumeAI/tada-1b` for English, `HumeAI/tada-3b-ml` for 9 more
       languages (ar zh de es fr it ja pl pt), codec/aligners from
       `HumeAI/tada-codec`; cloning + bundled English prompt; 24 kHz; 4-8 GB
       on first use. Venv: `hume-tada==0.1.9`, `torch==2.7.0`. Marked
       `requires_hf_auth` because the bundled library loads the gated Llama
       3.2 tokenizer from `meta-llama/Llama-3.2-1B`.
     * `mms-tts` — Meta MMS-TTS (weights CC-BY-NC-4.0, non-commercial): no
       install (runs in a sidecar under the app's `transformers` + `torch`),
       49 verified languages incl. Turkish, one fixed voice per language,
       16 kHz, ~150 MB per language downloaded on first use. Language names
       and 3-letter codes accepted; missing languages get a clear 400.
     Sidecar scripts are stdlib-only and load torch/models on first synth, so
     the 30 s spawn handshake always fits; weight downloads report
     `progress` frames with a heartbeat. Docs:
     `docs/engines/{kokoro,chatterbox,luxtts,tada,mms-tts}.md`,
     `docs/engines/README.md`, `docs/features.yaml`, `docs/feature-catalog.md`;
     licences in `backend/config/model_licenses.json` (incl. the dynamic
     `facebook/mms-tts-<language>` family), credits in
     `docs/model-credits.md`, brands in `model-brand-info.ts`.
   - Dubbing fixes and fixed-voice dubbing:
     * The Chatterbox, LuxTTS and TADA backends dropped `ref_audio` /
       `ref_text` before calling the sidecar, so dubbing with them failed
       (LuxTTS: "needs a reference audio clip") or lost the speaker voice
       (Chatterbox used its default voice). They now forward both.
     * `DubRequest.preset_voice` (also on `SegmentPreviewRequest`) picks one
       built-in engine voice for every line; `"default"` means the engine's
       own default voice (e.g. MMS-TTS, which has no preset list). With
       `preset_voice`, dubbing skips clone refs/profiles and no longer
       requires a cloning-capable engine, so fast non-cloning engines
       (Kokoro, MMS-TTS) can dub. The resume key and segment fingerprint
       include `preset_voice`.
     * The Dubbing request (`dub-generation-request.ts`) sends
       `preset_voice` automatically when the active engine reports
       `supports_cloning: false` (the preset chosen in Clone settings, or
       `"default"`); the timing panel renders the Clone page's preset-voice
       picker when the engine has presets (`PresetVoicePicker`).

## Files to update if you publish under a different account/name

- `electron/src/shared/utils/contactLinks.js` (REPO_URL and contact links)
- `package.json`, `electron/package.json`, `pyproject.toml`
- `electron/electron-builder.config.mjs` (updateUrl)
- `config/app.json` (productName, appId)
- `electron/src/main/updater.ts`, `electron/src/main/github-asset-provider.ts`
- `docs/branding.md`

## What is NOT changed

- Model weights and other third-party assets keep their own licenses.
- Upstream commercial-license contact details in historical files are not an
  offer from AllinOneFlow. AllinOneFlow itself is AGPL-3.0-only.

## Repository, automatic updates and support links (2026-12-22)

- The project repository address is now `https://github.com/Josef1510/AllinOneFlow`
  (replaced the placeholder `allinoneflow/AllinOneFlow` in source, tests, docs,
  workflows and packaging metadata). The backend reads `[project.urls].Repository`
  from `pyproject.toml`, now pointing at this repository.
- **Automatic updates:** the built-in Electron updater (`electron-updater`) still
  runs on app start and on a schedule: it reads the latest GitHub Release feed of
  `Josef1510/AllinOneFlow` (`releases/latest/download`, plus the releases
  API for the Beta channel), downloads the new version in the background, and
  installs it on quit. No app code change was needed beyond the address. The
  release flow is documented in `GUNCELLEME.md`.
- **Support and community contacts:** the Support page, Home community panel and
  setup header/footer now link to Instagram (`https://www.instagram.com/josef_1510`)
  and Telegram (`https://t.me/josef_1510`). Email, Discord, X and website
  channels were removed from the UI. The GitHub star button, issues, security
  and contributing links follow `REPO_URL` (the new repository).
  `contactLinks.js` exports `INSTAGRAM_URL` and `TELEGRAM_URL`; `brand-icons.tsx`
  adds `InstagramIcon` and `TelegramIcon`.
- **Fully free appearance:** the donation section (GitHub Sponsors, Ko-fi,
  PayPal) and the sponsor grid/list were removed from the Support page and the
  Home community panel. The Support page now only shows contact channels. All
  features and updates stay free; the AGPL-3.0 license is unchanged.
- Locale catalogs: added `contact.instagram` and `contact.telegram` to all 51
  locales (brand names kept untranslated). Old donate/sponsor strings remain in
  the catalogs but are no longer rendered.
- Tests updated for the new repository address and contacts
  (`support-settings.test.tsx`, `home-page.test.tsx`, `backend-gate.test.tsx`
  and URL expectations across the test suite).
- `GUNCELLEME.md` rewritten with the real repository, the release/publish steps
  and the contact addresses.

## Release workflow and first published release (2026-12-24)

- `.github/workflows/electron-release.yml`: artifact and app names use the
  `AllinOneFlow` product name; the release repository condition is
  `Josef1510/AllinOneFlow`; the phone download steps are skipped when the
  `phones_later` input is true; upstream store/Homebrew/docker/android-repo
  dispatches were removed; the Tauri sunset step runs only when `SUNSET_TAG`
  is set; the mac arm64 package leg runs on the native `macos-15` arm64 runner
  (`macos-14` was retired on 2026-11-02).
- arm64 builds: `scripts/build-omnivoice-tts.sh` and `electron/asr-bundle.mjs`
  set explicit ARM compiler flags for darwin arm64 (`GGML_NATIVE=OFF`,
  `GGML_CPU_ARM_ARCH=armv8.2-a+fp16+dotprod+i8mm`) so the GGUF runtime
  cross-builds on `macos-15-intel`; `electron/scripts/stage-bundled-uv.mjs`
  downloads the target-arch `uv` for macOS cross builds.
- `electron/build/` (Info.plist, icons, dmg background, entitlements) is now
  tracked in git; `electron/package.json` has a maintainer email that passes
  the packaging contract; `electron/tests/windows-installer-smoke.ps1` uses the
  `AllinOneFlow` names.
- `v0.6.1` was published on 2026-12-24 from tag `v0.6.1` (run `51560502542`,
  workflow_dispatch with `publish=true`, `allow_unsigned=true`,
  `phones_later=true`).

## Verification performed for this fork

See `VERIFICATION.md`.
