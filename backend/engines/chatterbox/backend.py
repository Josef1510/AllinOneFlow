"""Chatterbox Multilingual / Turbo TTS backends (Resemble AI, MIT).

Both checkpoints share one sidecar script (``engines/chatterbox/sidecar.py``)
and one installer package (``chatterbox-tts==0.1.7`` from PyPI), but each has
its own Model Catalogue install button, venv and weight snapshot:

  * ``ChatterboxBackend``      -> id ``chatterbox``,       env ``OMNIVOICE_CHATTERBOX_DIR``
  * ``ChatterboxTurboBackend`` -> id ``chatterbox-turbo``, env ``OMNIVOICE_CHATTERBOX_TURBO_DIR``

Capabilities (both):
  * Zero-shot voice cloning from a short reference clip (no transcript
    needed); without a clip the model's shipped default voice (``conds.pt``)
    is used.
  * 24 kHz mono output.

Multilingual adds 23 languages (Turkish included), Turbo adds English-only
speed and paralinguistic tags such as ``[laugh]``, ``[chuckle]``, ``[cough]``.
"""
from __future__ import annotations

import logging
import math
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from services.subprocess_backend import SubprocessBackend
from engines.chatterbox import constants as c

if TYPE_CHECKING:
    import torch  # noqa: F401

logger = logging.getLogger("omnivoice.chatterbox")

CHATTERBOX_SIDECAR_SCRIPT: Path = Path(__file__).parent / "sidecar.py"


def _own_venv_python(env_var: str) -> "Path | None":
    try:
        from services.sidecar_install import engine_venv_python

        return engine_venv_python(env_var)
    except Exception:  # noqa: BLE001 - installer module is optional metadata
        return None


class _ChatterboxBase(SubprocessBackend):
    """Shared plumbing for the two Chatterbox checkpoints."""

    supports_cloning = True
    supports_voice_design = False
    supports_generation_seed = False
    supports_instruct = False
    supports_num_step = False
    supports_guidance_scale = False
    honours_speed = False
    PRESET_VOICES = [c.DEFAULT_VOICE]
    DEFAULT_VOICE = c.DEFAULT_VOICE
    max_ref_seconds = 15
    ref_strategy = "head"
    gpu_compat: tuple[str, ...] = ("cuda", "rocm", "cpu")
    min_vram_gb = 4.0
    _DEFAULT_SAMPLE_RATE = c.SAMPLE_RATE
    supports_float_transport = True

    #: Overridden by subclasses.
    _MODEL_KIND: str = "multilingual"
    _VENV_ENV_VAR: str = "OMNIVOICE_CHATTERBOX_DIR"
    _WEIGHT_SIZE_HINT: str = "~2 GB"

    @classmethod
    def shares_parent_torch(cls) -> bool:
        return _own_venv_python(cls._VENV_ENV_VAR) is None

    @classmethod
    def venv_python(cls) -> Path:
        return _own_venv_python(cls._VENV_ENV_VAR) or Path(sys.executable)

    @classmethod
    def sidecar_script(cls) -> Path:
        return CHATTERBOX_SIDECAR_SCRIPT

    @property
    def recv_timeout_s(self) -> float:
        """Cold load downloads weights; CPU synthesis of long text is slow."""
        env_var = (
            "OMNIVOICE_CHATTERBOX_TURBO_RECV_TIMEOUT_S"
            if self._MODEL_KIND == "turbo"
            else "OMNIVOICE_CHATTERBOX_RECV_TIMEOUT_S"
        )
        try:
            v = float(os.environ.get(env_var, "900"))
        except (ValueError, TypeError):
            return 900.0
        if not math.isfinite(v):
            return 900.0
        return max(30.0, v)

    @classmethod
    def is_available(cls) -> tuple[bool, str]:
        if _own_venv_python(cls._VENV_ENV_VAR) is None:
            module = "chatterbox.tts_turbo" if cls._MODEL_KIND == "turbo" else "chatterbox.mtl_tts"
            try:
                __import__(module)
            except Exception:  # noqa: BLE001
                label = "Chatterbox Turbo" if cls._MODEL_KIND == "turbo" else "Chatterbox Multilingual"
                return False, (
                    f"{label} is not installed yet. Open Model Catalogue → {label} "
                    "and click Install: it creates the engine's own environment "
                    f"and the weights ({cls._WEIGHT_SIZE_HINT}) download on first use."
                )
        return True, f"ready (PyTorch; cloning; weights download on first use, {cls._WEIGHT_SIZE_HINT})"

    @property
    def sample_rate(self) -> int:
        return self._DEFAULT_SAMPLE_RATE

    def generate(self, text: str, **kw) -> "torch.Tensor":
        forwarded: dict = {"model": self._MODEL_KIND}
        language = kw.get("language")
        if language:
            forwarded["language"] = str(language)
        voice = kw.get("voice") or kw.get("preset_voice")
        if isinstance(voice, str) and voice.strip():
            forwarded["voice"] = voice.strip()
        # Voice cloning: the reference clip and its optional transcript must
        # reach the sidecar (dubbing and saved voice profiles pass them here).
        for key in ("ref_audio", "ref_text"):
            value = kw.get(key)
            if value:
                forwarded[key] = value
        return super().generate(text, **forwarded)


class ChatterboxBackend(_ChatterboxBase):
    """Chatterbox Multilingual — 23 languages (Turkish included), cloning."""

    id = "chatterbox"
    display_name = "Chatterbox Multilingual (23 dil, Türkçe dahil, klonlama, MIT)"
    language_display_names = {
        "ar": "Arabic", "da": "Danish", "de": "German", "el": "Greek",
        "en": "English", "es": "Spanish", "fi": "Finnish", "fr": "French",
        "he": "Hebrew", "hi": "Hindi", "it": "Italian", "ja": "Japanese",
        "ko": "Korean", "ms": "Malay", "nl": "Dutch", "no": "Norwegian",
        "pl": "Polish", "pt": "Portuguese", "ru": "Russian", "sv": "Swedish",
        "sw": "Swahili", "tr": "Turkish", "zh": "Chinese",
    }
    catalogue_language_codes = tuple(c.MULTILINGUAL_LANGUAGES)
    _MODEL_KIND = "multilingual"
    _VENV_ENV_VAR = "OMNIVOICE_CHATTERBOX_DIR"
    _WEIGHT_SIZE_HINT = "~3 GB"

    @property
    def supported_languages(self) -> list[str]:
        return list(c.MULTILINGUAL_LANGUAGES)


class ChatterboxTurboBackend(_ChatterboxBase):
    """Chatterbox Turbo — English-only, fast, paralinguistic tags, cloning."""

    id = "chatterbox-turbo"
    display_name = "Chatterbox Turbo (İngilizce, hızlı, duygu etiketleri, MIT)"
    language_display_names = {"en": "English"}
    catalogue_language_codes = c.TURBO_LANGUAGE_CODES
    inline_tags = c.TURBO_TAGS
    _MODEL_KIND = "turbo"
    _VENV_ENV_VAR = "OMNIVOICE_CHATTERBOX_TURBO_DIR"
    _WEIGHT_SIZE_HINT = "~2 GB"

    @property
    def supported_languages(self) -> list[str]:
        return list(c.TURBO_LANGUAGE_CODES)


__all__ = [
    "ChatterboxBackend",
    "ChatterboxTurboBackend",
    "CHATTERBOX_SIDECAR_SCRIPT",
]
