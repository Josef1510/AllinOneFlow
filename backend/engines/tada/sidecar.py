"""HumeAI TADA sidecar entry point.

Runs under the engine's own venv (installed from Model Catalogue with
``hume-tada==0.1.9`` and ``torch==2.7.0``), spawned by
:class:`engines.tada.backend.TadaBackend` through ``SubprocessBackend``.

Wire protocol — length-prefixed JSON over stdin/stdout:

    [ 4-byte big-endian uint32 length ][ N bytes UTF-8 JSON ]

  1. sidecar -> parent: {"op": "ready", "engine": "tada", "sample_rate": 24000}
  2. {"op": "ping"} -> {"op": "pong", "vram_mb": N}
  3. {"op": "synthesize", "text": "...", "language": "tr"?, "ref_audio": "<path>"?,
      "ref_text": "..."?, "voice": "default"?}
     Optional progress frames during the cold download/load, then
     {"op": "audio", "audio_pcm_b64": ..., "sample_rate": 24000,
      "n_samples": N, "audio_format": "f32le"}
  4. {"op": "shutdown"} -> exit 0

Model selection: English (or unset) uses ``HumeAI/tada-1b``; Arabic, Chinese,
German, Spanish, French, Italian, Japanese, Polish and Portuguese use
``HumeAI/tada-3b-ml`` with the matching codec aligner. Non-English requests
need a reference clip with a transcript. Weights download once from the
pinned HuggingFace revisions on first use.

The bundled ``hume-tada`` code calls ``from_pretrained("HumeAI/tada-codec",
...)`` and ``AutoTokenizer.from_pretrained("meta-llama/Llama-3.2-1B")``; the
latter is gated — set ``HF_TOKEN`` with Llama 3.2 licence acceptance.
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
    CODEC_REPO_ID,
    LANGUAGE_NAMES,
    MAX_REF_SECONDS,
    ML_LANGUAGE_TO_ALIGNER,
    MODEL_1B_REPO_ID,
    MODEL_3B_ML_REPO_ID,
    PINNED_1B_SHA,
    PINNED_3B_ML_SHA,
    PINNED_CODEC_SHA,
    SAMPLE_RATE,
)

_state: dict = {
    "model": None,
    "model_kind": None,
    "encoders": {},
    "codec_snap": None,
    "allow_patterns": [],
}
_cache_lock = threading.Lock()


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
    if raw is None:
        return "en"
    s = str(raw).strip().lower().replace("_", "-")
    if not s or s in ("auto", "multi"):
        return "en"
    if s in ("zh-cn", "zh-tw", "zh-hans", "zh-hant", "mandarin"):
        return "zh"
    if "-" in s:
        s = s.split("-", 1)[0]
    code = LANGUAGE_NAMES.get(s, s)
    if code != "en" and code not in ML_LANGUAGE_TO_ALIGNER:
        raise ValueError(
            f"TADA does not support language {raw!r}; supported: en, "
            + ", ".join(sorted(ML_LANGUAGE_TO_ALIGNER))
        )
    return code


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


def _codec_snapshot(aligner_lang: str | None, stdout) -> Path:
    """Pinned ``HumeAI/tada-codec`` snapshot with encoder, decoder and the
    requested aligner."""
    local_dir = (os.environ.get("OMNIVOICE_TADA_CODEC_DIR") or "").strip()
    if local_dir and Path(local_dir).is_dir():
        return Path(local_dir)
    aligner = f"aligner-{aligner_lang}" if aligner_lang else "aligner"
    with _cache_lock:
        snap = _state["codec_snap"]
        patterns: list[str] = _state["allow_patterns"]
        missing = [p for p in ("encoder/*", "decoder/*", aligner + "/*") if p not in patterns]
        if snap is not None and not missing:
            return snap

        from huggingface_hub import snapshot_download

        wanted = patterns + missing
        _send(stdout, {"op": "progress", "stage": "downloading_codec", "percent": 0})
        new_snap = _with_heartbeat(stdout, "downloading_codec", lambda: snapshot_download(
            repo_id=CODEC_REPO_ID,
            revision=PINNED_CODEC_SHA,
            allow_patterns=wanted,
        ))
        _state["codec_snap"] = Path(new_snap)
        _state["allow_patterns"] = wanted
        _state["encoders"] = {
            k: v for k, v in _state["encoders"].items()
            if (k == aligner_lang)
        }
        return Path(new_snap)


def _model_snapshot(kind: str, stdout) -> Path:
    env_var = "OMNIVOICE_TADA_3B_ML_DIR" if kind == "3b-ml" else "OMNIVOICE_TADA_1B_DIR"
    local_dir = (os.environ.get(env_var) or "").strip()
    if local_dir and Path(local_dir).is_dir():
        return Path(local_dir)
    repo_id, revision = (
        (MODEL_3B_ML_REPO_ID, PINNED_3B_ML_SHA) if kind == "3b-ml"
        else (MODEL_1B_REPO_ID, PINNED_1B_SHA)
    )
    from huggingface_hub import snapshot_download

    _send(stdout, {"op": "progress", "stage": "downloading_weights", "percent": 0})
    return Path(_with_heartbeat(stdout, "downloading_weights", lambda: snapshot_download(
        repo_id=repo_id,
        revision=revision,
    )))


def _load_model(kind: str, stdout):
    if _state["model"] is not None and _state["model_kind"] == kind:
        return _state["model"]
    import gc

    import torch
    from tada.modules.tada import TadaForCausalLM

    # Free the other checkpoint first (1B <-> 3B-ml).
    if _state["model"] is not None:
        _state["model"] = None
        _state["model_kind"] = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 0})
    snap = _model_snapshot(kind, stdout)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" else torch.float32
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 60})
    model = TadaForCausalLM.from_pretrained(str(snap), torch_dtype=dtype)
    model = model.to(device).eval()
    _state["model"] = model
    _state["model_kind"] = kind
    _send(stdout, {"op": "progress", "stage": "loading_model", "percent": 100})
    return model


def _load_encoder(aligner_lang: str | None, stdout):
    key = aligner_lang or ""
    cached = _state["encoders"].get(key)
    if cached is not None:
        return cached
    from tada.modules.encoder import Encoder

    snap = _codec_snapshot(aligner_lang, stdout)
    _send(stdout, {"op": "progress", "stage": "loading_encoder", "percent": 0})
    encoder = Encoder.from_pretrained(
        str(snap), subfolder="encoder", language=aligner_lang,
    )
    device = "cuda" if __import__("torch").cuda.is_available() else "cpu"
    encoder = encoder.to(device).eval()
    _state["encoders"][key] = encoder
    return encoder


def _resolve_ref(msg: dict) -> tuple[str | None, str | None]:
    ref = msg.get("ref_audio") or msg.get("voice") or msg.get("preset_voice")
    ref_text = msg.get("ref_text")
    if isinstance(ref_text, str):
        ref_text = ref_text.strip() or None
    else:
        ref_text = None
    if isinstance(ref, str) and ref.strip():
        ref = ref.strip()
        if ref.lower() in ("default", "auto"):
            ref = None
        elif _URL_RE.match(ref):
            raise ValueError("ref_audio must be a local file path, not a URL")
        elif not Path(ref).is_file():
            raise ValueError(f"ref_audio file not found: {ref}")
    else:
        ref = None
    return ref, ref_text


def _read_ref_wav(path: str, max_seconds: int, import_soundfile):
    import numpy as np

    sf = import_soundfile
    data, sr = sf.read(path, dtype="float32", always_2d=True)
    mono = data.mean(axis=1).astype(np.float32)
    if sr != SAMPLE_RATE:
        # Linear resample is good enough for a prompt clip and avoids scipy.
        target_n = max(1, int(round(mono.shape[0] * SAMPLE_RATE / float(sr))))
        mono = np.interp(
            np.linspace(0.0, 1.0, target_n, endpoint=False),
            np.linspace(0.0, 1.0, mono.shape[0], endpoint=False),
            mono,
        ).astype(np.float32)
        sr = SAMPLE_RATE
    max_n = int(sr * max_seconds)
    if mono.shape[0] > max_n:
        mono = mono[:max_n]
    return mono, sr


def _handle_synthesize(msg: dict, stdout) -> None:
    text = msg.get("text")
    if not text or not isinstance(text, str):
        raise ValueError("synthesize: missing or non-string 'text'")
    language = _resolve_language(msg.get("language"))
    kind = "1b" if language == "en" else "3b-ml"
    aligner_lang = ML_LANGUAGE_TO_ALIGNER.get(language)
    ref, ref_text = _resolve_ref(msg)

    import numpy as np
    import soundfile as sf
    import torch
    import tada as _tada_pkg

    if ref is None:
        if language != "en":
            raise ValueError(
                "TADA non-English synthesis needs a reference audio clip and its "
                "transcript (ref_audio + ref_text). English can use the bundled "
                "default sample."
            )
        bundled = Path(_tada_pkg.__file__).resolve().parent / "samples" / "ljspeech.wav"
        if not bundled.is_file():
            raise ValueError(
                "TADA needs a reference audio clip: the bundled English sample is missing."
            )
        ref = str(bundled)
    elif language != "en" and not ref_text:
        raise ValueError(
            "TADA non-English synthesis needs the transcript of the reference clip "
            "(ref_text). Enter it next to the reference audio."
        )

    model = _load_model(kind, stdout)
    encoder = _load_encoder(aligner_lang, stdout)
    wav_np, sr = _read_ref_wav(ref, MAX_REF_SECONDS, sf)
    audio_tensor = torch.from_numpy(wav_np).unsqueeze(0).to(model.device)
    with torch.inference_mode():
        prompt = encoder(
            [audio_tensor],
            text=[ref_text] if ref_text else None,
            sample_rate=sr,
        )
        out = model.generate(prompt=prompt, text=text)
    audio_list = getattr(out, "audio", None)
    if not audio_list:
        raise RuntimeError("TADA produced no audio for this text")
    wav = audio_list[0]
    if hasattr(wav, "detach"):
        arr = wav.detach().cpu().to(torch.float32).numpy()
    else:
        arr = np.asarray(wav, dtype=np.float32)
    arr = np.asarray(arr, dtype=np.float32).reshape(-1)
    if arr.size == 0:
        raise RuntimeError("TADA produced no audio for this text")
    np.clip(arr, -1.0, 1.0, out=arr)
    pcm_b64 = base64.b64encode(arr.astype("<f4").tobytes()).decode("ascii")
    _send(stdout, {
        "op": "audio",
        "audio_pcm_b64": pcm_b64,
        "sample_rate": SAMPLE_RATE,
        "n_samples": int(arr.shape[0]),
        "audio_format": "f32le",
    })


def _selftest() -> int:
    class _Null:
        def write(self, _b):
            pass

        def flush(self):
            pass

    try:
        _handle_synthesize({"text": "Hello from TADA."}, _Null())
        print("selftest: ok sr=", SAMPLE_RATE)
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"selftest: failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exc()
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="HumeAI TADA sidecar")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return _selftest()

    stdin = sys.stdin.buffer
    _frame_fd = os.dup(1)
    os.dup2(2, 1)
    stdout = os.fdopen(_frame_fd, "wb")

    _send(stdout, {"op": "ready", "engine": "tada", "sample_rate": SAMPLE_RATE})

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
