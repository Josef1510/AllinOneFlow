# AllinOneFlow — LuxTTS (English, 48 kHz, fast voice cloning, Apache-2.0)

LuxTTS (Yatharth Sharma, [source](https://github.com/ysharma3501/LuxTTS),
[weights](https://huggingface.co/YatharthS/LuxTTS)) is a fast zero-shot
voice-cloning TTS: **48 kHz** mono output in **4 diffusion steps**, English
only. The code and the weights are Apache-2.0.

Engine id: `luxtts`.

## Requirements

- **Model Catalogue → LuxTTS → Install** creates the engine's own venv from
  the pinned GitHub revision (`2f83316ffc177a72c728e28d155f1f683d7906ca`),
  `linacodec` (pinned codec dependency), `piper_phonemize`, and
  `torch==2.7.0` / `torchaudio==2.7.0` (the host picks `+cpu`, `+cu128` or
  plain). `--no-sources` is required: LinaCodec's `tool.uv.sources` table
  would otherwise force its own cu126 torch index and break the CPU pin.
- About 1 GB of weights download once from the pinned HuggingFace revision
  (`527f245a276a0eb42ea103a7a512bcfd771eb9b6`) on first synthesis.
- GPU is used automatically when PyTorch sees CUDA or ROCm; otherwise CPU
  (ONNX runtime). On the CPU path the upstream code also fetches
  `openai/whisper-tiny` for its text normaliser.
- Headless/no-UI install: set `OMNIVOICE_LUXTTS_DIR` to the
  installer-managed folder.

## Use

1. **Settings → Models → TTS**, pick **LuxTTS** and install it from Model
   Catalogue.
2. **Voice cloning is mandatory**: choose a saved voice profile or a
   reference clip (3–10 s clean speech, English). There are no preset
   voices; a request without a clip is refused with a clear message.
3. **Language**: English (`en`; `Auto`).
4. **Speed** (0.5–2.0) is supported. Long text is split into sentence
   chunks of about 180 characters and joined with a 120 ms pause.

## Limits

- English only. No voice design, no text instructions, no seed, no
  step/guidance knobs.
- The reference clip is checked for existence only; a URL is refused.
- The prompt encoder uses up to 5 s of the clip (clipped to its length).
- Output is 48 kHz and skips the app's down-sampled mastering pass; loudness
  normalisation still applies.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `OMNIVOICE_LUXTTS_DIR` | unset | Engine venv folder (installer) |
| `OMNIVOICE_LUXTTS_MODEL_DIR` | unset (HuggingFace snapshot) | Local weights folder |
| `OMNIVOICE_LUXTTS_RECV_TIMEOUT_S` | `600` | How long the app waits on a quiet engine process |

## Licence

Code and LuxTTS weights: Apache-2.0 (Yatharth Sharma). The pinned
LinaCodec codec and the Whisper-tiny text normaliser carry their own
upstream terms; see `docs/model-credits.md`.
