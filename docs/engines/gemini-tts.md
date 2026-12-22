# Gemini TTS (cloud, optional Google AI API key)

Gemini TTS is Google's cloud text-to-speech service (Gemini 3.8 Flash TTS).
Its 30 core voices are not downloadable model files, so this engine needs
internet and a Google AI Studio API key. It is optional: AllinOneFlow stays
fully usable without a key through local engines (Piper, OmniVoice, Ses
Tasarla / Voice Design).

## API key

The engine resolves a key in this order:

1. `GEMINI_API_KEY` or `GOOGLE_AI_API_KEY` environment variable.
2. The encrypted Google AI (Gemini) key saved from Settings → Models → LLM
   (provider `google-ai`).

Without a key the engine stays listed as unavailable with a reason; it never
blocks the local engines.

## Voices

Select a voice with the normal preset-voice picker (`voice`). The 30 core
voices: Zephyr, Puck, Charon, Kore (default), Fenrir, Leda, Orus, Aoede,
Callirrhoe, Autonoe, Enceladus, Iapetus, Umbriel, Algieba, Despina, Erinome,
Algenib, Rasalgethi, Laomedeia, Achernar, Alnilam, Schedar, Gacrux,
Pulcherrima, Achird, Zubenelgenubi, Vindemiatrix, Sadachbia, Sadaltager,
Sulafat.

## Emotion / style

The written delivery direction (`instruct`, for example
`cheerful and friendly` or `whispered urgently`) is sent as the Gemini
`speech_metadata.style` field. The quick style buttons in the Emotion panel
fill this field. Language is detected automatically from the text.

## Limits

- Needs internet, a Google API key and Google's quota/terms. Free tier quota
  is limited; this is not an offline or unlimited engine.
- No voice cloning or voice design (use Piper or local Voice Design instead).
- Speed is ignored.
- Text longer than ~1200 characters is split at sentence boundaries and
  joined with a 150 ms pause.
- Environment overrides: `OMNIVOICE_GEMINI_TTS_MODEL` (default
  `gemini-3.8-flash-tts`) and `OMNIVOICE_GEMINI_TTS_URL` (default
  `https://generativelanguage.googleapis.com/v1beta/interactions`).
