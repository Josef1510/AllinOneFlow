"""Meta MMS-TTS sidecar entry point.

MMS-TTS needs no separate pip package — it runs under the app's own Python
(which already has ``transformers`` and ``torch``), spawned by
:class:`engines.mms_tts.backend.MMSTTSBackend` through ``SubprocessBackend``.

Wire protocol — length-prefixed JSON over stdin/stdout:

    [ 4-byte big-endian uint32 length ][ N bytes UTF-8 JSON ]

  1. sidecar -> parent: {"op": "ready", "engine": "mms-tts", "sample_rate": 16000}
  2. {"op": "ping"} -> {"op": "pong", "vram_mb": N}
  3. {"op": "synthesize", "text": "...", "language": "tr", "speed": 1.0}
     Optional progress frames during the cold download/load, then
     {"op": "audio", "audio_pcm_b64": ..., "sample_rate": 16000,
      "n_samples": N, "audio_format": "f32le"}
  4. {"op": "shutdown"} -> exit 0

Each requested language downloads its own ~150 MB VITS checkpoint once from
its pinned HuggingFace revision on first use, then stays cached (the two most
recent languages are kept loaded). Set ``OMNIVOICE_MMS_TTS_DIR`` to a folder
with pre-downloaded per-language snapshots (sub-folders named by the 3-letter
MMS code) to skip downloads.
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

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from constants import (  # noqa: E402
    DEFAULT_LANGUAGE,
    LANGUAGE_NAMES,
    MMS_LANGUAGES,
    MMS_TO_APP,
    MODEL_OWNER,
    REPO_PREFIX,
    SAMPLE_RATE,
)

#: Loaded (tokenizer, model, device, sample_rate) per MMS 3-letter code.
_loaded: dict[str, tuple] = {}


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


def _resolve_language(raw) -> tuple[str, str, str]:
    """Return (app code, MMS 3-letter code, pinned revision or '')."""
    s = str(raw or "").strip().lower().replace("_", "-")
    if not s or s in ("auto", "multi"):
        s = DEFAULT_LANGUAGE
    if "-" in s:
        s = s.split("-", 1)[0]
    code = LANGUAGE_NAMES.get(s, s)
    if code in MMS_LANGUAGES:
        mms, sha = MMS_LANGUAGES[code]
        return code, mms, sha
    if code in MMS_TO_APP:
        return MMS_TO_APP[code], code, MMS_LANGUAGES[MMS_TO_APP[code]][1]
    raise ValueError(
        f"MMS-TTS does not support language {raw!r}; supported: "
        + ", ".join(sorted(MMS_LANGUAGES))
    )


def _with_heartbeat(stdout, stage: str, fn):
    stop = threading.Event()

    def _heartbeat() -> None:
        pct = 1
        while not stop.wait(_HEARTBEAT_S):
            pct = min(pct + 2, 90)
            _send(stdout, {"op": "progress", "stage": stage, "percent": pct})

    hb = threading.Thread(target=_heartbeat, daemon=True)
    hb.start()
    try:
        return fn()
    finally:
        stop.set()
        hb.join(timeout=_HEARTBEAT_S + 1)


def _snapshot(mms_code: str, revision: str, stdout) -> Path:
    local_root = (os.environ.get("OMNIVOICE_MMS_TTS_DIR") or "").strip()
    if local_root:
        candidate = Path(local_root) / mms_code
        if candidate.is_dir():
            return candidate
    from huggingface_hub import snapshot_download

    _send(stdout, {"op": "progress", "stage": "downloading_weights", "percent": 0})
    kwargs: dict = {"repo_id": f"{MODEL_OWNER}/{REPO_PREFIX}{mms_code}"}
    if revision:
        kwargs["revision"] = revision
    return Path(_with_heartbeat(
        stdout, "downloading_weights", lambda: snapshot_download(**kwargs),
    ))


def _load(mms_code: str, revision: str, stdout):
    cached = _loaded.get(mms_code)
    if cached is not None:
        return cached
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 0})
    snap = _snapshot(mms_code, revision, stdout)
    import torch
    from transformers import AutoTokenizer, VitsModel

    tokenizer = AutoTokenizer.from_pretrained(str(snap))
    model = VitsModel.from_pretrained(str(snap))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device).eval()
    sr = int(getattr(getattr(model, "config", None), "sampling_rate", SAMPLE_RATE) or SAMPLE_RATE)
    entry = (tokenizer, model, device, sr)
    # Keep memory bounded: the two most recent languages stay resident.
    while len(_loaded) >= 2 and mms_code not in _loaded:
        _loaded.pop(next(iter(_loaded)))
    _loaded[mms_code] = entry
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 100})
    return entry


def _handle_synthesize(msg: dict, stdout) -> None:
    text = msg.get("text")
    if not text or not isinstance(text, str):
        raise ValueError("synthesize: missing or non-string 'text'")
    _app_code, mms_code, revision = _resolve_language(msg.get("language"))
    try:
        speed = float(msg.get("speed", 1.0) or 1.0)
    except (TypeError, ValueError):
        speed = 1.0
    if not (speed > 0):
        speed = 1.0
    speed = max(0.5, min(2.0, speed))

    tokenizer, model, device, sr = _load(mms_code, revision, stdout)
    import numpy as np
    import torch

    inputs = tokenizer(text, return_tensors="pt")
    inputs = {k: v.to(device) for k, v in inputs.items()}
    with torch.inference_mode():
        waveform = model(**inputs, speaking_rate=speed).waveform
    arr = waveform[0].detach().cpu().to(torch.float32).numpy().reshape(-1)
    if arr.size == 0:
        raise RuntimeError("MMS-TTS produced no audio for this text")
    np.clip(arr, -1.0, 1.0, out=arr)
    pcm_b64 = base64.b64encode(arr.astype("<f4").tobytes()).decode("ascii")
    _send(stdout, {
        "op": "audio",
        "audio_pcm_b64": pcm_b64,
        "sample_rate": sr,
        "n_samples": int(arr.shape[0]),
        "audio_format": "f32le",
    })


def _selftest(language: str) -> int:
    class _Null:
        def write(self, _b):
            pass

        def flush(self):
            pass

    try:
        _app_code, mms_code, revision = _resolve_language(language)
        tokenizer, model, device, sr = _load(mms_code, revision, _Null())
        inputs = {k: v.to(device) for k, v in tokenizer("Hello.", return_tensors="pt").items()}
        import torch

        with torch.inference_mode():
            n = int(model(**inputs).waveform.shape[-1])
        print(f"selftest: ok lang={mms_code} samples={n} sr={sr}")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"selftest: failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exc()
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MMS-TTS sidecar")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--language", default="en")
    args = parser.parse_args(argv)
    if args.selftest:
        return _selftest(args.language)

    stdin = sys.stdin.buffer
    _frame_fd = os.dup(1)
    os.dup2(2, 1)
    stdout = os.fdopen(_frame_fd, "wb")

    _send(stdout, {"op": "ready", "engine": "mms-tts", "sample_rate": SAMPLE_RATE})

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
