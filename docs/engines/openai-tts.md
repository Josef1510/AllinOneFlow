# AllinOneFlow — OpenAI TTS Engine

OpenAI TTS is a cloud engine (`gpt-4o-mini-tts`) with 11 voices and a free-text
delivery style. It needs internet and an OpenAI API key. No model files are
downloaded; the key is billed by OpenAI.

## Setup

1. Get an API key at <https://platform.openai.com/api-keys>.
2. Enter it in **Settings → Models → LLM → OpenAI**, or set `OPENAI_API_KEY`.
3. Pick **OpenAI TTS** in **Settings → Models → TTS**.

The key is shared with the OpenAI LLM provider — one key is enough.

## Voices

`alloy` (default), `ash`, `ballad`, `coral`, `echo`, `fable`, `onyx`, `nova`,
`sage`, `shimmer`, `verse`.

## Behaviour notes

- Output is 24 kHz mono PCM.
- The style field is sent as the `instructions` parameter of `gpt-4o-mini-tts`;
  the speed field is sent as `speed` (0.25–4.0).
- Long text is split into sentence-sized requests and joined with a short pause.
- `OMNIVOICE_OPENAI_TTS_MODEL` overrides the model name.
- `OMNIVOICE_OPENAI_TTS_URL` overrides the endpoint (for OpenAI-compatible
  servers that implement `/audio/speech`).

## Known limits

- Paid; needs internet.
- No voice cloning and no local model files.

## Troubleshooting

- "API key is missing": enter the key in Settings → Models → LLM → OpenAI.
- "OpenAI TTS HTTP 401": the key is wrong or revoked.
- "OpenAI TTS HTTP 429": quota or rate limit reached on the OpenAI account.

See also: [gemini-tts.md](gemini-tts.md), [piper.md](piper.md).
