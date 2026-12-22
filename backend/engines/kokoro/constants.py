"""Kokoro-82M engine constants — pinned model revision, voices, languages.

Kokoro-82M (hexgrad, Apache-2.0 code and weights) is an 82M-parameter
StyleTTS2/ISTFTNet model. 54 release voices across 8 languages (American and
British English, Spanish, French, Hindi, Italian, Brazilian Portuguese and
Mandarin Chinese; Japanese additionally needs ``misaki[ja]``/pyopenjtalk and
is not exposed here). 24 kHz mono output, no voice cloning, very fast on CPU.

The model weights (~330 MB) and the voice packs download once from the pinned
HuggingFace revision on first synthesis. This module is stdlib-only.
"""
from __future__ import annotations

#: 40-char HuggingFace commit SHA for ``hexgrad/Kokoro-82M`` (v1.0).
PINNED_REVISION_SHA: str = "f3ff3571791e39611d31c381e3a41a3af07b4987"

#: HuggingFace repo id for the weights, config and voice packs.
MODEL_REPO_ID: str = "hexgrad/Kokoro-82M"

#: Files fetched from the pinned snapshot (weights + config + all voices).
WEIGHT_FILES: tuple[str, ...] = (
    "config.json",
    "kokoro-v1_0.pth",
    "voices/*.pt",
)

#: Native sample rate (24 kHz mono).
SAMPLE_RATE: int = 24000

#: Default voice when the request names none.
DEFAULT_VOICE: str = "af_heart"

#: Voices per Kokoro pipeline language letter (the first letter is the language).
VOICES_BY_LANG: dict[str, tuple[str, ...]] = {
    "a": (
        "af_alloy", "af_aoede", "af_bella", "af_heart", "af_jessica", "af_kore",
        "af_nicole", "af_nova", "af_river", "af_sarah", "af_sky",
        "am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", "am_michael",
        "am_onyx", "am_puck", "am_santa",
    ),
    "b": (
        "bf_alice", "bf_emma", "bf_isabella", "bf_lily",
        "bm_daniel", "bm_fable", "bm_george", "bm_lewis",
    ),
    "e": ("ef_dora", "em_alex", "em_santa"),
    "f": ("ff_siwis",),
    "h": ("hf_alpha", "hf_beta", "hm_omega", "hm_psi"),
    "i": ("if_sara", "im_nicola"),
    "j": ("jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo"),
    "p": ("pf_dora", "pm_alex", "pm_santa"),
    "z": (
        "zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi",
        "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang",
    ),
}

#: Every selectable voice (54 total).
PRESET_VOICES: tuple[str, ...] = tuple(
    voice for voices in VOICES_BY_LANG.values() for voice in voices
)

#: Default voice per pipeline language letter.
DEFAULT_VOICE_BY_LANG: dict[str, str] = {
    "a": "af_heart", "b": "bf_emma", "e": "ef_dora", "f": "ff_siwis",
    "h": "hf_alpha", "i": "if_sara", "j": "jf_alpha", "p": "pf_dora",
    "z": "zf_xiaobei",
}

#: App language code -> Kokoro pipeline language letter.
LANGUAGE_TO_PIPELINE: dict[str, str] = {
    "en": "a", "es": "e", "fr": "f", "hi": "h", "it": "i", "pt": "p",
    "ja": "j", "zh": "z",
}

#: Kokoro pipeline letter -> app language code.
PIPELINE_TO_LANGUAGE: dict[str, str] = {
    letter: code for code, letter in LANGUAGE_TO_PIPELINE.items()
}

#: Languages exposed in the app (Japanese is omitted: its G2P needs
#: ``misaki[ja]`` -> pyopenjtalk, which has no Windows wheel).
SUPPORTED_LANGUAGE_CODES: tuple[str, ...] = ("en", "es", "fr", "hi", "it", "pt", "zh")

#: English language names (lower-case) -> app language code.
LANGUAGE_NAMES: dict[str, str] = {
    "english": "en", "american english": "en", "british english": "en",
    "spanish": "es", "french": "fr", "hindi": "hi", "italian": "it",
    "portuguese": "pt", "brazilian portuguese": "pt", "chinese": "zh",
    "mandarin": "zh", "mandarin chinese": "zh", "japanese": "ja",
}

__all__ = [
    "PINNED_REVISION_SHA", "MODEL_REPO_ID", "WEIGHT_FILES", "SAMPLE_RATE",
    "DEFAULT_VOICE", "VOICES_BY_LANG", "PRESET_VOICES", "DEFAULT_VOICE_BY_LANG",
    "LANGUAGE_TO_PIPELINE", "PIPELINE_TO_LANGUAGE", "SUPPORTED_LANGUAGE_CODES",
    "LANGUAGE_NAMES",
]
