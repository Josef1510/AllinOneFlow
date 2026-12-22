"""ZONOS3-Mini sidecar package.

ZONOS3-Mini (Zyphra, Apache-2.0 weights) runs in a long-lived subprocess via
the shared ``SubprocessBackend`` primitive, under the parent interpreter
(torch, transformers and soundfile are already in the app environment):

  * :class:`Zonos3Backend` (in ``backend.py``) — the SubprocessBackend
    subclass that ``services.tts_backend._LAZY_REGISTRY`` resolves on first
    access.
  * ``sidecar.py`` — the subprocess entry point. Stdlib-only at import time;
    loads torch and the vendored model lazily on the first synthesize op.
  * ``constants.py`` — pinned revision SHA, 27 release voices, 43 languages.
  * ``zonos3_mini/`` — the model architecture, vendored from
    ``Zyphra/ZONOS3-Mini-hf`` at the pinned revision (MIT code with
    Apache-2.0 and BSD-2-Clause parts; see its NOTICE and licenses/).
"""
from __future__ import annotations

from engines.zonos3.backend import Zonos3Backend

__all__ = ["Zonos3Backend"]
