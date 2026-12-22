"""LuxTTS sidecar entry point.

Runs under the engine's own venv (installed from Model Catalogue with the
pinned LuxTTS source revision, ``linacodec`` and ``torch==2.7.0``), spawned by
:class:`engines.luxtts.backend.LuxTTSBackend` through ``SubprocessBackend``.

Wire protocol — length-prefixed JSON over stdin/stdout:

    [ 4-byte big-endian uint32 length ][ N bytes UTF-8 JSON ]

  1. sidecar -> parent: {"op": "ready", "engine": "luxtts", "sample_rate": 48000}
  2. {"op": "ping"} -> {"op": "pong", "vram_mb": N}
  3. {"op": "synthesize", "text": "...", "ref_audio": "<wav path>",
      "language": "en"?, "speed": 1.0}
     Optional progress frames during the cold download/load, then
     {"op": "audio", "audio_pcm_b64": ..., "sample_rate": 48000,
      "n_samples": N, "audio_format": "f32le"}
  4. {"op": "shutdown"} -> exit 0

LuxTTS needs a reference clip for every synthesis (zero-shot cloning; there
are no preset voices). On first use the pinned ``YatharthS/LuxTTS`` snapshot
downloads (~1 GB); set ``OMNIVOICE_LUXTTS_MODEL_DIR`` to a local snapshot
folder to skip the download.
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
    CHUNK_CHARS,
    GUIDANCE_SCALE,
    MAX_REF_SECONDS,
    MODEL_REPO_ID,
    NUM_STEPS,
    PINNED_REVISION_SHA,
    PROMPT_DURATION_S,
    SAMPLE_RATE,
    T_SHIFT,
)

_state: dict = {"model": None}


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


def _load(stdout) -> None:
    if _state["model"] is not None:
        return
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 0})

    local_dir = (os.environ.get("OMNIVOICE_LUXTTS_MODEL_DIR") or "").strip()
    snapshot = Path(local_dir) if local_dir and Path(local_dir).is_dir() else None
    if snapshot is None:
        stop = threading.Event()

        def _heartbeat() -> None:
            pct = 1
            while not stop.wait(_HEARTBEAT_S):
                pct = min(pct + 2, 80)
                _send(stdout, {"op": "progress", "stage": "downloading_weights", "percent": pct})

        hb = threading.Thread(target=_heartbeat, daemon=True)
        hb.start()
        try:
            from huggingface_hub import snapshot_download

            snapshot = Path(snapshot_download(
                repo_id=MODEL_REPO_ID,
                revision=PINNED_REVISION_SHA,
            ))
        finally:
            stop.set()
            hb.join(timeout=_HEARTBEAT_S + 1)

    import torch
    from zipvoice.luxvoice import LuxTTS

    device = "cuda" if torch.cuda.is_available() else "cpu"
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 60})
    model = LuxTTS(str(snapshot), device=device, threads=2)
    _state["model"] = model
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 100})


def _split_text(text: str) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= CHUNK_CHARS:
        return [text]
    sentences = [s.strip() for s in re.split(r"(?<=[.!?…。！？])\s+|\n+", text) if s.strip()]
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if current and len(current) + 1 + len(sentence) > CHUNK_CHARS:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return chunks or [text]


def _resolve_ref(msg: dict) -> str:
    ref = msg.get("ref_audio") or msg.get("voice") or msg.get("preset_voice")
    if not isinstance(ref, str) or not ref.strip():
        raise ValueError(
            "LuxTTS needs a reference audio clip (zero-shot voice cloning). "
            "Pick a reference clip or a saved voice profile."
        )
    ref = ref.strip()
    if _URL_RE.match(ref):
        raise ValueError("ref_audio must be a local file path, not a URL")
    if not Path(ref).is_file():
        raise ValueError(f"ref_audio file not found: {ref}")
    return ref


def _handle_synthesize(msg: dict, stdout) -> None:
    text = msg.get("text")
    if not text or not isinstance(text, str):
        raise ValueError("synthesize: missing or non-string 'text'")
    try:
        speed = float(msg.get("speed", 1.0) or 1.0)
    except (TypeError, ValueError):
        speed = 1.0
    if not (speed > 0):
        speed = 1.0
    speed = max(0.5, min(2.0, speed))
    ref = _resolve_ref(msg)

    _load(stdout)
    import numpy as np
    import soundfile as sf
    import torch

    model = _state["model"]
    # Duration of the prompt window (seconds), clipped to the reference length.
    info = sf.info(ref)
    ref_seconds = float(info.frames) / float(info.samplerate or 24000)
    duration = max(1.0, min(PROMPT_DURATION_S, MAX_REF_SECONDS, ref_seconds))

    chunks = _split_text(text)
    pieces: list = []
    gap = np.zeros(int(SAMPLE_RATE * 0.12), dtype=np.float32)
    with torch.inference_mode():
        encode_dict = model.encode_prompt(ref, duration=duration, rms=0.001)
        for i, chunk in enumerate(chunks):
            wav = model.generate_speech(
                chunk,
                encode_dict,
                num_steps=NUM_STEPS,
                guidance_scale=GUIDANCE_SCALE,
                t_shift=T_SHIFT,
                speed=speed,
            )
            if hasattr(wav, "detach"):
                arr = wav.detach().cpu().numpy()
            else:
                arr = np.asarray(wav)
            arr = np.asarray(arr, dtype=np.float32).reshape(-1)
            if arr.size == 0:
                continue
            if pieces:
                pieces.append(gap)
            pieces.append(arr)
    if not pieces:
        raise RuntimeError("LuxTTS produced no audio for this text")
    out = np.concatenate(pieces)
    np.clip(out, -1.0, 1.0, out=out)
    pcm_b64 = base64.b64encode(out.astype("<f4").tobytes()).decode("ascii")
    _send(stdout, {
        "op": "audio",
        "audio_pcm_b64": pcm_b64,
        "sample_rate": SAMPLE_RATE,
        "n_samples": int(out.shape[0]),
        "audio_format": "f32le",
    })


def _selftest() -> int:
    class _Null:
        def write(self, _b):
            pass

        def flush(self):
            pass

    try:
        _load(_Null())
        print("selftest: ok model loaded sr=", SAMPLE_RATE)
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"selftest: failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exc()
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LuxTTS sidecar")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return _selftest()

    stdin = sys.stdin.buffer
    _frame_fd = os.dup(1)
    os.dup2(2, 1)
    stdout = os.fdopen(_frame_fd, "wb")

    _send(stdout, {"op": "ready", "engine": "luxtts", "sample_rate": SAMPLE_RATE})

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
