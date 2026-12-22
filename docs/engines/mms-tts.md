# AllinOneFlow — Meta MMS-TTS (49 languages incl. Turkish, 16 kHz)

MMS-TTS (Meta AI, [model family](https://huggingface.co/models?search=facebook/mms-tts))
is a VITS model per language: about 150 MB each, **16 kHz** mono output, one
fixed voice per language. Weights are **CC-BY-NC-4.0 — non-commercial use
only**. No voice cloning, no presets, no text instructions.

Engine id: `mms-tts`.

## Requirements

- **No extra install.** The app's own Python already has `transformers`
  (VitsModel) and `torch`; the engine runs in a sidecar under the app
  interpreter. There is no Install button for it.
- Each language downloads its own checkpoint once from its pinned
  HuggingFace revision on first use (e.g. Turkish
  `facebook/mms-tts-tur` at `7e364479c307f06733ca865b0a5269e0209cf82d`).
  The two most recent languages stay loaded.
- GPU is used automatically when PyTorch sees CUDA or ROCm; otherwise CPU.
- `OMNIVOICE_MMS_TTS_DIR` may point at a folder of pre-downloaded snapshots
  named by the 3-letter MMS code (`tur`, `eng`, …) to skip downloads.

## Use

1. **Settings → Models → TTS**, pick **Meta MMS-TTS** (ready without
   install). The first synthesis in a language downloads its ~150 MB
   checkpoint.
2. Pick a **language** — see the list below. `Auto` uses English.
3. **Speed** (0.5–2.0) maps to the VITS `speaking_rate`.
4. There is no voice picker; each checkpoint has its own single voice.

### Languages (49 verified)

`tr` Turkish · `en` English · `de` German · `fr` French · `es` Spanish ·
`pt` Portuguese · `ru` Russian · `ar` Arabic · `ko` Korean · `hi` Hindi ·
`bn` Bengali · `nl` Dutch · `pl` Polish · `sv` Swedish · `uk` Ukrainian ·
`fi` Finnish · `el` Greek · `hu` Hungarian · `ro` Romanian · `bg` Bulgarian ·
`he` Hebrew · `vi` Vietnamese · `id` Indonesian · `th` Thai · `tl` Tagalog ·
`ta` Tamil · `te` Telugu · `mr` Marathi · `gu` Gujarati · `kn` Kannada ·
`ml` Malayalam · `pa` Punjabi · `sw` Swahili · `lv` Latvian · `ca` Catalan ·
`eu` Basque · `is` Icelandic · `sq` Albanian · `my` Burmese · `km` Khmer ·
`lo` Lao · `ne` Nepali · `am` Amharic · `yo` Yoruba · `ha` Hausa ·
`cy` Welsh · `kk` Kazakh · `ky` Kyrgyz · `mn` Mongolian.

Languages without a published `facebook/mms-tts-<code>` checkpoint (for
example Italian, Japanese, Chinese, Czech, Danish, Norwegian, Slovak, Malay
and Urdu) are refused with the supported list.

## Limits

- CC-BY-NC-4.0: **not for commercial use**.
- One fixed voice per language; no cloning, no voice design, no text
  instructions, no seed, no step/guidance knobs.
- 16 kHz output is upsampled by the app's normal audio path.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `OMNIVOICE_MMS_TTS_DIR` | unset (HuggingFace cache) | Folder of pre-downloaded per-language snapshots |
| `OMNIVOICE_MMS_TTS_RECV_TIMEOUT_S` | `300` | How long the app waits on a quiet engine process |

## Licence

Weights: CC-BY-NC-4.0 (Meta AI). Non-commercial only; see
`docs/model-credits.md`.
