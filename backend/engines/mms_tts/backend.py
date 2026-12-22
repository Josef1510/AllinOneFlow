"""Meta MMS-TTS backend (Meta AI, CC-BY-NC-4.0 weights — non-commercial).

Unlike the other optional engines, MMS-TTS needs no extra pip package: the
app's own Python already ships ``transformers`` and ``torch``, so the sidecar
runs with the parent interpreter and only each language's VITS weights
(~150 MB, 16 kHz) download on first use from the pinned HuggingFace revision.

Capabilities:
  * 49 verified languages including Turkish (``facebook/mms-tts-tur``).
  * A fixed voice per language; no voice cloning, no presets, no instructions.
  * ``speed`` maps to VITS ``speaking_rate`` (0.5-2.0).
  * Weights are CC-BY-NC-4.0: non-commercial use only.
"""
from __future__ import annotations

import logging
import math
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from services.subprocess_backend import SubprocessBackend
from engines.mms_tts import constants as m

if TYPE_CHECKING:
    import torch  # noqa: F401

logger = logging.getLogger("omnivoice.mms_tts")

MMS_TTS_SIDECAR_SCRIPT: Path = Path(__file__).parent / "sidecar.py"


class MMSTTSBackend(SubprocessBackend):
    """Meta MMS-TTS — 49 languages (Turkish included), 16 kHz, CC-BY-NC-4.0."""

    id = "mms-tts"
    display_name = "Meta MMS-TTS (49 dil, Türkçe dahil, 16 kHz, CC-BY-NC-4.0 — ticari kullanım değil)"
    supports_cloning = False
    supports_voice_design = False
    supports_generation_seed = False
    supports_instruct = False
    supports_num_step = False
    supports_guidance_scale = False
    honours_speed = True
    PRESET_VOICES: list[str] = []
    DEFAULT_VOICE = None
    language_display_names = {
        "tr": "Turkish", "en": "English", "de": "German", "fr": "French",
        "es": "Spanish", "pt": "Portuguese", "ru": "Russian", "ar": "Arabic",
        "ko": "Korean", "hi": "Hindi", "bn": "Bengali", "nl": "Dutch",
        "pl": "Polish", "sv": "Swedish", "uk": "Ukrainian", "fi": "Finnish",
        "el": "Greek", "hu": "Hungarian", "ro": "Romanian", "bg": "Bulgarian",
        "he": "Hebrew", "vi": "Vietnamese", "id": "Indonesian", "th": "Thai",
        "tl": "Tagalog", "ta": "Tamil", "te": "Telugu", "mr": "Marathi",
        "gu": "Gujarati", "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi",
        "sw": "Swahili", "lv": "Latvian", "ca": "Catalan", "eu": "Basque",
        "is": "Icelandic", "sq": "Albanian", "my": "Burmese", "km": "Khmer",
        "lo": "Lao", "ne": "Nepali", "am": "Amharic", "yo": "Yoruba",
        "ha": "Hausa", "cy": "Welsh", "kk": "Kazakh", "ky": "Kyrgyz",
        "mn": "Mongolian",
    }
    catalogue_language_codes = m.CATALOGUE_LANGUAGE_CODES
    gpu_compat: tuple[str, ...] = ("cuda", "rocm", "cpu")
    min_vram_gb = 1.0
    _DEFAULT_SAMPLE_RATE = m.SAMPLE_RATE
    supports_float_transport = True
    #: No extra pip package: runs under the parent interpreter.
    shares_parent_torch = True

    @classmethod
    def venv_python(cls) -> Path:
        return Path(sys.executable)

    @classmethod
    def sidecar_script(cls) -> Path:
        return MMS_TTS_SIDECAR_SCRIPT

    @property
    def recv_timeout_s(self) -> float:
        """Each new language downloads ~150 MB before its first synthesis."""
        try:
            v = float(os.environ.get("OMNIVOICE_MMS_TTS_RECV_TIMEOUT_S", "300"))
        except (ValueError, TypeError):
            return 300.0
        if not math.isfinite(v):
            return 300.0
        return max(30.0, v)

    @classmethod
    def is_available(cls) -> tuple[bool, str]:
        try:
            from transformers import VitsModel  # type: ignore[import-not-found]  # noqa: F401
        except Exception:  # noqa: BLE001
            return False, (
                "MMS-TTS needs the transformers package (VitsModel), which is "
                "missing from the app environment."
            )
        return True, (
            "ready (in-app PyTorch; weights download per language on first use, "
            "~150 MB; CC-BY-NC-4.0 non-commercial)"
        )

    @property
    def sample_rate(self) -> int:
        return self._DEFAULT_SAMPLE_RATE

    @property
    def supported_languages(self) -> list[str]:
        return list(m.CATALOGUE_LANGUAGE_CODES)

    def _check_language(self, language: object):
        """Accept language names and 3-letter MMS codes too, so a request for
        a missing language fails with a clear 400 instead of a sidecar error."""
        if language is None:
            return None
        raw = str(language).strip().lower().replace("_", "-")
        if not raw or raw in ("auto", "multi"):
            return None
        base = raw.split("-", 1)[0]
        code = m.LANGUAGE_NAMES.get(base, base)
        if code in m.MMS_LANGUAGES:
            return code
        if code in m.MMS_TO_APP:
            return m.MMS_TO_APP[code]
        raise ValueError(
            f"MMS-TTS does not support language {language!r}; supported: "
            + ", ".join(sorted(m.MMS_LANGUAGES))
        )

    def generate(self, text: str, **kw) -> "torch.Tensor":
        try:
            speed = float(kw.get("speed", 1.0) or 1.0)
        except (TypeError, ValueError):
            speed = 1.0
        if not math.isfinite(speed) or speed <= 0:
            speed = 1.0
        speed = max(0.5, min(2.0, speed))
        forwarded: dict = {"speed": speed}
        language = kw.get("language")
        if language:
            forwarded["language"] = str(language)
        return super().generate(text, **forwarded)


__all__ = ["MMSTTSBackend", "MMS_TTS_SIDECAR_SCRIPT"]
