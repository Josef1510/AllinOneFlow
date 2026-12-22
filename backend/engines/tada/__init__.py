"""HumeAI TADA sidecar package.

TADA (Hume AI, MIT code; weights under the Llama 3.2 licence) runs in a
long-lived subprocess via the shared ``SubprocessBackend`` primitive, in its
own venv installed from Model Catalogue (``hume-tada==0.1.9`` +
``torch==2.7.0``):

  * :class:`TadaBackend` (in ``backend.py``) — the SubprocessBackend subclass
    that ``services.tts_backend._LAZY_REGISTRY`` resolves on first access.
  * ``sidecar.py`` — the subprocess entry point. Stdlib-only at import time;
    loads torch and tada lazily on the first synthesize op.
  * ``constants.py`` — pinned revisions, language/aligner mapping, defaults.
"""
from __future__ import annotations

from engines.tada.backend import TadaBackend

__all__ = ["TadaBackend"]
