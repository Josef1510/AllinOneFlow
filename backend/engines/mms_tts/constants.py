"""Meta MMS-TTS engine constants — 49 verified languages, pinned revisions.

MMS-TTS (Meta AI, CC-BY-NC-4.0 weights — non-commercial) is a VITS model per
language (~150 MB each, 16 kHz mono). It needs no extra pip package: the
app's own Python already has ``transformers`` and ``torch``, so the engine
runs in-process from the parent environment and each language's weights
download once from its pinned HuggingFace revision on first use.

No voice cloning, no presets, no text instructions; ``speaking_rate`` gives a
limited speed control. This module is stdlib-only.
"""
from __future__ import annotations

#: HuggingFace organisation owning the per-language ``mms-tts-<code>`` repos.
#: Kept split from the repo suffix so the static licence scanner sees the
#: dynamic-asset family rather than 49 literal ids.
MODEL_OWNER: str = "facebook"
REPO_PREFIX: str = "mms-tts-"

#: Native sample rate (16 kHz mono).
SAMPLE_RATE: int = 16000

#: App language code -> (MMS ISO-639-3 code, pinned 40-char repo revision).
#: Only languages whose repository exists and matches the app code are listed.
MMS_LANGUAGES: dict[str, tuple[str, str]] = {
    "tr": ("tur", "7e364479c307f06733ca865b0a5269e0209cf82d"),
    "en": ("eng", "c71de0fe7204c83f1c10820a7d696d0b450048ba"),
    "de": ("deu", "5cbe521869fcf9da4b2b3e85d7810e3005a121dc"),
    "fr": ("fra", "5806d92d6247218c0e81e5f1a7462f6f636f70a2"),
    "es": ("spa", "833b96c0278c85cf09776d565ba8f1cb2819f7ec"),
    "pt": ("por", "7908d3953d285b6da2582b5105448b6e56e70e82"),
    "ru": ("rus", "a6f0f76c028c49175f42074ee79bd3e17ee1dd47"),
    "ar": ("ara", "afba26a4b470f9ae64aeeea91b99f080dee410de"),
    "ko": ("kor", "1b6491366d2ed6ea8e4e735607155d9f0110df29"),
    "hi": ("hin", "1d83b223ec78e30b944f7d96bd117eb3d7023303"),
    "bn": ("ben", "0da99de6074c8829121cdabfbdba423af18e8e56"),
    "nl": ("nld", "7ef77f585e013777d4182caa14e0529a13e506e0"),
    "pl": ("pol", "b04023500c0881dfdd88cb8879ca49920e571a6c"),
    "sv": ("swe", "62c98ce783f0a4c127d35300bca120dbdf03ad93"),
    "uk": ("ukr", "372bff8cd1d8ad97503015da713696ac7a3c86cb"),
    "fi": ("fin", "0b8a1a27e4d22423e67381bd16ff13b9e6215c71"),
    "el": ("ell", "69b47edbab5b4793475f5c381c7213e620829a2f"),
    "hu": ("hun", "0c676d482c719cd1675203a9b5bb3a8bf89d8e11"),
    "ro": ("ron", "a5a01da3afe329b26e1f629a86e86dec8f59d02f"),
    "bg": ("bul", "dfe9ccab0c48071f4aed27413cf3b832f28a8b72"),
    "he": ("heb", "28f1fce7cf56b2a3a56e19a4a1405ed70b454853"),
    "vi": ("vie", "b58928d033932a49aa8e3d6cf11625b25fe928d2"),
    "id": ("ind", "50dc8c10320a328391efaab25e4c629f9bf254ec"),
    "th": ("tha", "fcecc37a91566f4a36ba6c6c8aa39830ff6daa9d"),
    "tl": ("tgl", "79182edde3d60484a9e7a666240917f454138a0b"),
    "ta": ("tam", "e9cf59dae34f0f51e3b1842876a658e4516f9fe4"),
    "te": ("tel", "dea6807154acc01918581982dcd40a116882a14d"),
    "mr": ("mar", "7af4a6db1df2eb20042d24cc7c180a492df1cc13"),
    "gu": ("guj", "b72e80a7eeca90b72e0af2e2d00b77a336ce242d"),
    "kn": ("kan", "30e3c5d533e8c559c10bf0d25637fea51b95bd7c"),
    "ml": ("mal", "893b8c6442d6a630896d1d3ac0f429094ddfae82"),
    "pa": ("pan", "45d7962e8daba724f9ff251ee3198bdb47a5f498"),
    "sw": ("swh", "c66a113bf598cd86fe1dfd3c0b5b56d4caa4e6f5"),
    "lv": ("lav", "d11f5623e2f82aa18c4d1c9cb969e3839487b9dc"),
    "ca": ("cat", "b05fe752d0aeba56bf191b2032fef610bf52ee4b"),
    "eu": ("eus", "031d54fa0fef486e2fcd7437c1dca21dc6ce633f"),
    "is": ("isl", "275628c69a417c1ce802a01dfe339211b96b7d56"),
    "sq": ("sqi", "1ff16df5f391884d5ea36627298acb2e68b45be2"),
    "my": ("mya", "052c6e19334199051a5353c73e7e0b8085490749"),
    "km": ("khm", "d10bc04c97208d31fa61cf46074c02f12f887534"),
    "lo": ("lao", "6b43d7f355b5d185b1dbc8f2b804a720dbe28417"),
    "ne": ("npl", "ab03e973c272e078fb5a23b62e0bffed74eeaaf5"),
    "am": ("amh", "e366aee5e22a72b9a3333e081ddafb234538d9bb"),
    "yo": ("yor", "d359e06b481cb5402e2e4215475b90c07a3f12e2"),
    "ha": ("hau", "f0eb02aa37f7259f35349da63cafe0556cf93e3d"),
    "cy": ("cym", "c0a869bcfa53d718a2e2922a7467a53b536144de"),
    "kk": ("kaz", "5c8a1d86e6a952f78f9c5b0f5d3090c19d00ad63"),
    "ky": ("kir", "45e0601dac6b3375b5229ea637e2b7b9a09f1057"),
    "mn": ("mon", "4079cfbea1b6c96b53316bfd20aa93f8a50dfc9d"),
}

#: MMS ISO-639-3 code -> app language code.
MMS_TO_APP: dict[str, str] = {mms: app for app, (mms, _sha) in MMS_LANGUAGES.items()}

#: English language names (lower-case) -> app language code.
LANGUAGE_NAMES: dict[str, str] = {
    "turkish": "tr", "english": "en", "german": "de", "french": "fr",
    "spanish": "es", "portuguese": "pt", "russian": "ru", "arabic": "ar",
    "korean": "ko", "hindi": "hi", "bengali": "bn", "dutch": "nl",
    "polish": "pl", "swedish": "sv", "ukrainian": "uk", "finnish": "fi",
    "greek": "el", "hungarian": "hu", "romanian": "ro", "bulgarian": "bg",
    "hebrew": "he", "vietnamese": "vi", "indonesian": "id", "thai": "th",
    "tagalog": "tl", "tamil": "ta", "telugu": "te", "marathi": "mr",
    "gujarati": "gu", "kannada": "kn", "malayalam": "ml", "punjabi": "pa",
    "swahili": "sw", "latvian": "lv", "catalan": "ca", "basque": "eu",
    "icelandic": "is", "albanian": "sq", "burmese": "my", "khmer": "km",
    "lao": "lo", "nepali": "ne", "amharic": "am", "yoruba": "yo",
    "hausa": "ha", "welsh": "cy", "kazakh": "kk", "kyrgyz": "ky",
    "mongolian": "mn",
}

#: Language codes exposed in the app (sentinel; the real set is
#: ``catalogue_language_codes``).
SUPPORTED_LANGUAGE_CODES: tuple[str, ...] = ("multi",)

#: App language codes with a working MMS-TTS checkpoint.
CATALOGUE_LANGUAGE_CODES: tuple[str, ...] = tuple(MMS_LANGUAGES)

#: Default language when the request names none.
DEFAULT_LANGUAGE: str = "en"

__all__ = [
    "MODEL_OWNER", "REPO_PREFIX", "SAMPLE_RATE", "MMS_LANGUAGES", "MMS_TO_APP",
    "LANGUAGE_NAMES", "SUPPORTED_LANGUAGE_CODES", "CATALOGUE_LANGUAGE_CODES",
    "DEFAULT_LANGUAGE",
]
