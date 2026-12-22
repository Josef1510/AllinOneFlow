"""LuxTTS engine constants — pinned revisions, files, capabilities.

LuxTTS (Yatharth Sharma, Apache-2.0 code; LuxTTS weights Apache-2.0) is a
fast zero-shot voice-cloning TTS: 48 kHz output in a few diffusion steps
(4 by default), ~1 second of GPU time per sentence, CPU supported (ONNX
runtime). English only. Voice cloning from a short reference clip is
mandatory — there are no built-in voices.

Weights (~1 GB) download once from the pinned HuggingFace revision on first
use (the CPU path also fetches ``openai/whisper-tiny`` for its text
normaliser). The installer pins the GitHub revision and the LinaCodec
codec dependency. This module is stdlib-only.
"""
from __future__ import annotations

#: 40-char pinned revisions.
PINNED_REVISION_SHA: str = "527f245a276a0eb42ea103a7a512bcfd771eb9b6"
SOURCE_REVISION_SHA: str = "2f83316ffc177a72c728e28d155f1f683d7906ca"

#: HuggingFace repo id (weights) and GitHub source.
MODEL_REPO_ID: str = "YatharthS/LuxTTS"
SOURCE_REPO_URL: str = "https://github.com/ysharma3501/LuxTTS.git"
SOURCE_TARBALL_URL: str = (
    "https://github.com/ysharma3501/LuxTTS/archive/2f83316ffc177a72c728e28d155f1f683d7906ca.tar.gz"
)
LINACODEC_URL: str = "git+https://github.com/ysharma3501/LinaCodec.git"
PIPER_PHONEMIZE_FIND_LINKS: str = "https://k2-fsa.github.io/icefall/piper_phonemize.html"

#: Native sample rate (48 kHz mono).
SAMPLE_RATE: int = 48000

#: Generation defaults from upstream (``generate_speech``).
NUM_STEPS: int = 4
GUIDANCE_SCALE: float = 3.0
T_SHIFT: float = 0.5
PROMPT_DURATION_S: float = 5.0

#: Maximum reference clip seconds used for the prompt.
MAX_REF_SECONDS: int = 10

#: Sentence chunk size for long text (the model is trained on short clips).
CHUNK_CHARS: int = 180

#: Supported app language codes (English only).
SUPPORTED_LANGUAGE_CODES: tuple[str, ...] = ("en",)

__all__ = [
    "PINNED_REVISION_SHA", "SOURCE_REVISION_SHA", "MODEL_REPO_ID",
    "SOURCE_REPO_URL", "SOURCE_TARBALL_URL", "LINACODEC_URL",
    "PIPER_PHONEMIZE_FIND_LINKS", "SAMPLE_RATE", "NUM_STEPS",
    "GUIDANCE_SCALE", "T_SHIFT", "PROMPT_DURATION_S", "MAX_REF_SECONDS",
    "CHUNK_CHARS", "SUPPORTED_LANGUAGE_CODES",
]
