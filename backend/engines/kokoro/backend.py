"""Kokoro-82M TTS backend (hexgrad, Apache-2.0 code and weights).

Optional on-demand engine: the Model Catalogue install button creates its own
venv (``kokoro==0.9.4`` + ``misaki``); the ~330 MB weights and the voice packs
download once from the pinned HuggingFace revision on first use (or point
``OMNIVOICE_KOKORO_MODEL_DIR`` at a local snapshot folder).

Capabilities:
  * 82M parameters, 24 kHz mono, very fast on CPU.
  * 54 release voices across 7 exposed languages (American/British English,
    Spanish, French, Hindi, Italian, Portuguese, Chinese).
  * No voice cloning and no text instructions.
"""
from __future__ import annotations

import logging
import math
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from services.subprocess_backend import SubprocessBackend
from engines.kokoro import constants as k

if TYPE_CHECKING:
    import torch  # noqa: F401

logger = logging.getLogger("omnivoice.kokoro")

_VENV_ENV_VAR = "OMNIVOICE_KOKORO_DIR"


def _own_venv_python() -> "Path | None":
    """The venv the one-click installer may have made for this engine."""
    try:
        from services.sidecar_install import engine_venv_python

        return engine_venv_python(_VENV_ENV_VAR)
    except Exception:  # noqa: BLE001 - installer module is optional metadata
        return None


KOKORO_SIDECAR_SCRIPT: Path = Path(__file__).parent / "sidecar.py"


class KokoroBackend(SubprocessBackend):
    """Kokoro-82M — 54 voices, 7 languages, CPU-fast Apache-2.0 TTS."""

    id = "kokoro"
    display_name = "Kokoro-82M (8 dil, 54 ses, CPU hızlı, Apache-2.0)"
    supports_cloning = False
    supports_voice_design = False
    supports_generation_seed = False
    supports_instruct = False
    supports_num_step = False
    supports_guidance_scale = False
    honours_speed = True
    PRESET_VOICES = list(k.PRESET_VOICES)
    DEFAULT_VOICE = k.DEFAULT_VOICE
    language_display_names = {
        "en": "English", "es": "Spanish", "fr": "French", "hi": "Hindi",
        "it": "Italian", "pt": "Portuguese", "zh": "Chinese",
    }
    catalogue_language_codes = k.SUPPORTED_LANGUAGE_CODES
    gpu_compat: tuple[str, ...] = ("cuda", "rocm", "cpu")
    min_vram_gb = 1.0
    _DEFAULT_SAMPLE_RATE = k.SAMPLE_RATE
    supports_float_transport = True

    # ── SubprocessBackend contract ─────────────────────────────────────

    @classmethod
    def shares_parent_torch(cls) -> bool:
        return _own_venv_python() is None

    @classmethod
    def venv_python(cls) -> Path:
        return _own_venv_python() or Path(sys.executable)

    @classmethod
    def sidecar_script(cls) -> Path:
        return KOKORO_SIDECAR_SCRIPT

    @property
    def recv_timeout_s(self) -> float:
        """Cold load downloads ~330 MB and CPU synthesis is slower than GPU."""
        try:
            v = float(os.environ.get("OMNIVOICE_KOKORO_RECV_TIMEOUT_S", "600"))
        except (ValueError, TypeError):
            return 600.0
        if not math.isfinite(v):
            return 600.0
        return max(30.0, v)

    # ── availability ───────────────────────────────────────────────────

    @classmethod
    def is_available(cls) -> tuple[bool, str]:
        if _own_venv_python() is None:
            try:
                import kokoro  # type: ignore[import-not-found]  # noqa: F401
            except Exception:  # noqa: BLE001
                return False, (
                    "Kokoro is not installed yet. Open Model Catalogue → Kokoro "
                    "and click Install: it creates the engine's own environment "
                    "and the ~330 MB weights download on first use."
                )
        return True, "ready (PyTorch; CPU-fast; weights download on first use, ~330 MB)"

    # ── TTSBackend protocol ────────────────────────────────────────────

    @property
    def sample_rate(self) -> int:
        return self._DEFAULT_SAMPLE_RATE

    @property
    def supported_languages(self) -> list[str]:
        return list(k.SUPPORTED_LANGUAGE_CODES)

    # ── generate ───────────────────────────────────────────────────────

    def generate(self, text: str, **kw) -> "torch.Tensor":
        voice = str(kw.get("voice") or kw.get("preset_voice") or k.DEFAULT_VOICE).strip()
        try:
            speed = float(kw.get("speed", 1.0) or 1.0)
        except (TypeError, ValueError):
            speed = 1.0
        if not math.isfinite(speed) or speed <= 0:
            speed = 1.0
        speed = max(0.5, min(2.0, speed))
        forwarded: dict = {"voice": voice, "speed": speed}
        language = kw.get("language")
        if language:
            forwarded["language"] = str(language)
        return super().generate(text, **forwarded)


__all__ = ["KokoroBackend", "KOKORO_SIDECAR_SCRIPT"]
