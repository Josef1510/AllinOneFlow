"""LuxTTS TTS backend (Yatharth Sharma, Apache-2.0 code; LuxTTS weights Apache-2.0).

Optional on-demand engine: the Model Catalogue install button creates its own
venv from the pinned GitHub source revision, LinaCodec and
``torch==2.7.0``; the ~1 GB weights download once from the pinned HuggingFace
revision on first use (or point ``OMNIVOICE_LUXTTS_MODEL_DIR`` at a local
snapshot folder).

Capabilities:
  * Zero-shot voice cloning from a reference clip (mandatory; no presets).
  * English only, 48 kHz mono, 4 diffusion steps — very fast on GPU and
    usable on CPU (ONNX runtime).
  * No text instructions and no voice design.
"""
from __future__ import annotations

import logging
import math
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from services.subprocess_backend import SubprocessBackend
from engines.luxtts import constants as l

if TYPE_CHECKING:
    import torch  # noqa: F401

logger = logging.getLogger("omnivoice.luxtts")

_VENV_ENV_VAR = "OMNIVOICE_LUXTTS_DIR"


def _own_venv_python() -> "Path | None":
    try:
        from services.sidecar_install import engine_venv_python

        return engine_venv_python(_VENV_ENV_VAR)
    except Exception:  # noqa: BLE001 - installer module is optional metadata
        return None


LUXTTS_SIDECAR_SCRIPT: Path = Path(__file__).parent / "sidecar.py"


class LuxTTSBackend(SubprocessBackend):
    """LuxTTS — 48 kHz zero-shot voice cloning in 4 steps, English."""

    id = "luxtts"
    display_name = "LuxTTS (İngilizce, 48 kHz, çok hızlı klonlama, Apache-2.0)"
    supports_cloning = True
    supports_voice_design = False
    supports_generation_seed = False
    supports_instruct = False
    supports_num_step = False
    supports_guidance_scale = False
    honours_speed = True
    PRESET_VOICES: list[str] = []
    DEFAULT_VOICE = None
    language_display_names = {"en": "English"}
    catalogue_language_codes = l.SUPPORTED_LANGUAGE_CODES
    gpu_compat: tuple[str, ...] = ("cuda", "rocm", "cpu")
    min_vram_gb = 2.0
    max_ref_seconds = l.MAX_REF_SECONDS
    ref_strategy = "head"
    _DEFAULT_SAMPLE_RATE = l.SAMPLE_RATE
    supports_float_transport = True
    #: 48 kHz high-rate output: skip the app's down-sampled mastering pass.
    applies_own_mastering = True

    @classmethod
    def shares_parent_torch(cls) -> bool:
        return _own_venv_python() is None

    @classmethod
    def venv_python(cls) -> Path:
        return _own_venv_python() or Path(sys.executable)

    @classmethod
    def sidecar_script(cls) -> Path:
        return LUXTTS_SIDECAR_SCRIPT

    @property
    def recv_timeout_s(self) -> float:
        """Cold load downloads ~1 GB and CPU synthesis is slower than GPU."""
        try:
            v = float(os.environ.get("OMNIVOICE_LUXTTS_RECV_TIMEOUT_S", "600"))
        except (ValueError, TypeError):
            return 600.0
        if not math.isfinite(v):
            return 600.0
        return max(30.0, v)

    @classmethod
    def is_available(cls) -> tuple[bool, str]:
        if _own_venv_python() is None:
            try:
                from zipvoice.luxvoice import LuxTTS  # type: ignore[import-not-found]  # noqa: F401
            except Exception:  # noqa: BLE001
                return False, (
                    "LuxTTS is not installed yet. Open Model Catalogue → LuxTTS "
                    "and click Install: it creates the engine's own environment "
                    "and the ~1 GB weights download on first use."
                )
        return True, "ready (PyTorch; cloning required; weights download on first use, ~1 GB)"

    @property
    def sample_rate(self) -> int:
        return self._DEFAULT_SAMPLE_RATE

    @property
    def supported_languages(self) -> list[str]:
        return list(l.SUPPORTED_LANGUAGE_CODES)

    def generate(self, text: str, **kw) -> "torch.Tensor":
        if not kw.get("ref_audio") and not kw.get("voice") and not kw.get("preset_voice"):
            raise ValueError(
                "LuxTTS needs a reference audio clip (zero-shot voice cloning). "
                "Pick a reference clip or a saved voice profile."
            )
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
        # The reference clip is mandatory for LuxTTS: forward it (and the
        # optional transcript) to the sidecar with the request.
        for key in ("ref_audio", "ref_text"):
            value = kw.get(key)
            if value:
                forwarded[key] = value
        return super().generate(text, **forwarded)


__all__ = ["LuxTTSBackend", "LUXTTS_SIDECAR_SCRIPT"]
