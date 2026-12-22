"""Kokoro-82M sidecar entry point.

Runs under the engine's own venv (installed from Model Catalogue with
``kokoro==0.9.4``) or the app's Python when the package is installed there.
Spawned by :class:`engines.kokoro.backend.KokoroBackend` through
``SubprocessBackend``.

Wire protocol — length-prefixed JSON over stdin/stdout:

    [ 4-byte big-endian uint32 length ][ N bytes UTF-8 JSON ]

Op flow:

  1. sidecar -> parent: {"op": "ready", "engine": "kokoro", "sample_rate": 24000}
     The model is NOT loaded yet — that happens lazily on the first
     synthesize op so the 30 s spawn handshake always fits.
  2. {"op": "ping"} -> {"op": "pong", "vram_mb": N}
  3. {"op": "synthesize", "text": "...", "language": "tr"?, "voice": "af_heart",
      "speed": 1.0}
     Optional {"op": "progress", ...} frames during the cold download/load,
     then {"op": "audio", "audio_pcm_b64": "<base64 float32 mono>",
           "sample_rate": 24000, "n_samples": N, "audio_format": "f32le"}
  4. {"op": "shutdown"} -> exit 0

Weights (~330 MB) download once from the pinned ``hexgrad/Kokoro-82M``
revision on first use (or point ``OMNIVOICE_KOKORO_MODEL_DIR`` at a local
snapshot folder).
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

# Mirrors services/subprocess_backend.py::MAX_FRAME_BYTES.
MAX_FRAME_BYTES = 64 * 1024 * 1024

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from constants import (  # noqa: E402
    DEFAULT_VOICE_BY_LANG,
    LANGUAGE_NAMES,
    LANGUAGE_TO_PIPELINE,
    MODEL_REPO_ID,
    PINNED_REVISION_SHA,
    PIPELINE_TO_LANGUAGE,
    SAMPLE_RATE,
    VOICES_BY_LANG,
    WEIGHT_FILES,
)

_HEARTBEAT_S = 5.0
_CHUNK_CHARS = 320

_state: dict = {"model": None, "snapshot": None, "pipelines": {}}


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


def _resolve_language(raw) -> str:
    """Map caller language (code, name, "auto") to a Kokoro pipeline letter."""
    if raw is None:
        return "a"
    s = str(raw).strip().lower().replace("_", "-")
    if not s or s in ("auto", "multi", "na", "default"):
        return "a"
    if s in ("en-gb", "british english", "british", "en_gb"):
        return "b"
    if s in ("zh-cn", "zh-tw", "zh-hans", "zh-hant"):
        return "z"
    if "-" in s:
        s = s.split("-", 1)[0]
    code = LANGUAGE_NAMES.get(s, s)
    if code == "ja":
        raise ValueError(
            "Kokoro Japanese needs the optional misaki[ja] package (pyopenjtalk), "
            "which is not installed. Pick English, Spanish, French, Hindi, "
            "Italian, Portuguese or Chinese, or install misaki[ja] in the engine venv."
        )
    letter = LANGUAGE_TO_PIPELINE.get(code)
    if letter is None:
        raise ValueError(
            f"Kokoro does not support language {raw!r}; supported: "
            + ", ".join(sorted(LANGUAGE_TO_PIPELINE))
        )
    return letter


def _pick_voice(raw_voice, lang_letter: str) -> tuple[str, str]:
    """Return (voice name, pipeline letter); a voice from the other language
    family is replaced by that language's default voice."""
    requested = str(raw_voice or "").strip()
    known = {v.lower(): v for voices in VOICES_BY_LANG.values() for v in voices}
    voice = known.get(requested.lower())
    if voice is None:
        voice = DEFAULT_VOICE_BY_LANG.get(lang_letter, "af_heart")
    voice_letter = voice[0]
    if voice_letter in VOICES_BY_LANG:
        voice_lang = PIPELINE_TO_LANGUAGE.get(voice_letter)
        requested_lang = PIPELINE_TO_LANGUAGE.get(lang_letter)
        if voice_letter != lang_letter:
            if voice_lang == requested_lang:
                # e.g. request English with a British voice -> use the 'b' pipeline.
                lang_letter = voice_letter
            else:
                voice = DEFAULT_VOICE_BY_LANG.get(lang_letter, "af_heart")
    return voice, lang_letter


def _load(stdout) -> None:
    if _state["model"] is not None:
        return
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 0})

    local_dir = (os.environ.get("OMNIVOICE_KOKORO_MODEL_DIR") or "").strip()
    snapshot = Path(local_dir) if local_dir and Path(local_dir).is_dir() else None
    if snapshot is None:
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

            snapshot = Path(snapshot_download(
                repo_id=MODEL_REPO_ID,
                revision=PINNED_REVISION_SHA,
                allow_patterns=list(WEIGHT_FILES),
            ))
        finally:
            stop.set()
            hb.join(timeout=_HEARTBEAT_S + 1)

    import torch
    from kokoro.model import KModel

    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 80})
    device = "cuda" if torch.cuda.is_available() else "cpu"
    kmodel = KModel(
        config=str(snapshot / "config.json"),
        model=str(snapshot / "kokoro-v1_0.pth"),
    ).to(device).eval()
    _state["model"] = kmodel
    _state["snapshot"] = snapshot
    _state["pipelines"] = {}
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 100})


def _pipeline(lang_letter: str):
    pipe = _state["pipelines"].get(lang_letter)
    if pipe is not None:
        return pipe
    from kokoro import KPipeline

    pipe = KPipeline(
        lang_code=lang_letter,
        repo_id=MODEL_REPO_ID,
        model=_state["model"],
    )
    _state["pipelines"][lang_letter] = pipe
    return pipe


def _split_text(text: str) -> list[str]:
    """Pack sentences into chunks short enough for every Kokoro frontend."""
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= _CHUNK_CHARS:
        return [text]
    sentences = [s.strip() for s in re.split(r"(?<=[.!?…。！？])\s+|\n+", text) if s.strip()]
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if current and len(current) + 1 + len(sentence) > _CHUNK_CHARS:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return chunks or [text]


def _pcm_b64(arr, sample_rate: int) -> tuple[str, int, int]:
    import numpy as np

    arr = np.asarray(arr, dtype=np.float32).reshape(-1)
    np.clip(arr, -1.0, 1.0, out=arr)
    return base64.b64encode(arr.astype("<f4").tobytes()).decode("ascii"), int(sample_rate), int(arr.shape[0])


def _handle_synthesize(msg: dict, stdout) -> None:
    text = msg.get("text")
    if not text or not isinstance(text, str):
        raise ValueError("synthesize: missing or non-string 'text'")

    lang_letter = _resolve_language(msg.get("language"))
    voice, lang_letter = _pick_voice(msg.get("voice") or msg.get("preset_voice"), lang_letter)
    try:
        speed = float(msg.get("speed", 1.0))
    except (TypeError, ValueError):
        speed = 1.0
    if not (speed > 0):
        speed = 1.0
    speed = max(0.5, min(2.0, speed))

    _load(stdout)
    import numpy as np
    import torch

    snap: Path = _state["snapshot"]
    voice_path = str(snap / "voices" / f"{voice}.pt")
    pipe = _pipeline(lang_letter)
    parts = []
    with torch.inference_mode():
        for chunk in _split_text(text):
            for _gs, _ps, audio in pipe(chunk, voice=voice_path, speed=speed):
                if audio is None:
                    continue
                if hasattr(audio, "detach"):
                    audio = audio.detach().cpu().numpy()
                arr = np.asarray(audio, dtype=np.float32).reshape(-1)
                if arr.size:
                    parts.append(arr)
    if not parts:
        raise RuntimeError("Kokoro produced no audio for this text")
    pcm_b64, sr, n_samples = _pcm_b64(np.concatenate(parts), SAMPLE_RATE)
    _send(stdout, {
        "op": "audio",
        "audio_pcm_b64": pcm_b64,
        "sample_rate": sr,
        "n_samples": n_samples,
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
        snap = _state["snapshot"]
        pipe = _pipeline("a")
        with __import__("torch").inference_mode():
            out = list(pipe("Hello.", voice=str(snap / "voices" / "af_heart.pt"), speed=1.0))
        n = sum(int(__import__("numpy").asarray(a).size) for _g, _p, a in out if a is not None)
        print("selftest: ok samples=", n, "sr=", SAMPLE_RATE)
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"selftest: failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exc()
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kokoro-82M sidecar")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return _selftest()

    stdin = sys.stdin.buffer
    _frame_fd = os.dup(1)
    os.dup2(2, 1)
    stdout = os.fdopen(_frame_fd, "wb")

    _send(stdout, {"op": "ready", "engine": "kokoro", "sample_rate": SAMPLE_RATE})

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
