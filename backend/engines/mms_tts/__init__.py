"""Meta MMS-TTS sidecar package.

MMS-TTS (Meta AI, CC-BY-NC-4.0 weights) runs in a long-lived subprocess via
the shared ``SubprocessBackend`` primitive, under the app's own Python (no
separate pip package — ``transformers`` and ``torch`` are already there):

  * :class:`MMSTTSBackend` (in ``backend.py``) — the SubprocessBackend subclass
    that ``services.tts_backend._LAZY_REGISTRY`` resolves on first access.
  * ``sidecar.py`` — the subprocess entry point. Stdlib-only at import time;
    loads transformers lazily per language on the first synthesize op.
  * ``constants.py`` — 49 verified languages with pinned revisions.
"""
from __future__ import annotations

from engines.mms_tts.backend import MMSTTSBackend

__all__ = ["MMSTTSBackend"]
