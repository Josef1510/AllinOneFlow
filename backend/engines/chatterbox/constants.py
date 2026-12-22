"""Chatterbox Multilingual / Turbo engine constants — pinned revisions, files,
languages and paralinguistic tags.

Chatterbox (Resemble AI, MIT code and weights) comes in two separate
checkpoints, each installed from Model Catalogue into its own venv:

* **Multilingual** — ``ResembleAI/chatterbox``: 23 languages including
  Turkish, zero-shot voice cloning from a reference clip, default built-in
  voice when no clip is given. 24 kHz.
* **Turbo** — ``ResembleAI/chatterbox-turbo``: English-only, faster,
  text tags such as ``[laugh]``, ``[chuckle]`` and ``[cough]``.

Both weight sets download once from their pinned HuggingFace revisions on
first synthesis. This module is stdlib-only.
"""
from __future__ import annotations

#: 40-char pinned HuggingFace revisions.
MULTILINGUAL_REVISION_SHA: str = "5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18"
TURBO_REVISION_SHA: str = "749d1c1a46eb10492095d68fbcf55691ccf137cd"

#: HuggingFace repo ids.
MULTILINGUAL_REPO_ID: str = "ResembleAI/chatterbox"
TURBO_REPO_ID: str = "ResembleAI/chatterbox-turbo"

#: Files fetched from each pinned snapshot.
MULTILINGUAL_FILES: tuple[str, ...] = (
    "ve.pt",
    "t3_mtl23ls_v2.safetensors",
    "s3gen.pt",
    "grapheme_mtl_merged_expanded_v1.json",
    "conds.pt",
    "Cangjie5_TC.json",
)
TURBO_FILES: tuple[str, ...] = (
    "conds.pt",
    "s3gen.safetensors",
    "s3gen_meanflow.safetensors",
    "t3_turbo_v1.safetensors",
    "ve.safetensors",
    "added_tokens.json",
    "merges.txt",
    "special_tokens_map.json",
    "tokenizer_config.json",
    "vocab.json",
    "t3_turbo_v1.yaml",
)

#: Native sample rate (24 kHz mono).
SAMPLE_RATE: int = 24000

#: Default built-in voice name (both checkpoints ship ``conds.pt``).
DEFAULT_VOICE: str = "default"

#: App language code -> Chatterbox Multilingual ``language_id``.
MULTILINGUAL_LANGUAGES: dict[str, str] = {
    "ar": "ar", "da": "da", "de": "de", "el": "el", "en": "en", "es": "es",
    "fi": "fi", "fr": "fr", "he": "he", "hi": "hi", "it": "it", "ja": "ja",
    "ko": "ko", "ms": "ms", "nl": "nl", "no": "no", "pl": "pl", "pt": "pt",
    "ru": "ru", "sv": "sv", "sw": "sw", "tr": "tr", "zh": "zh",
}

#: English language names (lower-case) -> app language code.
LANGUAGE_NAMES: dict[str, str] = {
    "arabic": "ar", "danish": "da", "german": "de", "greek": "el",
    "english": "en", "spanish": "es", "finnish": "fi", "french": "fr",
    "hebrew": "he", "hindi": "hi", "italian": "it", "japanese": "ja",
    "korean": "ko", "malay": "ms", "dutch": "nl", "norwegian": "no",
    "polish": "pl", "portuguese": "pt", "russian": "ru", "swedish": "sv",
    "swahili": "sw", "turkish": "tr", "chinese": "zh",
}

#: Languages exposed by Chatterbox Turbo (English only).
TURBO_LANGUAGE_CODES: tuple[str, ...] = ("en",)

#: Paralinguistic tags verified in the Chatterbox Turbo model card.
TURBO_TAGS: tuple[str, ...] = ("[laugh]", "[chuckle]", "[cough]")

__all__ = [
    "MULTILINGUAL_REVISION_SHA", "TURBO_REVISION_SHA", "MULTILINGUAL_REPO_ID",
    "TURBO_REPO_ID", "MULTILINGUAL_FILES", "TURBO_FILES", "SAMPLE_RATE",
    "DEFAULT_VOICE", "MULTILINGUAL_LANGUAGES", "LANGUAGE_NAMES",
    "TURBO_LANGUAGE_CODES", "TURBO_TAGS",
]
