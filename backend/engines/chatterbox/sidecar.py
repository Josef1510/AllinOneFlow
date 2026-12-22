"""Chatterbox Multilingual / Turbo sidecar entry point.

Runs under the engine's own venv (installed from Model Catalogue with
``chatterbox-tts==0.1.7`` from PyPI). One script serves both engines:
``msg["model"]`` is ``"multilingual"`` (default) or ``"turbo"``. The parent
passes that field from ``ChatterboxBackend`` / ``ChatterboxTurboBackend``.

Wire protocol — length-prefixed JSON over stdin/stdout:

    [ 4-byte big-endian uint32 length ][ N bytes UTF-8 JSON ]

  1. sidecar -> parent: {"op": "ready", "engine": "chatterbox", "sample_rate": 24000}
  2. {"op": "ping"} -> {"op": "pong", "vram_mb": N}
  3. {"op": "synthesize", "model": "multilingual"|"turbo", "text": "...",
      "language": "tr"?, "ref_audio": "<path>"?, "ref_text": "..."?,
      "voice": "default"?}
     Optional progress frames during the cold download/load, then
     {"op": "audio", "audio_pcm_b64": ..., "sample_rate": 24000,
      "n_samples": N, "audio_format": "f32le"}
  4. {"op": "shutdown"} -> exit 0

Weights download once from the pinned HuggingFace revision of
``ResembleAI/chatterbox`` (Multilingual) or ``ResembleAI/chatterbox-turbo``
(Turbo) on first use. Override with ``OMNIVOICE_CHATTERBOX_MODEL_DIR`` or
``OMNIVOICE_CHATTERBOX_TURBO_MODEL_DIR`` to use a local snapshot folder.
Without a reference clip the model's shipped default voice (``conds.pt``)
is used.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import struct
import sys
import threading
import traceback
from pathlib import Path

MAX_FRAME_BYTES = 64 * 1024 * 1024
_HEARTBEAT_S = 5.0
_URL_RE = re.compile(r"^[a-z][a-z0-9+.-]*://", re.IGNORECASE)

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from constants import (  # noqa: E402
    LANGUAGE_NAMES,
    MULTILINGUAL_FILES,
    MULTILINGUAL_LANGUAGES,
    MULTILINGUAL_REPO_ID,
    MULTILINGUAL_REVISION_SHA,
    SAMPLE_RATE,
    TURBO_FILES,
    TURBO_REPO_ID,
    TURBO_REVISION_SHA,
)

#: kind -> {"model": <loaded model>, "default_conds": <saved conds>, "device": str}
_loaded: dict[str, dict] = {}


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


def _resolve_language(raw, kind: str) -> str | None:
    """Return the Chatterbox ``language_id`` for ``kind``; None for default."""
    if kind == "turbo":
        s = str(raw or "").strip().lower()
        if s in ("", "auto", "en", "english", "en-us", "en-gb"):
            return "en"
        raise ValueError(
            f"Chatterbox Turbo is English-only; got language {raw!r}. "
            "Use Chatterbox Multilingual for other languages."
        )
    s = str(raw or "").strip().lower().replace("_", "-")
    if not s or s in ("auto", "multi"):
        return "en"
    if s in ("zh-cn", "zh-tw", "zh-hans", "zh-hant"):
        return "zh"
    if "-" in s:
        s = s.split("-", 1)[0]
    code = LANGUAGE_NAMES.get(s, s)
    if code not in MULTILINGUAL_LANGUAGES:
        raise ValueError(
            f"Chatterbox Multilingual does not support language {raw!r}; "
            "supported: " + ", ".join(sorted(MULTILINGUAL_LANGUAGES))
        )
    return MULTILINGUAL_LANGUAGES[code]


def _pick_device(torch) -> str:
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def _snapshot(kind: str, stdout):
    env_var = "OMNIVOICE_CHATTERBOX_TURBO_MODEL_DIR" if kind == "turbo" else "OMNIVOICE_CHATTERBOX_MODEL_DIR"
    local_dir = (os.environ.get(env_var) or "").strip()
    if local_dir and Path(local_dir).is_dir():
        return Path(local_dir)
    if kind == "turbo":
        repo_id, revision, files = TURBO_REPO_ID, TURBO_REVISION_SHA, TURBO_FILES
    else:
        repo_id, revision, files = MULTILINGUAL_REPO_ID, MULTILINGUAL_REVISION_SHA, MULTILINGUAL_FILES
    stop = threading.Event()

    def _heartbeat() -> None:
        pct = 1
        while not stop.wait(_HEARTBEAT_S):
            pct = min(pct + 2, 90)
            _send(stdout, {"op": "progress", "stage": "downloading_weights", "percent": pct})

    hb = threading.Thread(target=_heartbeat, daemon=True)
    hb.start()
    try:
        from huggingface_hub import snapshot_download

        return Path(snapshot_download(
            repo_id=repo_id,
            revision=revision,
            allow_patterns=list(files),
        ))
    finally:
        stop.set()
        hb.join(timeout=_HEARTBEAT_S + 1)


def _load(kind: str, stdout) -> dict:
    cached = _loaded.get(kind)
    if cached is not None:
        return cached
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 0})
    snap = _snapshot(kind, stdout)
    import torch

    if kind == "turbo":
        from chatterbox.tts_turbo import ChatterboxTurboTTS as _Model
    else:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS as _Model
    device = _pick_device(torch)
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 70})
    model = _Model.from_local(str(snap), device)
    # Remember the shipped default-voice conditioning so a request without a
    # reference clip after a cloned one goes back to the default voice.
    entry = {"model": model, "default_conds": getattr(model, "conds", None), "device": device}
    _loaded[kind] = entry
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 100})
    return entry


def _resolve_ref(msg: dict) -> str | None:
    ref = msg.get("ref_audio")
    if isinstance(ref, str) and ref.strip():
        ref = ref.strip()
        if _URL_RE.match(ref):
            raise ValueError("ref_audio must be a local file path, not a URL")
        if not Path(ref).is_file():
            raise ValueError(f"ref_audio file not found: {ref}")
        return ref
    voice = msg.get("voice") or msg.get("preset_voice")
    if isinstance(voice, str) and voice.strip():
        voice = voice.strip()
        if voice.lower() not in ("default", "auto") and Path(voice).is_file():
            return voice
    return None


def _handle_synthesize(msg: dict, stdout) -> None:
    text = msg.get("text")
    if not text or not isinstance(text, str):
        raise ValueError("synthesize: missing or non-string 'text'")
    kind = "turbo" if str(msg.get("model") or "").strip().lower() == "turbo" else "multilingual"
    language_id = _resolve_language(msg.get("language"), kind)
    entry = _load(kind, stdout)
    model = entry["model"]
    if "default_conds" not in entry or entry["default_conds"] is None:
        entry["default_conds"] = getattr(model, "conds", None)
    ref = _resolve_ref(msg)

    import numpy as np
    import torch

    with torch.inference_mode():
        if ref:
            if kind == "turbo":
                wav = model.generate(text, audio_prompt_path=ref)
            else:
                wav = model.generate(text, language_id=language_id, audio_prompt_path=ref)
        else:
            # generate() mutates model.conds only when an audio prompt is
            # given; restore the shipped default so a previous cloned call
            # does not leak into this one.
            default_conds = entry.get("default_conds")
            if default_conds is not None:
                model.conds = default_conds
            if kind == "turbo":
                wav = model.generate(text)
            else:
                wav = model.generate(text, language_id=language_id)

    if hasattr(wav, "detach"):
        arr = wav.detach().cpu().numpy()
    else:
        arr = np.asarray(wav)
    arr = np.asarray(arr, dtype=np.float32).reshape(-1)
    if arr.size == 0:
        raise RuntimeError("Chatterbox produced no audio for this text")
    sr = int(getattr(model, "sr", SAMPLE_RATE) or SAMPLE_RATE)
    np.clip(arr, -1.0, 1.0, out=arr)
    pcm_b64 = base64.b64encode(arr.astype("<f4").tobytes()).decode("ascii")
    _send(stdout, {
        "op": "audio",
        "audio_pcm_b64": pcm_b64,
        "sample_rate": sr,
        "n_samples": int(arr.shape[0]),
        "audio_format": "f32le",
    })


def _selftest(kind: str) -> int:
    class _Null:
        def write(self, _b):
            pass

        def flush(self):
            pass

    try:
        entry = _load(kind, _Null())
        model = entry["model"]
        import torch

        text = "Hello [laugh]" if kind == "turbo" else "Hello."
        with torch.inference_mode():
            if kind == "turbo":
                wav = model.generate(text)
            else:
                wav = model.generate(text, language_id="en")
        n = int(wav.detach().cpu().numpy().reshape(-1).shape[0]) if hasattr(wav, "detach") else int(len(wav))
        print(f"selftest: ok kind={kind} samples={n} sr={getattr(model, 'sr', SAMPLE_RATE)}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"selftest: failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exc()
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chatterbox sidecar")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--model", choices=("multilingual", "turbo"), default="multilingual")
    args = parser.parse_args(argv)
    if args.selftest:
        return _selftest(args.model)

    stdin = sys.stdin.buffer
    _frame_fd = os.dup(1)
    os.dup2(2, 1)
    stdout = os.fdopen(_frame_fd, "wb")

    _send(stdout, {"op": "ready", "engine": "chatterbox", "sample_rate": SAMPLE_RATE})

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
                _send(stdout, {"op": "pong", "vram_mb": 0.0})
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
