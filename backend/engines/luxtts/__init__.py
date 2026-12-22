"""LuxTTS sidecar package.

LuxTTS (Yatharth Sharma, Apache-2.0 code; LuxTTS weights Apache-2.0) runs in
a long-lived subprocess via the shared ``SubprocessBackend`` primitive, in its
own venv installed from Model Catalogue (pinned GitHub source revision +
LinaCodec + ``torch==2.7.0``):

  * :class:`LuxTTSBackend` (in ``backend.py``) — the SubprocessBackend
    subclass that ``services.tts_backend._LAZY_REGISTRY`` resolves on first
    access.
  * ``sidecar.py`` — the subprocess entry point. Stdlib-only at import time;
    loads torch and zipvoice lazily on the first synthesize op.
  * ``constants.py`` — pinned revisions, upstream URLs, generation defaults.
"""
from __future__ import annotations

from engines.luxtts.backend import LuxTTSBackend

__all__ = ["LuxTTSBackend"]
