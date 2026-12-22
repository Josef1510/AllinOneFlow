# AllinOneFlow — Kokoro-82M (54 voices, 7 languages, CPU-fast, Apache-2.0)

Kokoro-82M (hexgrad, [model card](https://huggingface.co/hexgrad/Kokoro-82M))
is an 82M-parameter StyleTTS2/ISTFTNet model: 24 kHz mono output, **54
release voices** across **8 languages** (American and British English,
Spanish, French, Hindi, Italian, Brazilian Portuguese, Mandarin Chinese,
Japanese) and very fast synthesis even on CPU. Code and weights are
Apache-2.0. No voice cloning.

Engine id: `kokoro`.

## Requirements

- **Model Catalogue → Kokoro → Install** creates the engine's own venv
  (Python 3.11, `kokoro==0.9.4`, `misaki[zh]`, the spaCy model
  `en_core_web_sm` that misaki's English G2P loads, pinned CPU/CUDA `torch`).
  Alternatively install `kokoro` (plus `misaki` and `en_core_web_sm`)
  yourself; the engine then uses the app Python.
- About 330 MB of weights (config, `kokoro-v1_0.pth`, 54 voice packs)
  download once from the pinned HuggingFace revision
  (`f3ff3571791e39611d31c381e3a41a3af07b4987`) on first synthesis.
- GPU is used automatically when PyTorch sees CUDA or ROCm; otherwise CPU.
- Headless/no-UI install: set `OMNIVOICE_KOKORO_DIR` to a folder that holds
  `.venv/Scripts/python.exe` (Windows) or `.venv/bin/python` plus the
  installer's completion marker.

## Use

1. **Settings → Models → TTS**, pick **Kokoro-82M** (Model Catalogue installs
   it; the first synthesis downloads the weights).
2. Pick a **voice** (54 presets; default `af_heart`). A voice from another
   language family is replaced by that language's default voice. British
   voices (`bf_*`, `bm_*`) use the British English pipeline automatically.
3. Pick a **language**: `en`, `es`, `fr`, `hi`, `it`, `pt`, `zh`. `Auto`
   uses American English.
4. **Speed** (0.5–2.0) is supported. No cloning, no text instructions, no
   voice design, no seed, no step/guidance knobs.

Voices per language: English (US) 20 — `af_alloy`, `af_aoede`, `af_bella`,
`af_heart`, `af_jessica`, `af_kore`, `af_nicole`, `af_nova`, `af_river`,
`af_sarah`, `af_sky`, `am_adam`, `am_echo`, `am_eric`, `am_fenrir`,
`am_liam`, `am_michael`, `am_onyx`, `am_puck`, `am_santa`; English (UK) 8 —
`bf_alice`, `bf_emma`, `bf_isabella`, `bf_lily`, `bm_daniel`, `bm_fable`,
`bm_george`, `bm_lewis`; Spanish 3 — `ef_dora`, `em_alex`, `em_santa`;
French 1 — `ff_siwis`; Hindi 4 — `hf_alpha`, `hf_beta`, `hm_omega`,
`hm_psi`; Italian 2 — `if_sara`, `im_nicola`; Portuguese 3 — `pf_dora`,
`pm_alex`, `pm_santa`; Chinese 8 — `zf_xiaobei`, `zf_xiaoni`,
`zf_xiaoxiao`, `zf_xiaoyi`, `zm_yunjian`, `zm_yunxi`, `zm_yunxia`,
`zm_yunyang`.

## Limits

- **Japanese is not exposed**: its G2P needs `misaki[ja]` / pyopenjtalk,
  which has no Windows wheel. The five `jf_*` / `jm_*` voices are therefore
  not selectable here.
- No voice cloning and no voice design: pick a preset voice.
- Inline reaction tags (`[laugh]` etc.) are not declared for this engine.
- One voice pack file per voice sits next to the weights in the snapshot;
  `OMNIVOICE_KOKORO_MODEL_DIR` pointing at a local folder with
  `config.json`, `kokoro-v1_0.pth` and `voices/` skips the download.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `OMNIVOICE_KOKORO_DIR` | unset (installer-managed venv) | Engine venv folder created by Model Catalogue install |
| `OMNIVOICE_KOKORO_MODEL_DIR` | unset (HuggingFace snapshot) | Load a local model folder instead of downloading |
| `OMNIVOICE_KOKORO_RECV_TIMEOUT_S` | `600` | How long the app waits on a quiet engine process |

## Licence

Code and weights: Apache-2.0 (hexgrad). G2P data ships with `misaki`
(Apache-2.0; eSpeak NG phoneme data under GPL-3.0). See
`docs/model-credits.md`.
