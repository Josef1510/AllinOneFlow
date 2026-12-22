"""HumeAI TADA engine constants — pinned revisions, languages, defaults.

TADA (Hume AI, MIT code; TADA weights under the Llama 3.2 Community License)
is a text-to-acoustic diffusion/autoregressive TTS built on Llama 3.2:

* ``HumeAI/tada-1b``    — English (1B parameters, ~4 GB download).
* ``HumeAI/tada-3b-ml`` — 8 more languages (Arabic, Chinese, German, Spanish,
  French, Italian, Japanese, Polish, Portuguese; 3B parameters, ~8 GB).
* ``HumeAI/tada-codec`` — shared encoder, decoder and per-language aligners.

The model's ``from_pretrained`` loads the Llama 3.2 tokenizer from the gated
repository ``meta-llama/Llama-3.2-1B`` — a HuggingFace token with Llama 3.2
licence acceptance is required (``requires_hf_auth=True``). Voice cloning
uses a reference clip + transcript (a bundled English sample is used when no
clip is given). 24 kHz output. This module is stdlib-only.
"""
from __future__ import annotations

#: 40-char pinned HuggingFace revisions.
PINNED_1B_SHA: str = "39a987c813d70bc70587757c3ed82c6e9853077d"
PINNED_3B_ML_SHA: str = "713298b823669995b71fdd76ce7826eac90d81da"
PINNED_CODEC_SHA: str = "4413b57a1f223c6f1530a8579c24af4238718c83"

#: HuggingFace repo ids.
MODEL_1B_REPO_ID: str = "HumeAI/tada-1b"
MODEL_3B_ML_REPO_ID: str = "HumeAI/tada-3b-ml"
CODEC_REPO_ID: str = "HumeAI/tada-codec"

#: Gated tokenizer repo loaded inside ``TadaForCausalLM.from_pretrained``.
TOKENIZER_REPO_ID: str = "meta-llama/Llama-3.2-1B"

#: Native sample rate (24 kHz mono).
SAMPLE_RATE: int = 24000

#: Default voice name (the bundled English prompt sample).
DEFAULT_VOICE: str = "default"

#: App language code -> codec aligner language (``None`` = English aligner).
ML_LANGUAGE_TO_ALIGNER: dict[str, str] = {
    "ar": "ar", "zh": "ch", "de": "de", "es": "es", "fr": "fr", "it": "it",
    "ja": "ja", "pl": "pl", "pt": "pt",
}

#: Language names (lower-case) -> app language code.
LANGUAGE_NAMES: dict[str, str] = {
    "english": "en", "arabic": "ar", "chinese": "zh", "mandarin": "zh",
    "german": "de", "spanish": "es", "french": "fr", "italian": "it",
    "japanese": "ja", "polish": "pl", "portuguese": "pt",
}

#: All exposed language codes (English uses the 1B checkpoint, the rest 3B-ml).
SUPPORTED_LANGUAGE_CODES: tuple[str, ...] = ("en", *ML_LANGUAGE_TO_ALIGNER.keys())

#: Maximum reference clip seconds kept for the prompt.
MAX_REF_SECONDS: int = 12

__all__ = [
    "PINNED_1B_SHA", "PINNED_3B_ML_SHA", "PINNED_CODEC_SHA", "MODEL_1B_REPO_ID",
    "MODEL_3B_ML_REPO_ID", "CODEC_REPO_ID", "TOKENIZER_REPO_ID", "SAMPLE_RATE",
    "DEFAULT_VOICE", "ML_LANGUAGE_TO_ALIGNER", "LANGUAGE_NAMES",
    "SUPPORTED_LANGUAGE_CODES", "MAX_REF_SECONDS",
]
