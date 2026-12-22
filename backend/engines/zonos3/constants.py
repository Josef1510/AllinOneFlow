"""ZONOS3-Mini engine constants — pinned model revision, voices, languages.

ZONOS3-Mini (Zyphra, Apache-2.0 weights) is a compact 43-language TTS model
(about 100M active parameters per token, 44.1 kHz mono) with 27 release
voices and zero-shot cloning through a 192-d speaker embedding. The model
code is vendored under ``engines/zonos3/zonos3_mini`` (see its NOTICE) so
nothing downloaded at load time is executed.

This module is stdlib-only and the single place the revision SHA lives.
"""
from __future__ import annotations

#: 40-char HuggingFace commit SHA for ``Zyphra/ZONOS3-Mini-hf``. The vendored
#: model code under ``zonos3_mini/`` is synced to this revision.
PINNED_REVISION_SHA: str = "e39d30df560125d9c434acd5cb0e83e4c2d64e0d"

#: HuggingFace repo id for the model weights and tokenizer.
MODEL_REPO_ID: str = "Zyphra/ZONOS3-Mini-hf"

#: Files fetched from the pinned snapshot (weights + tokenizer + voices).
WEIGHT_FILES: tuple[str, ...] = (
    "config.json",
    "model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "voices.json",
    "voices.safetensors",
)

#: Native sample rate (44.1 kHz mono).
SAMPLE_RATE: int = 44100

#: The 27 release voices shipped in ``voices.json``.
VOICE_PRESETS: tuple[str, ...] = (
    # English
    "Cillian", "Imogen", "Jett", "Morgana", "Rupert", "Sakura",
    "Savannah", "Thaddeus", "Willow", "Wyatt",
    # French, German, Hindi, Italian, Korean, Mandarin, Portuguese, Spanish, Telugu
    "Gaspard", "Liesel", "Wolfgang", "Ananya", "Arjun", "Ginevra", "Lorenzo",
    "Minjun", "Seoyeon", "Haoran", "Meilin", "Leonor", "Thiago", "Rodrigo",
    "Ximena", "Chaitanya", "Sravya",
)

#: Default preset voice when the request names none.
DEFAULT_VOICE: str = "Savannah"

#: Languages the model accepts, as ISO 639-1 codes (43 languages; English has
#: two locales in the model, folded under "en" here).
LANGUAGE_CODES: tuple[str, ...] = (
    "en", "fr", "es", "de", "it", "pt", "nl", "pl", "ru", "sv", "tr", "uk",
    "cs", "da", "fi", "el", "hu", "no", "ro", "sk", "bg", "zh", "ja", "ko",
    "ar", "he", "vi", "id", "th", "tl", "ms", "ka", "hi", "bn", "ta", "te",
    "mr", "gu", "kn", "ml", "pa", "or", "ur",
)

#: English language names (lower-case) -> ISO code, for callers that send the
#: picker's display name instead of the code.
LANGUAGE_NAMES: dict[str, str] = {
    "english": "en", "french": "fr", "spanish": "es", "german": "de",
    "italian": "it", "portuguese": "pt", "dutch": "nl", "polish": "pl",
    "russian": "ru", "swedish": "sv", "turkish": "tr", "ukrainian": "uk",
    "czech": "cs", "danish": "da", "finnish": "fi", "greek": "el",
    "hungarian": "hu", "norwegian": "no", "romanian": "ro", "slovak": "sk",
    "bulgarian": "bg", "chinese": "zh", "mandarin": "zh", "japanese": "ja",
    "korean": "ko", "arabic": "ar", "hebrew": "he", "vietnamese": "vi",
    "indonesian": "id", "thai": "th", "tagalog": "tl", "malay": "ms",
    "georgian": "ka", "hindi": "hi", "bengali": "bn", "tamil": "ta",
    "telugu": "te", "marathi": "mr", "gujarati": "gu", "kannada": "kn",
    "malayalam": "ml", "punjabi": "pa", "odia": "or", "urdu": "ur",
}

#: Longest reference clip the speaker encoder is fed, in seconds.
MAX_REF_SECONDS: int = 30

__all__ = [
    "PINNED_REVISION_SHA", "MODEL_REPO_ID", "WEIGHT_FILES", "SAMPLE_RATE",
    "VOICE_PRESETS", "DEFAULT_VOICE", "LANGUAGE_CODES", "LANGUAGE_NAMES",
    "MAX_REF_SECONDS",
]
