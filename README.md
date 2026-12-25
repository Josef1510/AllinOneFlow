<div align="center">

<img src="docs/logo-allinoneflow.svg" alt="AllinOneFlow" width="120" />

# AllinOneFlow

### The fully free, local-first AI voice studio

Clone, design, dub, dictate, transcribe and narrate — on your own computer.
No account, no subscription, no usage limits, no paid Pro tier. **AGPL-3.0.**

</div>

---

AllinOneFlow is a community fork of [VoiceStudio](https://github.com/VoiceStudio-Labs/VoiceStudio)
(originally created by Palash Debnath and contributors, AGPL-3.0). It keeps the
complete local voice studio and removes every paid upsell and account wall:

- **100% free and unlimited.** Every feature in the app is free. There is no Pro
  page, no license key, no plan badge, no account requirement and no usage meter.
- **Local-first and private.** Models, voices, projects and transcripts stay on
  your machine. The upstream cloud account/sync backend is off by default.
- **Faster by default.** The default performance profile is **Fast** (lower
  latency). You can switch to Balanced, Quality or Max at any time in Settings.
- **New identity.** Name, app id, window title, packaging names, UI strings and
  translations are rebranded to AllinOneFlow.

## Download

Get the latest installers from
[GitHub Releases](https://github.com/Josef1510/AllinOneFlow/releases/latest):

- Windows: `AllinOneFlow-0.6.1-win-x64.exe` (and `win-arm64.exe`)
- macOS: `AllinOneFlow-0.6.1-mac-arm64.dmg` / `AllinOneFlow-0.6.1-mac-x64.dmg`
- Linux: `AllinOneFlow-0.6.1-linux-x64.AppImage` / `AllinOneFlow-0.6.1-linux-x64.deb`

Installed apps check for updates by themselves and install a new version when
you close the app. Details: [GUNCELLEME.md](GUNCELLEME.md).

## Features

Full feature and engine list: [docs/feature-catalog.md](docs/feature-catalog.md).

| Area | What it does |
| --- | --- |
| Voice cloning | Turn a clean reference recording into speech in that voice (zero-shot, no training) |
| Voice design | Describe a voice in words and generate it |
| Video dubbing | Translate and dub audio or video, timed to the original |
| Avatar | One photo + text or speech → lip-synced talking-head video (picks its runtime per machine) |
| Dictation & transcription | Floating dictation widget and local speech-to-text |
| Narrate & batch | Stories, audiobooks and queued jobs |
| Music & SFX | Local music and sound-effect generation |
| Local API & MCP | OpenAI-compatible local API on `127.0.0.1:3900`, MCP server, recipes and watch folders |

Engines (TTS, ASR, translation) are open models installed on demand from the
Model Manager. Each model keeps its own license — check it before commercial use.
The default bundled OmniVoice weights are **CC-BY-NC (non-commercial)**.

## Quick start (from source)

Requirements: Node.js 22+, [Bun](https://bun.sh) 1.4+, Python 3.11+,
[uv](https://docs.astral.sh/uv/), and git.

```sh
git clone https://github.com/Josef1510/AllinOneFlow.git
cd AllinOneFlow
bun install
bun run dev
```

`bun run dev` installs the Python backend dependencies on first run and opens
the desktop app. Useful commands:

```sh
bun run --cwd electron typecheck   # TypeScript check
bun run --cwd electron build       # build Electron main/preload/renderer
bun run --cwd electron build:web   # build the web UI
bun run --cwd electron test        # unit tests + locale checks
```

## Migrating from VoiceStudio

- Your existing data folder (`omnivoice_data/`) and `OMNIVOICE_*` / `VOICESTUDIO_*`
  environment variables are kept as compatibility names, so local projects and
  scripts keep working.
- The app id changed to `com.allinoneflow.desktop`; on Windows/macOS/Linux the
  new build installs as **AllinOneFlow** and does not overwrite VoiceStudio.
- Voice cloning: use only voices you have permission to clone.

## License and attribution

AllinOneFlow is free software under the **GNU Affero General Public License v3
(AGPL-3.0-only)**. See [LICENSE](LICENSE), [LICENSE-NOTICE.md](LICENSE-NOTICE.md)
and [MODIFICATIONS.md](MODIFICATIONS.md).

- Original project: VoiceStudio, Copyright 2024-present Palash Debnath and
  VoiceStudio contributors (AGPL-3.0-only).
- This fork keeps the same license and publishes its full source.
- Model weights, voices, datasets and third-party dependencies are **not**
  covered by the AGPL license; each keeps its own terms.
- The bundled `omnivoice/` Python package remains Apache-2.0 by its upstream authors.
- Electron components adapted from T3 Code keep their MIT notice
  (`electron/T3CODE-LICENSE.txt`).

Türkçe açıklama ve kurulum için: [README.tr.md](README.tr.md) ve [KURULUM.md](KURULUM.md)

Windows'ta çift tıklayarak başlatmak için: `BASLAT.cmd` · macOS/Linux: `sh start.sh`

## Repository links

The links in this fork point to `github.com/Josef1510/AllinOneFlow`. If you
publish this fork under another account or name, update
`electron/src/shared/utils/contactLinks.js`, `package.json`,
`electron/package.json`, `electron/electron-builder.config.mjs` and the URLs
listed in [MODIFICATIONS.md](MODIFICATIONS.md).
