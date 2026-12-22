# AllinOneFlow — HumeAI TADA (1B English / 3B-ml 9 languages, cloning)

TADA (Hume AI, [code](https://github.com/HumeAI/tada),
[1B](https://huggingface.co/HumeAI/tada-1b),
[3B-ml](https://huggingface.co/HumeAI/tada-3b-ml)) is a text-to-acoustic TTS
built on Llama 3.2. The code is MIT; the weights are under the **Llama 3.2
Community Licence**. Output is 24 kHz mono. The engine picks the checkpoint
from the requested language:

| Language | Checkpoint | Weights | Aligner |
| --- | --- | --- | --- |
| `en` (or `Auto`) | `HumeAI/tada-1b` | ~4 GB | English |
| `ar`, `zh`, `de`, `es`, `fr`, `it`, `ja`, `pl`, `pt` | `HumeAI/tada-3b-ml` | ~8 GB | per language (`zh` → `ch`) |

Engine id: `tada`.

## Requirements

- **Model Catalogue → HumeAI TADA → Install** creates the engine's own venv
  (Python 3.11, `hume-tada==0.1.9`, `torch==2.7.0`; CUDA hosts get the
  `+cu128` build, other Windows/Linux hosts `+cpu`). Alternatively install
  `hume-tada` into the app environment yourself.
- **HuggingFace token (gated repository):** the bundled `hume-tada` library
  loads its tokenizer from `meta-llama/Llama-3.2-1B`, which requires
  accepting the Llama 3.2 licence on HuggingFace. Set `HF_TOKEN` (or the
  token in Settings → Models → LLM → HuggingFace) to a token of an account
  that has accepted it. Without it, synthesis fails while loading the
  tokenizer. The engine is marked `requires_hf_auth`.
- Weights download once from the pinned revisions on first synthesis:
  `HumeAI/tada-1b` (`39a987c813d70bc70587757c3ed82c6e9853077d`),
  `HumeAI/tada-3b-ml` (`713298b823669995b71fdd76ce7826eac90d81da`) and the
  shared `HumeAI/tada-codec` (`4413b57a1f223c6f1530a8579c24af4238718c83`:
  encoder, decoder and per-language aligners). The codec and the 3B-ml
  aligner add a few GB more.
- GPU (CUDA) uses bfloat16; CPU uses float32 and is slow.
- Headless/no-UI install: set `OMNIVOICE_TADA_DIR` to the installer folder.

## Use

1. **Settings → Models → TTS**, pick **HumeAI TADA** and install it from
   Model Catalogue. Make sure a HuggingFace token with Llama 3.2 licence
   acceptance is configured.
2. **English without a clip:** leave the voice empty — the bundled English
   sample (`tada/samples/ljspeech.wav`, from the package) is the prompt.
   Its transcript is obtained with the model's own speech transcriber.
3. **Cloning:** choose a saved voice profile or a reference clip (up to
   12 s; a longer clip is trimmed). **Enter the clip's transcript** in the
   reference-text field when one is offered. For non-English languages a
   reference clip **and** its transcript are mandatory (a clear error is
   raised without them).
4. **Language:** `en`, `ar`, `zh`, `de`, `es`, `fr`, `it`, `ja`, `pl`,
   `pt`. `Auto` uses English. The 1B and 3B-ml checkpoints replace each
   other in memory when you switch groups.
5. `sampling_rate` is 24 kHz. No speed control; `speed` is ignored.

## Limits

- No preset voices, no voice design, no text instructions, no seed, no
  step/guidance knobs.
- Gated Llama 3.2 tokenizer: see Requirements.
- The bundled English prompt's transcript needs the model's transcriber
  (Parakeet) on first use; if that download fails, give a reference clip
  with its transcript instead.
- Only the first ~12 s of a reference clip are used.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `OMNIVOICE_TADA_DIR` | unset | Engine venv folder (installer) |
| `OMNIVOICE_TADA_1B_DIR` | unset (HuggingFace snapshot) | Local `tada-1b` weights folder |
| `OMNIVOICE_TADA_3B_ML_DIR` | unset (HuggingFace snapshot) | Local `tada-3b-ml` weights folder |
| `OMNIVOICE_TADA_CODEC_DIR` | unset (HuggingFace snapshot) | Local `tada-codec` folder (encoder, decoder, aligners) |
| `OMNIVOICE_TADA_RECV_TIMEOUT_S` | `900` | How long the app waits on a quiet engine process |

## Licence

Code: MIT. Weights: Llama 3.2 Community Licence (attribution “Built with
Llama” required; tokenizer gated at `meta-llama/Llama-3.2-1B`). See
`docs/model-credits.md`.
