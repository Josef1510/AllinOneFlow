"""Avatar sidecar: one photo + one speech WAV -> a talking-head MP4.

Runs inside the avatar engine's own virtual environment (the main app venv has
no lip-sync stack). Prints one line ``AVATAR_RESULT {json}`` for the caller;
all other lines belong to the engine's own log output.

Two modes:

* one-shot: ``--photo ... --audio ... --out ...`` (also ``--probe``)
* worker (``--serve``): reads one JSON request per line on stdin and answers
  with one ``AVATAR_RESULT`` line per request. The renderer and the registered
  face stay loaded between requests, so a second render with the same photo
  skips the Python import, the face registration and the model load.

Exit code 0 with ``{"ok": true, ...}`` on success, 1 with
``{"ok": false, "error": ...}`` on failure.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
import time
import traceback
from pathlib import Path

RESULT_PREFIX = "AVATAR_RESULT "
#: How many registered faces the worker keeps in memory.
_MAX_CACHED_AVATARS = 2


def _emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def _photo_key(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _friendly_error(exc: Exception) -> str:
    """Turn a few engine messages into plain advice for the UI."""
    text = f"{type(exc).__name__}: {exc}"
    low = text.lower()
    if "can not handle the given uri" in low or "can not read" in low or "cannot read" in low:
        return "Could not read the photo file. Use a JPG, PNG or WebP image that opens in a photo viewer."
    return text


def _speak(avatar, req: dict) -> dict:
    out = avatar.speak(
        req["audio"],
        req["out"],
        emotion=req.get("emotion") or None,
        head_motion=req.get("head_motion"),
        gestures=req.get("gestures") or None,
        seed=int(req.get("seed", 1)),
    )
    return {"output": str(out), "stats": dict(getattr(avatar, "last_stats", {}) or {})}


def _serve(default_renderer: str = "auto") -> int:
    try:
        from ampixa_talkinghead import Avatar
    except Exception as exc:  # noqa: BLE001 - report the import failure to the caller
        traceback.print_exc()
        _emit({"ok": False, "error": f"import failed: {type(exc).__name__}: {exc}"})
        return 1

    avatars: "collections.OrderedDict[str, object]" = collections.OrderedDict()
    # Tell the caller the worker is ready to take requests.
    _emit({"ready": True})
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        rid = None
        t0 = time.perf_counter()
        try:
            req = json.loads(line)
            rid = req.get("id")
            if not (req.get("photo") and req.get("audio") and req.get("out")):
                raise ValueError("photo, audio and out are required")
            key = _photo_key(req["photo"])
            avatar = avatars.get(key)
            reused = avatar is not None
            if avatar is None:
                avatar = Avatar(req["photo"], renderer=req.get("renderer") or default_renderer)
                avatars[key] = avatar
                while len(avatars) > _MAX_CACHED_AVATARS:
                    avatars.popitem(last=False)
            else:
                avatars.move_to_end(key)
            payload = _speak(avatar, req)
            payload["stats"] = {**payload["stats"], "reused_avatar": reused, "worker_total_s": round(time.perf_counter() - t0, 2)}
            _emit({"id": rid, "ok": True, **payload})
        except Exception as exc:  # noqa: BLE001 - a render failure is data, not a crash
            traceback.print_exc()
            _emit({"id": rid, "ok": False, "error": _friendly_error(exc)})
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render a talking-head avatar video.")
    parser.add_argument("--photo", help="Frontal portrait photo (mouth closed).")
    parser.add_argument("--audio", help="Speech WAV/MP3/M4A that drives the lips.")
    parser.add_argument("--out", help="Output MP4 path.")
    parser.add_argument("--renderer", default="auto", help="auto | onnx-directml | onnx-cpu | full | realtime")
    parser.add_argument("--emotion", default=None)
    parser.add_argument("--head-motion", type=float, default=None)
    parser.add_argument("--gestures", default=None)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--probe", action="store_true", help="Time the renderer only; no inputs needed.")
    parser.add_argument("--serve", action="store_true", help="Stay alive and read JSON requests on stdin.")
    args = parser.parse_args(argv)

    if args.serve:
        return _serve(args.renderer)

    try:
        from ampixa_talkinghead import Avatar
    except Exception as exc:  # noqa: BLE001 - report the import failure to the caller
        traceback.print_exc()
        _emit({"ok": False, "error": f"import failed: {type(exc).__name__}: {exc}"})
        return 1

    if args.probe:
        try:
            from ampixa_talkinghead import device_report

            report = device_report(renderer=args.renderer)
            _emit({"ok": True, "probe": report})
            return 0
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            _emit({"ok": False, "error": f"probe failed: {type(exc).__name__}: {exc}"})
            return 1

    if not (args.photo and args.audio and args.out):
        _emit({"ok": False, "error": "photo, audio and out are required"})
        return 2

    try:
        avatar = Avatar(args.photo, renderer=args.renderer)
        payload = _speak(
            avatar,
            {
                "audio": args.audio,
                "out": args.out,
                "emotion": args.emotion,
                "head_motion": args.head_motion,
                "gestures": args.gestures,
                "seed": args.seed,
            },
        )
        _emit({"ok": True, **payload})
        return 0
    except Exception as exc:  # noqa: BLE001 - a render failure is data, not a crash
        traceback.print_exc()
        _emit({"ok": False, "error": _friendly_error(exc)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
