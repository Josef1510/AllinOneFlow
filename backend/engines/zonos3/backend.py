"""ZONOS3-Mini TTS backend (Zyphra, Apache-2.0 weights).

Runs in a long-lived sidecar under the parent interpreter: torch,
transformers, soundfile and huggingface_hub are already installed there, so
there is nothing to install — the 2.4 GB weights download once from the
pinned HuggingFace revision on first use (or point
``OMNIVOICE_ZONOS3_MODEL_DIR`` at a local snapshot folder).

Capabilities:
  * 43 languages (including Turkish), 44.1 kHz mono.
  * 27 release voices (``PRESET_VOICES``) — no reference clip needed.
  * Zero-shot cloning from a 5–30 s reference clip through the model's
    192-d speaker encoder (the transcript is not needed).
  * Per-take ``seed`` for repeatable results.

No text instructions / voice design, no speed control and no diffusion step
knobs: those explicit request fields are refused by the shared routes.
"""
from __future__ import annotations

import logging
import math
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from services.subprocess_backend import SubprocessBackend
from engines.zonos3 import constants as z3

if TYPE_CHECKING:
    import torch  # noqa: F401

logger = logging.getLogger("omnivoice.zonos3")

_VENV_ENV_VAR = "OMNIVOICE_ZONOS3_DIR"


def _own_venv_python() -> "Path | None":
    """The venv the one-click installer may have made for this engine."""
    try:
        from services.sidecar_install import engine_venv_python

        return engine_venv_python(_VENV_ENV_VAR)
    except Exception:  # noqa: BLE001 - installer module is optional metadata
        return None


ZONOS3_SIDECAR_SCRIPT: Path = Path(__file__).parent / "sidecar.py"


class Zonos3Backend(SubprocessBackend):
    """ZONOS3-Mini — 43 languages, 27 preset voices + zero-shot cloning."""

    id = "zonos3"
    display_name = "ZONOS3-Mini (43 dil, 27 hazır ses + klonlama, Apache-2.0)"
    supports_cloning = True
    supports_voice_design = False
    supports_generation_seed = True
    supports_instruct = False
    supports_num_step = False
    supports_guidance_scale = False
    honours_speed = False
    PRESET_VOICES = list(z3.VOICE_PRESETS)
    DEFAULT_VOICE = z3.DEFAULT_VOICE
    gpu_compat: tuple[str, ...] = ("cuda", "rocm", "cpu")
    min_vram_gb = 4.0
    max_ref_seconds = float(z3.MAX_REF_SECONDS)
    ref_strategy = "head"
    catalogue_language_codes = z3.LANGUAGE_CODES
    _DEFAULT_SAMPLE_RATE = z3.SAMPLE_RATE

    # ── SubprocessBackend contract ─────────────────────────────────────

    @classmethod
    def shares_parent_torch(cls) -> bool:
        return _own_venv_python() is None

    @classmethod
    def venv_python(cls) -> Path:
        return _own_venv_python() or Path(sys.executable)

    @classmethod
    def sidecar_script(cls) -> Path:
        return ZONOS3_SIDECAR_SCRIPT

    @property
    def recv_timeout_s(self) -> float:
        """Cold load downloads ~2.4 GB and CPU synthesis is slower than GPU."""
        try:
            v = float(os.environ.get("OMNIVOICE_ZONOS3_RECV_TIMEOUT_S", "600"))
        except (ValueError, TypeError):
            return 600.0
        if not math.isfinite(v):
            return 600.0
        return max(30.0, v)

    # ── availability ───────────────────────────────────────────────────

    @classmethod
    def is_available(cls) -> tuple[bool, str]:
        missing = []
        for mod in ("torch", "transformers", "soundfile", "huggingface_hub"):
            try:
                __import__(mod)
            except Exception:  # noqa: BLE001
                missing.append(mod)
        if missing:
            return False, (
                "ZONOS3-Mini needs the packages "
                + ", ".join(missing)
                + ", which are missing from this Python environment. "
                "Reinstall the app dependencies (or run its engine setup)."
            )
        return True, "ready (PyTorch; uses GPU when available, ~2.4 GB weights on first use)"

    # ── TTSBackend protocol ────────────────────────────────────────────

    @property
    def sample_rate(self) -> int:
        return self._DEFAULT_SAMPLE_RATE

    @property
    def supported_languages(self) -> list[str]:
        # Finite 43-language set: the base class rejects unsupported languages
        # and folds picker names / region tags ("Turkish", "zh-CN") to codes.
        return list(z3.LANGUAGE_CODES)

    # ── generate ───────────────────────────────────────────────────────

    def generate(self, text: str, **kw) -> "torch.Tensor":
        # The model has no speed or duration control: refuse explicit values
        # instead of silently rendering at the default rate.
        if kw.get("speed", 1.0) != 1.0 or kw.get("duration") is not None:
            from services.tts_backend import TTSInputError

            raise TTSInputError(
                f"{self.display_name} requires default speed and duration."
            )
        ref_audio = kw.get("ref_audio") or None
        forwarded: dict = {
            "language": kw.get("language"),
        }
        seed = kw.get("seed")
        if seed is not None:
            try:
                forwarded["seed"] = int(seed)
            except (TypeError, ValueError):
                pass
        if ref_audio:
            forwarded["ref_audio"] = str(ref_audio)
        else:
            voice = kw.get("voice") or kw.get("preset_voice") or z3.DEFAULT_VOICE
            voice = str(voice).strip()
            match = {v.lower(): v for v in z3.VOICE_PRESETS}.get(voice.lower())
            if match is None:
                logger.info(
                    "zonos3: unknown voice %r, falling back to %r",
                    voice, z3.DEFAULT_VOICE,
                )
                match = z3.DEFAULT_VOICE
            forwarded["voice"] = match
        return super().generate(text, **forwarded)


__all__ = ["Zonos3Backend", "ZONOS3_SIDECAR_SCRIPT"]
