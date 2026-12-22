# AllinOneFlow — ZONOS3-Mini (43 languages, preset voices + cloning)

ZONOS3-Mini (Zyphra, [model card](https://huggingface.co/Zyphra/ZONOS3-Mini-hf))
is a compact text-to-speech model: about 100M active parameters per token
(800M in the backbone), 44.1 kHz mono output, **43 languages** — including
Turkish — with **27 release voices** and zero-shot voice cloning from a
short clip. Weights are Apache-2.0; the model code is MIT with Apache-2.0
and BSD-2-Clause parts (vendored under `backend/engines/zonos3/zonos3_mini/`).

Engine id: `zonos3`.

## Requirements

- No extra install. The app's own Python already has `torch`,
  `transformers`, `soundfile` and `huggingface_hub`.
- About 2.4 GB of disk for the weights (downloaded once from the pinned
  HuggingFace revision, `e39d30df560125d9c434acd5cb0e83e4c2d64e0d`, on first
  synthesis) and about 3 GB of RAM in bfloat16.
- GPU: used automatically when PyTorch sees CUDA or ROCm; otherwise CPU.
  Apple MPS and DirectML are not used by this engine.

## Use

1. **Settings → Models → TTS**, pick **ZONOS3-Mini**. It is listed as ready;
   the first synthesis downloads the weights.
2. **Preset voices (no reference clip):** choose ZONOS3-Mini and one of the
   27 voices (Savannah, Thaddeus, Cillian, Imogen, Jett, Morgana, Rupert,
   Sakura, Willow, Wyatt, Gaspard, Liesel, Wolfgang, Ananya, Arjun, Ginevra,
   Lorenzo, Minjun, Seoyeon, Haoran, Meilin, Leonor, Thiago, Rodrigo, Ximena,
   Chaitanya, Sravya). Default: **Savannah**.
3. **Voice cloning:** pick any saved voice (5–30 s clean reference clip).
   The transcript is not needed: cloning goes through the model's 192-d
   speaker encoder. Only the first 30 s of a longer clip are used.
4. Language: pick any of the 43 languages (Turkish, English, German, French,
   Spanish, Italian, Portuguese, Russian, Arabic, Chinese, Japanese, Korean,
   Hindi, …). `Auto` uses `en_us`.
5. A per-take **seed** is supported and repeats the same take.

## Languages

`en` (en_us / en_gb), `tr`, `fr`, `de`, `es`, `it`, `pt`, `nl`, `pl`, `ru`,
`sv`, `uk`, `cs`, `da`, `fi`, `el`, `hu`, `no`, `ro`, `sk`, `bg`, `zh`, `ja`,
`ko`, `ar`, `he`, `vi`, `id`, `th`, `tl`, `ms`, `ka`, `hi`, `bn`, `ta`, `te`,
`mr`, `gu`, `kn`, `ml`, `pa`, `or`, `ur`.

## Limits

- No text instructions and no voice design: pick a reference clip or a
  preset voice. `instruct` is ignored.
- No speed control, no diffusion step / guidance knobs; explicit values are
  refused by the shared routes.
- Inline reaction tags (`[laugh]` etc.) are not declared for this engine.
- Numbers, dates and units are read as written unless the optional
  `zyphra-textnorm` package is installed in the engine environment.

## Speed (measured on this PC, AMD Ryzen CPU, no CUDA in the app Python)

| Case | Audio | Wall time | Real-time factor |
| --- | --- | --- | --- |
| Turkish, preset voice Savannah, 8.3 s | 8.27 s | 9.19 s (cold, first take) | 1.11× |
| Turkish, preset voice Thaddeus, 5.5 s | 5.53 s | 2.89 s | 0.52× |
| English, preset voice Savannah, 5.7 s | 5.67 s | 2.84 s | 0.50× |
| Turkish clone from a clip, 5.7 s | 5.67 s | 8.52 s (first clone) | 1.50× |

Warm takes run about twice as fast as real time on CPU. An NVIDIA GPU with
CUDA is much faster.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `OMNIVOICE_ZONOS3_MODEL_DIR` | unset (HuggingFace snapshot) | Load a local model folder instead of downloading |
| `OMNIVOICE_ZONOS3_RECV_TIMEOUT_S` | `600` | How long the app waits on a quiet engine process |

## Licence

Weights: Apache-2.0. Model code: MIT (Zyphra) with AntSpeaker (Apache-2.0),
Transformers (Apache-2.0) and torchaudio (BSD-2-Clause) parts — see
`backend/engines/zonos3/zonos3_mini/NOTICE` and its `licenses/` folder.
