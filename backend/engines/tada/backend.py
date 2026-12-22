"""HumeAI TADA TTS backend (MIT code; weights under the Llama 3.2 licence).

Optional on-demand engine: the Model Catalogue install button creates its own
venv (``hume-tada==0.1.9`` + ``torch==2.7.0``); weights download once from
the pinned HuggingFace revisions on first use. The bundled library loads the
Llama 3.2 tokenizer from the gated ``meta-llama/Llama-3.2-1B`` repository,
so a HuggingFace token with Llama 3.2 licence acceptance is required
(``requires_hf_auth=True``).

Capabilities:
  * English via ``HumeAI/tada-1b``; Arabic, Chinese, German, Spanish, French,
    Italian, Japanese, Polish and Portuguese via ``HumeAI/tada-3b-ml``
    (chosen automatically from the request language).
  * Voice cloning from a reference clip + transcript; English falls back to
    the bundled default sample. No presets, no voice design, no speed control.
  * 24 kHz mono output.
"""
from __future__ import annotations

import logging
import math
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from services.subprocess_backend import SubprocessBackend
from engines.tada import constants as t

if TYPE_CHECKING:
    import torch  # noqa: F401

logger = logging.getLogger("omnivoice.tada")

_VENV_ENV_VAR = "OMNIVOICE_TADA_DIR"


def _own_venv_python() -> "Path | None":
    try:
        from services.sidecar_install import engine_venv_python

        return engine_venv_python(_VENV_ENV_VAR)
    except Exception:  # noqa: BLE001 - installer module is optional metadata
        return None


TADA_SIDECAR_SCRIPT: Path = Path(__file__).parent / "sidecar.py"


class TadaBackend(SubprocessBackend):
    """HumeAI TADA — 1B English / 3B-ml multilingual, cloning, 24 kHz."""

    id = "tada"
    display_name = "HumeAI TADA (1B İngilizce / 3B-ml 9 dil, klonlama, Llama 3.2 lisansı)"
    requires_hf_auth = True
    supports_cloning = True
    supports_voice_design = False
    supports_generation_seed = False
    supports_instruct = False
    supports_num_step = False
    supports_guidance_scale = False
    honours_speed = False
    PRESET_VOICES: list[str] = []
    DEFAULT_VOICE = None
    language_display_names = {
        "en": "English", "ar": "Arabic", "zh": "Chinese", "de": "German",
        "es": "Spanish", "fr": "French", "it": "Italian", "ja": "Japanese",
        "pl": "Polish", "pt": "Portuguese",
    }
    catalogue_language_codes = t.SUPPORTED_LANGUAGE_CODES
    gpu_compat: tuple[str, ...] = ("cuda", "rocm", "cpu")
    min_vram_gb = 8.0
    max_ref_seconds = t.MAX_REF_SECONDS
    ref_strategy = "head"
    _DEFAULT_SAMPLE_RATE = t.SAMPLE_RATE
    supports_float_transport = True

    @classmethod
    def shares_parent_torch(cls) -> bool:
        return _own_venv_python() is None

    @classmethod
    def venv_python(cls) -> Path:
        return _own_venv_python() or Path(sys.executable)

    @classmethod
    def sidecar_script(cls) -> Path:
        return TADA_SIDECAR_SCRIPT

    @property
    def recv_timeout_s(self) -> float:
        """Cold load downloads 4-8 GB of weights and CPU synthesis is slow."""
        try:
            v = float(os.environ.get("OMNIVOICE_TADA_RECV_TIMEOUT_S", "900"))
        except (ValueError, TypeError):
            return 900.0
        if not math.isfinite(v):
            return 900.0
        return max(30.0, v)

    @classmethod
    def is_available(cls) -> tuple[bool, str]:
        if _own_venv_python() is None:
            try:
                import tada  # type: ignore[import-not-found]  # noqa: F401
            except Exception:  # noqa: BLE001
                return False, (
                    "HumeAI TADA is not installed yet. Open Model Catalogue → TADA "
                    "and click Install: it creates the engine's own environment "
                    "and the weights (4-8 GB) download on first use. TADA also "
                    "needs a HuggingFace token that accepts the Llama 3.2 licence."
                )
        return True, (
            "ready (PyTorch; cloning; HF token for Llama 3.2 tokenizer needed; "
            "weights download on first use, 4-8 GB)"
        )

    @property
    def sample_rate(self) -> int:
        return self._DEFAULT_SAMPLE_RATE

    @property
    def supported_languages(self) -> list[str]:
        return list(t.SUPPORTED_LANGUAGE_CODES)

    def generate(self, text: str, **kw) -> "torch.Tensor":
        forwarded: dict = {}
        language = kw.get("language")
        if language:
            forwarded["language"] = str(language)
        voice = kw.get("voice") or kw.get("preset_voice")
        if isinstance(voice, str) and voice.strip():
            forwarded["voice"] = voice.strip()
        # Voice cloning: the reference clip and its transcript drive the
        # encoder prompt; non-English requests require both.
        for key in ("ref_audio", "ref_text"):
            value = kw.get(key)
            if value:
                forwarded[key] = value
        return super().generate(text, **forwarded)


__all__ = ["TadaBackend", "TADA_SIDECAR_SCRIPT"]
