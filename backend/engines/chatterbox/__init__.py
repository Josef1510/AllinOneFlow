"""Chatterbox Multilingual and Turbo sidecar package (Resemble AI, MIT).

Both checkpoints run in a long-lived subprocess via the shared
``SubprocessBackend`` primitive, each in its own venv installed from Model
Catalogue (or the app Python when ``chatterbox-tts`` is installed there):

  * :class:`ChatterboxBackend` (id ``chatterbox``) — 23 languages, cloning,
    default built-in voice.
  * :class:`ChatterboxTurboBackend` (id ``chatterbox-turbo``) — English-only,
    faster, paralinguistic tags.

The shared ``sidecar.py`` selects the checkpoint from the request's
``model`` field. Constants (pinned revisions, file lists, languages, tags)
live in ``constants.py``.
"""
from __future__ import annotations

from engines.chatterbox.backend import (
    ChatterboxBackend,
    ChatterboxTurboBackend,
)

__all__ = ["ChatterboxBackend", "ChatterboxTurboBackend"]
