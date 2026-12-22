# AllinOneFlow — Chatterbox Multilingual and Turbo (Resemble AI, MIT)

Chatterbox (Resemble AI, [code](https://github.com/resemble-ai/chatterbox))
is a zero-shot voice-cloning TTS family with MIT code and weights. Two
separate checkpoints are offered, each with its own Model Catalogue install
button, venv and weight snapshot:

| Engine id | Checkpoint | Languages | Weight size | Notes |
| --- | --- | --- | --- | --- |
| `chatterbox` | [ResembleAI/chatterbox](https://huggingface.co/ResembleAI/chatterbox) | 23 incl. **Turkish** | ~3 GB | Default built-in voice + cloning |
| `chatterbox-turbo` | [ResembleAI/chatterbox-turbo](https://huggingface.co/ResembleAI/chatterbox-turbo) | English | ~2 GB | Faster; `[laugh]` `[chuckle]` `[cough]` tags + cloning |

Both output 24 kHz mono. One shared sidecar (`backend/engines/chatterbox/`)
serves both engines; the request picks the checkpoint.

## Requirements

- **Model Catalogue → Chatterbox Multilingual / Chatterbox Turbo → Install**
  creates the engine's own venv (Python 3.11, `chatterbox-tts==0.1.7` from
  PyPI, `setuptools<81` — resemble-perth imports `pkg_resources`, removed in
  setuptools 81, without which the model class fails to load; torch stays at
  upstream's pin, 2.6.0, from plain PyPI). Alternatively install
  `chatterbox-tts` and `setuptools<81` into the app environment yourself.
- Weights download once from the pinned HuggingFace revision on first
  synthesis (`5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18` Multilingual,
  `749d1c1a46eb10492095d68fbcf55691ccf137cd` Turbo).
- GPU is used automatically when PyTorch sees CUDA (or MPS); otherwise CPU.
- Headless/no-UI install: set `OMNIVOICE_CHATTERBOX_DIR` (Multilingual) or
  `OMNIVOICE_CHATTERBOX_TURBO_DIR` (Turbo) to the installer-managed folder.

## Use

1. **Settings → Models → TTS**, pick **Chatterbox Multilingual** or
   **Chatterbox Turbo** and install it from Model Catalogue.
2. **Default voice (no reference clip):** leave the voice on `default`. The
   checkpoint's shipped default conditioning (`conds.pt`) is used.
3. **Voice cloning:** pick a saved voice profile (5–15 s clean reference
   clip; only the first 15 s are used). No transcript is needed. After a
   cloned take, a later request without a clip returns to the default voice.
4. **Language:** Multilingual accepts `ar`, `da`, `de`, `el`, `en`, `es`,
   `fi`, `fr`, `he`, `hi`, `it`, `ja`, `ko`, `ms`, `nl`, `no`, `pl`, `pt`,
   `ru`, `sv`, `sw`, `tr`, `zh` (default `en`). Turbo is English-only and
   refuses other languages with a hint to use Multilingual.
5. **Turbo tags:** write `[laugh]`, `[chuckle]` or `[cough]` directly in the
   text (English). Multilingual does not declare inline tags.

## Limits

- No speed control, no seed, no step/guidance knobs, no text instructions
  and no voice design: pick the default voice or a reference clip.
- Turbo accepts English only.
- The reference clip is checked for existence only; a URL is refused.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `OMNIVOICE_CHATTERBOX_DIR` | unset | Multilingual engine venv folder (installer) |
| `OMNIVOICE_CHATTERBOX_TURBO_DIR` | unset | Turbo engine venv folder (installer) |
| `OMNIVOICE_CHATTERBOX_MODEL_DIR` | unset (HuggingFace snapshot) | Local Multilingual weights folder |
| `OMNIVOICE_CHATTERBOX_TURBO_MODEL_DIR` | unset (HuggingFace snapshot) | Local Turbo weights folder |
| `OMNIVOICE_CHATTERBOX_RECV_TIMEOUT_S` | `900` | Quiet-engine wait for Multilingual |
| `OMNIVOICE_CHATTERBOX_TURBO_RECV_TIMEOUT_S` | `900` | Quiet-engine wait for Turbo |

## Licence

Code and weights: MIT (Resemble AI). See `docs/model-credits.md`.
