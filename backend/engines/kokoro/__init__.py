"""Kokoro-82M sidecar package.

Kokoro-82M (hexgrad, Apache-2.0 code and weights) runs in a long-lived
subprocess via the shared ``SubprocessBackend`` primitive, in its own venv
installed from Model Catalogue (or the app's Python when ``kokoro`` is
installed there):

  * :class:`KokoroBackend` (in ``backend.py``) — the SubprocessBackend
    subclass that ``services.tts_backend._LAZY_REGISTRY`` resolves on first
    access.
  * ``sidecar.py`` — the subprocess entry point. Stdlib-only at import time;
    loads torch and kokoro lazily on the first synthesize op.
  * ``constants.py`` — pinned revision SHA, 54 voices, language mapping.
"""
from __future__ import annotations

from engines.kokoro.backend import KokoroBackend

__all__ = ["KokoroBackend"]
