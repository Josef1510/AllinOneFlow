"""ZONOS3-Mini sidecar entry point.

Runs under the app's own Python (torch, transformers, soundfile and
huggingface_hub are already there), spawned by
:class:`engines.zonos3.backend.Zonos3Backend` through ``SubprocessBackend``.

Wire protocol — length-prefixed JSON over stdin/stdout, byte-identical to
``services/subprocess_backend.py``::

    [ 4-byte big-endian uint32 length ][ N bytes UTF-8 JSON ]

Op flow:

  1. sidecar -> parent: {"op": "ready", "engine": "zonos3", "sample_rate": 44100}
     The model is NOT loaded yet — that happens lazily on the first
     synthesize op so the 30 s spawn handshake always fits.
  2. {"op": "ping"} -> {"op": "pong", "vram_mb": N}
  3. {"op": "synthesize", "text": "...", "language": "tr",
      "voice": "Savannah" | "ref_audio": "C:/path/ref.wav", "seed": 0}
     Optional {"op": "progress", "stage": "loading_model", "percent": N}
     frames on the cold load, then
     {"op": "audio", "audio_pcm_b64": "<base64 int16 mono>",
      "sample_rate": 44100, "n_samples": N}
  4. {"op": "shutdown"} -> exit 0

Voice sources: ``ref_audio`` clones through the 192-d speaker embedding
(cached per file); otherwise ``voice`` picks one of the 27 release voices.
``language`` accepts ISO codes, English language names or "auto" (-> en_us).
"""
from __future__ import annotations

import argparse
import base64
import collections
import json
import os
import re
import struct
import sys
import traceback
from pathlib import Path

# Mirrors services/subprocess_backend.py::MAX_FRAME_BYTES.
MAX_FRAME_BYTES = 64 * 1024 * 1024

#: Native output rate; the ready frame advertises it.
ZONOS3_SAMPLE_RATE = 44100

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    # The sidecar is launched by path, so its own folder (constants.py and the
    # vendored zonos3_mini package) is not on sys.path yet. Do NOT import the
    # ``engines`` package here: engine venvs don't ship the app backend.
    sys.path.insert(0, str(_HERE))

from constants import (  # noqa: E402
    DEFAULT_VOICE,
    LANGUAGE_CODES,
    LANGUAGE_NAMES,
    MAX_REF_SECONDS,
    MODEL_REPO_ID,
    PINNED_REVISION_SHA,
    SAMPLE_RATE,
    VOICE_PRESETS,
    WEIGHT_FILES,
)

#: Model request codes -> the 43 languages (English has two locales).
_VALID_CODES = frozenset({
    "en_us", "en_gb", "fr_fr", "pt_br", "cmn",
    "de", "es", "it", "ja", "ko", "ar", "bn", "bg", "cs", "da", "nl", "fi",
    "ka", "el", "gu", "he", "hi", "hu", "id", "kn", "ms", "ml", "mr", "no",
    "or", "pl", "pa", "ro", "ru", "sk", "sv", "tl", "ta", "te", "th", "tr",
    "uk", "ur", "vi",
})
_CODE_OVERRIDES = {
    "en": "en_us", "eng": "en_us", "english": "en_us", "en-us": "en_us",
    "british": "en_gb", "british english": "en_gb", "en-gb": "en_gb",
    "zh": "cmn", "chinese": "cmn", "mandarin": "cmn", "mandarin chinese": "cmn",
    "fr": "fr_fr", "french": "fr_fr", "fr-fr": "fr_fr",
    "pt": "pt_br", "portuguese": "pt_br", "pt-br": "pt_br",
}

_EMBED_CACHE_MAX = 16


def _send(stream, obj: dict) -> None:
    body = json.dumps(obj, separators=(",", ":")).encode("utf-8")
    stream.write(struct.pack("!I", len(body)))
    stream.write(body)
    stream.flush()


def _recv(stream):
    header = stream.read(4)
    if len(header) < 4:
        return None
    (n,) = struct.unpack("!I", header)
    if n > MAX_FRAME_BYTES:
        raise IOError(f"frame too large: {n}")
    body = bytearray()
    while len(body) < n:
        chunk = stream.read(n - len(body))
        if not chunk:
            raise IOError("short read")
        body.extend(chunk)
    return json.loads(bytes(body).decode("utf-8"))


def _zonos_language(raw) -> str:
    """Map a caller language (code, name, "auto") to a model request code."""
    if raw is None:
        return "en_us"
    s = str(raw).strip().lower().replace("_", "-")
    if not s or s in ("auto", "multi", "na", "default"):
        return "en_us"
    if s in _CODE_OVERRIDES:
        return _CODE_OVERRIDES[s]
    if s in _VALID_CODES:
        return s
    if s in LANGUAGE_NAMES:
        code = LANGUAGE_NAMES[s]
        return _CODE_OVERRIDES.get(code, code)
    base = re.split(r"[-_]", s)[0]
    if base in _CODE_OVERRIDES:
        return _CODE_OVERRIDES[base]
    if base in _VALID_CODES:
        return base
    if base in LANGUAGE_NAMES:
        code = LANGUAGE_NAMES[base]
        return _CODE_OVERRIDES.get(code, code)
    raise ValueError(
        f"ZONOS3-Mini does not support language {raw!r}; supported: "
        + ", ".join(LANGUAGE_CODES)
    )


# ── model loading ──────────────────────────────────────────────────────────

_model = None
_embed_cache: "collections.OrderedDict[str, object]" = collections.OrderedDict()


def _device_and_dtype():
    import torch

    if torch.cuda.is_available():
        device = "cuda"
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float32
        return device, dtype
    try:
        if torch.cpu.is_bf16_supported():
            return "cpu", torch.bfloat16
    except Exception:  # noqa: BLE001 - older torch: fall through to float32
        pass
    return "cpu", torch.float32


def _load_model(stdout):
    global _model
    if _model is not None:
        return _model

    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 0})

    import torch
    from zonos3_mini import Zonos3MiniForTextToSpeech

    local_dir = (os.environ.get("OMNIVOICE_ZONOS3_MODEL_DIR") or "").strip()
    if local_dir and Path(local_dir).is_dir():
        model_path = local_dir
    else:
        from huggingface_hub import snapshot_download

        model_path = snapshot_download(
            repo_id=MODEL_REPO_ID,
            revision=PINNED_REVISION_SHA,
            allow_patterns=list(WEIGHT_FILES),
        )
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 50})

    device, dtype = _device_and_dtype()
    try:
        model = Zonos3MiniForTextToSpeech.from_pretrained(model_path, dtype=dtype)
    except TypeError:
        # transformers 4.x spells the kwarg torch_dtype.
        model = Zonos3MiniForTextToSpeech.from_pretrained(model_path, torch_dtype=dtype)
    model = model.to(device).eval()
    _model = model
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 100})
    return _model


def _embedding_for(path: str):
    """Cached 192-d speaker embedding for a reference clip (CPU float32)."""
    import torch

    try:
        st = os.stat(path)
        key = f"{path}|{st.st_mtime_ns}|{st.st_size}"
    except OSError:
        key = path
    cached = _embed_cache.get(key)
    if cached is not None:
        _embed_cache.move_to_end(key)
        return cached

    import soundfile as sf

    audio, sr = sf.read(str(path), dtype="float32", always_2d=True)
    audio = audio[: int(sr * MAX_REF_SECONDS)]
    if audio.shape[1] > 1:
        audio = audio.mean(axis=1, keepdims=True)
    with torch.inference_mode():
        emb = _model.embed_speaker(audio.T.copy(), sr)
    emb = emb.detach().float().cpu()
    _embed_cache[key] = emb
    if len(_embed_cache) > _EMBED_CACHE_MAX:
        _embed_cache.popitem(last=False)
    return emb


def _wav_to_pcm_b64(waveform, sample_rate: int) -> tuple[str, int, int]:
    import numpy as np

    arr = np.asarray(waveform, dtype=np.float32).squeeze()
    while arr.ndim > 1:
        arr = arr.mean(axis=int(np.argmin(arr.shape)))
    arr = np.clip(arr, -1.0, 1.0)
    pcm = (arr * 32767.0).astype(np.int16).tobytes()
    return base64.b64encode(pcm).decode("ascii"), int(sample_rate), int(arr.shape[0])


def _measure_vram_mb() -> float:
    try:
        import torch

        if torch.cuda.is_available():
            return float(torch.cuda.memory_allocated() / (1024 * 1024))
    except Exception:  # noqa: BLE001
        pass
    return 0.0


def _handle_synthesize(msg: dict, stdout) -> None:
    text = msg.get("text")
    if not text or not isinstance(text, str):
        raise ValueError("synthesize: missing or non-string 'text'")

    language = _zonos_language(msg.get("language"))
    seed = msg.get("seed")
    try:
        seed = None if seed is None else int(seed)
    except (TypeError, ValueError):
        seed = None

    model = _load_model(stdout)
    import torch

    ref_audio = msg.get("ref_audio") or None
    if isinstance(ref_audio, str) and ref_audio.strip():
        ref_audio = ref_audio.strip()
        if re.match(r"^[a-z][a-z0-9+.\-]*://", ref_audio, re.IGNORECASE):
            raise ValueError("ref_audio must be a local file path, not a URL")
        embedding = _embedding_for(ref_audio)
        voice_kwargs = {
            "speaker_embedding": torch.as_tensor(embedding, dtype=torch.float32),
        }
    else:
        voice = msg.get("voice") or msg.get("preset_voice") or DEFAULT_VOICE
        voice = str(voice).strip()
        match = {v.lower(): v for v in VOICE_PRESETS}.get(voice.lower())
        if match is None:
            raise ValueError(
                f"Unknown ZONOS3-Mini voice {voice!r}; voices: "
                + ", ".join(VOICE_PRESETS)
            )
        voice_kwargs = {"voice": match}

    with torch.inference_mode():
        out = model.generate(text, language=language, seed=seed, **voice_kwargs)
    waveform = out.waveform.detach().cpu().numpy().astype("float32")
    sr = int(out.sampling_rate or SAMPLE_RATE)
    pcm_b64, sr, n_samples = _wav_to_pcm_b64(waveform, sr)
    _send(stdout, {
        "op": "audio",
        "audio_pcm_b64": pcm_b64,
        "sample_rate": sr,
        "n_samples": n_samples,
    })


def _selftest() -> int:
    """Download (if needed) and load the model, then synthesize one word."""
    class _Null:
        def write(self, _b):
            pass

        def flush(self):
            pass

    try:
        model = _load_model(_Null())
        import torch

        with torch.inference_mode():
            out = model.generate("Merhaba.", language="tr", voice=DEFAULT_VOICE, seed=0)
        print(
            "selftest: ok samples=",
            int(out.waveform.numel()),
            "sr=",
            int(out.sampling_rate),
        )
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"selftest: failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exc()
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ZONOS3-Mini sidecar")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return _selftest()

    stdin = sys.stdin.buffer
    # Frames go down a private fd; fd 1 is pointed at stderr so library noise
    # (tqdm bars, warnings, prints) cannot corrupt the frame stream (#1428).
    _frame_fd = os.dup(1)
    os.dup2(2, 1)
    stdout = os.fdopen(_frame_fd, "wb")

    _send(stdout, {
        "op": "ready",
        "engine": "zonos3",
        "sample_rate": SAMPLE_RATE,
    })

    while True:
        try:
            msg = _recv(stdin)
        except Exception as exc:  # noqa: BLE001
            _send(stdout, {
                "op": "error",
                "stage": "recv",
                "message": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc(),
            })
            return 1
        if msg is None:
            return 0
        op = msg.get("op") if isinstance(msg, dict) else None
        try:
            if op == "ping":
                _send(stdout, {"op": "pong", "vram_mb": _measure_vram_mb()})
            elif op == "synthesize":
                _handle_synthesize(msg, stdout)
            elif op == "shutdown":
                return 0
            else:
                _send(stdout, {
                    "op": "error",
                    "stage": "dispatch",
                    "message": f"unknown op: {op!r}",
                })
        except Exception as exc:  # noqa: BLE001
            _send(stdout, {
                "op": "error",
                "stage": op or "unknown",
                "message": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc(),
            })


if __name__ == "__main__":
    sys.exit(main())
