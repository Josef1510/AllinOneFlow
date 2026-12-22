# Piper (fast CPU voices from Hugging Face)

Piper is a tiny and very fast VITS text-to-speech family. AllinOneFlow runs it
through the bundled `sherpa-onnx` runtime, so no extra package is needed.

## Voices

Select a voice with the normal preset-voice picker (`voice`):

| Voice id | Language | Source on Hugging Face |
| --- | --- | --- |
| `tr_TR-dfki-medium` (default) | Turkish | `csukuangfj/vits-piper-tr_TR-dfki-medium` |
| `tr_TR-fahrettin-medium` | Turkish | `csukuangfj/vits-piper-tr_TR-fahrettin-medium` |
| `tr_TR-fettah-medium` | Turkish | `csukuangfj/vits-piper-tr_TR-fettah-medium` |
| `en_US-lessac-medium` | English | `csukuangfj/vits-piper-en_US-lessac-medium` |

## Model download

The first synthesis with a voice downloads that voice from Hugging Face
(pinned revision: ONNX model, `tokens.txt` and `espeak-ng-data`). The files
are cached by `huggingface_hub` (respects `HF_HOME`) and reused afterwards.
Each voice is roughly 20-60 MB.

## Limits

- CPU only (`provider="cpu"`, 1-4 threads). It is fast on every computer.
- No voice cloning and no voice design; pick one of the preset voices.
- `num_step`, guidance scale, `ref_audio` and `instruct` are ignored.
- Language is set by the chosen voice.
