"""Avatar video studio: one photo + narration -> a lip-synced talking-head MP4.

The lip-sync stack (Ampixa talkinghead, Apache-2.0) runs in its own virtual
environment under ``DATA_DIR/engines/avatar`` because the main app venv has
none of its dependencies. The runtime is chosen per machine so every PC gets
the fastest path it can actually run:

  * Apple Silicon (macOS arm64)       -> Core ML renderer (real time)
  * NVIDIA GPU                        -> PyTorch CUDA (TensorRT when present)
  * Windows with a GPU (DirectX 12)   -> ONNX Runtime DirectML (AMD / Intel)
  * anything else                     -> PyTorch on CPU (offline, slow)

A render is: optional TTS narration -> sidecar process -> MP4. The sidecar
prints one ``AVATAR_RESULT {json}`` line that this module turns into job
state; the heavy work never runs inside the API process.
"""
from __future__ import annotations

import atexit
import json
import logging
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from engines.avatar.sidecar import RESULT_PREFIX as _RESULT_PREFIX

logger = logging.getLogger("omnivoice.avatar")

#: Reviewed upstream revision (github.com/Ampixa/talkinghead). Pinned so an
#: install is reproducible; update deliberately after testing.
AVATAR_REVISION = "7200e67e3522fb4875bd64d3024d58872ad36445"
AVATAR_REPO = "https://github.com/Ampixa/talkinghead.git"
_PACKAGE = f"ampixa-talkinghead @ git+{AVATAR_REPO}@{AVATAR_REVISION}"
_PACKAGE_TORCH = f"ampixa-talkinghead[torch] @ git+{AVATAR_REPO}@{AVATAR_REVISION}"
#: DirectML ONNX Runtime wheel the upstream project qualified for Windows.
DIRECTML_VERSION = "onnxruntime-directml==1.24.4"

VARIANTS = ("coreml", "cuda", "directml", "cpu")
_RENDERER_FOR_VARIANT = {
    "coreml": "auto",
    "cuda": "auto",
    "directml": "onnx-directml",
    "cpu": "auto",
}
_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
_AUDIO_SUFFIXES = {".wav", ".mp3", ".m4a", ".flac", ".ogg"}
_JOB_ID_RE = re.compile(r"^[a-f0-9]{12}$")

_MAX_PHOTO_BYTES = 25 * 1024 * 1024
_MAX_AUDIO_BYTES = 100 * 1024 * 1024
_MAX_TEXT_CHARS = 4000

# Re-entrant: install_async() and status() read state through _public_state()
# while holding this lock.
_install_lock = threading.RLock()
_install_thread: Optional[threading.Thread] = None
_install_state: dict[str, Any] = {"status": "idle", "stage": None, "message": None, "log": []}

_jobs_lock = threading.Lock()
_jobs: dict[str, dict[str, Any]] = {}
_render_lock = threading.Lock()

# Hardware does not change while the backend runs; GPU detection spawns helper
# processes, so probe it once.
_plan_cache: dict[str, Any] = {}

# list_backends() probes every engine (one of them waits up to 2 s on a local
# HTTP server), so the Avatar page keeps its own short-lived copy.
_TTS_CACHE_TTL_S = 30.0
_tts_cache_lock = threading.Lock()
_tts_cache: dict[str, Any] = {"at": 0.0, "rows": []}


# ── paths & plan ──────────────────────────────────────────────────────────

def _data_dir() -> Path:
    from core.config import DATA_DIR, get_engines_dir

    return Path(get_engines_dir(DATA_DIR)) / "avatar"


def _jobs_dir() -> Path:
    from core.config import DATA_DIR

    return Path(DATA_DIR) / "avatar" / "jobs"


def _venv_dir() -> Path:
    return _data_dir() / "venv"


def _venv_python() -> Path:
    venv = _venv_dir()
    return venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def _marker_path() -> Path:
    return _data_dir() / "installed.json"


def _sidecar_script() -> Path:
    return Path(__file__).resolve().parents[1] / "engines" / "avatar" / "sidecar.py"


def _host_gpus() -> list[dict[str, Any]]:
    try:
        from core.gpu_inventory import detect_host_gpus

        return [
            {
                "vendor": str(g.vendor),
                "name": str(g.name or ""),
                "vram_gb": round(float(g.vram_gb or 0.0), 1),
                "discrete": bool(getattr(g, "discrete", False)),
            }
            for g in detect_host_gpus()
        ]
    except Exception:  # noqa: BLE001 - detection is advisory
        return []


def detect_plan() -> dict[str, Any]:
    """Pick the fastest renderer this machine can run (never raises)."""
    forced = (os.environ.get("OMNIVOICE_AVATAR_VARIANT") or "auto").strip().lower()
    forced = forced if forced in VARIANTS else None
    cached = _plan_cache.get("plan")
    if cached is not None and _plan_cache.get("forced") == forced:
        return dict(cached)
    gpus = _host_gpus()
    machine = platform.machine()
    nvidia = next((g for g in gpus if g["vendor"] == "nvidia"), None)
    primary = nvidia or next((g for g in gpus if g["discrete"]), None) or (gpus[0] if gpus else None)

    if sys.platform == "darwin" and machine.lower() in {"arm64", "aarch64"}:
        variant = "coreml"
    elif nvidia is not None:
        variant = "cuda"
    elif sys.platform == "win32" and gpus:
        variant = "directml"
    else:
        variant = "cpu"
    if forced in VARIANTS:
        variant = forced

    speed = {"coreml": "realtime", "cuda": "gpu", "directml": "gpu", "cpu": "slow"}[variant]
    plan = {
        "variant": variant,
        "renderer": _RENDERER_FOR_VARIANT[variant],
        "speed": speed,
        "os": sys.platform,
        "machine": machine,
        "gpu": primary,
        "gpus": gpus,
        "forced": forced,
    }
    _plan_cache.update(plan=plan, forced=forced)
    return dict(plan)


def _is_installed() -> bool:
    try:
        marker = _marker_path()
        if not marker.is_file() or not _venv_python().is_file():
            return False
        data = json.loads(marker.read_text(encoding="utf-8"))
        return data.get("revision") == AVATAR_REVISION
    except Exception:  # noqa: BLE001 - an unreadable marker means "not installed"
        return False


def _public_state() -> dict[str, Any]:
    with _install_lock:
        state = dict(_install_state)
        state["log"] = list(state.get("log") or [])
    return state


def status() -> dict[str, Any]:
    installed = _is_installed()
    return {
        "plan": detect_plan(),
        "installed": installed,
        "installing": bool(_install_thread and _install_thread.is_alive()),
        "install": _public_state(),
        "engines": list_tts_engines(),
    }


# ── installer ─────────────────────────────────────────────────────────────

def _set_install(*, status: str | None = None, stage: str | None = None, message: str | None = None) -> None:
    with _install_lock:
        if status is not None:
            _install_state["status"] = status
        if stage is not None:
            _install_state["stage"] = stage
        if message is not None:
            _install_state["message"] = message


def _append_log(text: str) -> None:
    lines = [line for line in (text or "").splitlines() if line.strip()]
    if not lines:
        return
    with _install_lock:
        log = list(_install_state.get("log") or [])
        log.extend(lines[-20:])
        _install_state["log"] = log[-60:]


def _run_cmd(cmd: list[str], *, stage: str, timeout: float) -> None:
    _set_install(stage=stage)
    logger.info("avatar install: %s", " ".join(cmd[:3]))
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout,
        check=False,
        env=env,
    )
    tail = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
    _append_log(tail)
    if proc.returncode != 0:
        last = "\n".join(tail.splitlines()[-6:]) if tail else f"exit code {proc.returncode}"
        raise RuntimeError(f"{stage} failed: {last}")


def _install_worker(variant: str) -> None:
    try:
        root = _data_dir()
        root.mkdir(parents=True, exist_ok=True)
        uv = shutil.which("uv")
        py = _venv_python()

        if not py.is_file():
            if uv:
                _run_cmd([uv, "venv", "--python", "3.11", str(_venv_dir())], stage="venv", timeout=300)
            else:
                _run_cmd([sys.executable, "-m", "venv", str(_venv_dir())], stage="venv", timeout=300)
        if not py.is_file():
            raise RuntimeError("venv Python was not created")

        def pip(args: list[str], stage: str, timeout: float = 3600.0) -> None:
            if uv:
                _run_cmd([uv, "pip", "install", "--python", str(py), *args], stage=stage, timeout=timeout)
            else:
                _run_cmd([str(py), "-m", "pip", "install", *args], stage=stage, timeout=timeout)

        if variant == "directml":
            pip([_PACKAGE, "coloredlogs", "sympy"], "packages")
            pip(["--no-deps", "--target", str(root / ".ort-directml"), DIRECTML_VERSION], "runtime")
        elif variant == "cuda":
            args = [_PACKAGE_TORCH]
            if uv:
                args += ["--torch-backend", "auto"]
            else:
                args += ["--extra-index-url", "https://download.pytorch.org/whl/cu128"]
            pip(args, "packages")
        elif variant == "cpu":
            args = [_PACKAGE_TORCH]
            if uv:
                args += ["--torch-backend", "cpu"]
            else:
                args += ["--extra-index-url", "https://download.pytorch.org/whl/cpu"]
            pip(args, "packages")
        else:  # coreml
            pip([_PACKAGE], "packages")

        free, _ = _probe_smoke(variant)
        root.mkdir(parents=True, exist_ok=True)
        _marker_path().write_text(
            json.dumps(
                {
                    "revision": AVATAR_REVISION,
                    "variant": variant,
                    "installed_at": _utc_now(),
                    "probe": free,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        _set_install(status="ready", stage="done", message=None)
    except Exception as exc:  # noqa: BLE001 - surfaced to the UI
        logger.warning("avatar install failed: %s", exc)
        _set_install(status="error", stage=None, message=str(exc))


def _renderer_env(variant: str) -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    env["PYTHONUNBUFFERED"] = "1"
    if variant == "directml":
        ort_dir = _data_dir() / ".ort-directml"
        if ort_dir.is_dir():
            env["PYTHONPATH"] = str(ort_dir) + (
                os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
            )
    return env


def _parse_result(stdout: str) -> dict[str, Any]:
    from engines.avatar.sidecar import RESULT_PREFIX

    found: Optional[dict[str, Any]] = None
    for line in (stdout or "").splitlines():
        line = line.strip()
        if line.startswith(RESULT_PREFIX):
            try:
                found = json.loads(line[len(RESULT_PREFIX):])
            except json.JSONDecodeError:
                continue
    return found or {}


def _probe_smoke(variant: str) -> tuple[dict[str, Any], int]:
    """Run the sidecar's renderer probe once so the install is known to work."""
    _set_install(stage="probe")
    cmd = [
        str(_venv_python()),
        str(_sidecar_script()),
        "--probe",
        "--renderer",
        _RENDERER_FOR_VARIANT[variant],
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=900,
        check=False,
        env=_renderer_env(variant),
    )
    parsed = _parse_result(proc.stdout)
    if proc.returncode != 0 or not parsed.get("ok"):
        tail = "\n".join(((proc.stdout or "") + "\n" + (proc.stderr or "")).splitlines()[-6:])
        raise RuntimeError(f"renderer probe failed: {parsed.get('error') or tail}")
    report = parsed.get("probe") or {}
    _append_log("probe: " + json.dumps(report, default=str))
    return report, proc.returncode


def install_async() -> dict[str, Any]:
    global _install_thread
    with _install_lock:
        if _is_installed():
            # Installing again would only re-download the same pinned build.
            if _install_state.get("status") != "ready":
                _install_state.update({"status": "ready", "stage": "done", "message": None})
            return _public_state()
        if _install_thread is not None and _install_thread.is_alive():
            return _public_state()
        _install_state.update({"status": "installing", "stage": "starting", "message": None, "log": []})
        _worker.reset()
        variant = detect_plan()["variant"]
        _install_thread = threading.Thread(
            target=_install_worker, args=(variant,), name="avatar-install", daemon=True
        )
        _install_thread.start()
    return _public_state()


# ── TTS narration ─────────────────────────────────────────────────────────

def list_tts_engines(*, force: bool = False) -> list[dict[str, Any]]:
    """Available TTS engines with the preset voices a narration can pick."""
    now = time.monotonic()
    with _tts_cache_lock:
        if not force and _tts_cache["rows"] and now - _tts_cache["at"] < _TTS_CACHE_TTL_S:
            return [dict(row) for row in _tts_cache["rows"]]
    try:
        from services.tts_backend import list_backends

        rows = []
        for backend in list_backends():
            if not backend.get("available"):
                continue
            rows.append(
                {
                    "id": backend.get("id"),
                    "display_name": backend.get("display_name") or backend.get("id"),
                    "preset_voices": list(backend.get("preset_voices") or []),
                    "default_voice": backend.get("default_voice"),
                }
            )
    except Exception:  # noqa: BLE001 - status must stay responsive
        logger.debug("avatar: could not list TTS engines", exc_info=True)
        with _tts_cache_lock:
            return [dict(row) for row in _tts_cache["rows"]]
    with _tts_cache_lock:
        _tts_cache.update(at=time.monotonic(), rows=rows)
    return [dict(row) for row in rows]


def synthesize_narration(
    text: str,
    out_wav: Path,
    *,
    engine: Optional[str] = None,
    language: Optional[str] = None,
    preset_voice: Optional[str] = None,
) -> dict[str, Any]:
    """Synthesize narration with the app's own TTS engines (no cloud keys needed)."""
    import numpy as np
    import soundfile as sf

    from services.pronunciation import prepare_speech_text
    from services.tts_backend import (
        active_backend_id,
        get_backend_class,
        get_engine_instance,
        preset_voices_of,
    )

    engine_id = (engine or active_backend_id() or "").strip()
    cls = get_backend_class(engine_id)
    instance = get_engine_instance(cls)

    spoken = prepare_speech_text(text, language, profile_id=None)
    kw: dict[str, Any] = {}
    if language:
        kw["language"] = language
    voices = preset_voices_of(cls)
    if preset_voice:
        if voices and preset_voice not in voices:
            raise ValueError(f"unknown preset voice {preset_voice!r} for {engine_id}")
        kw["voice"] = preset_voice

    wav = instance.generate(spoken, **kw)
    sample_rate = int(instance.sample_rate)
    if hasattr(wav, "detach"):
        wav = wav.detach().cpu().numpy()
    samples = np.asarray(wav, dtype=np.float32).reshape(-1)
    sf.write(str(out_wav), samples, sample_rate, subtype="PCM_16")
    duration = float(len(samples)) / float(sample_rate) if sample_rate else 0.0
    return {"engine": engine_id, "language": language, "voice": preset_voice, "sample_rate": sample_rate, "duration_s": round(duration, 2)}


# ── render worker (one long-lived sidecar process) ───────────────────────

class _WorkerDied(RuntimeError):
    pass


class _AvatarWorker:
    """Keep one sidecar process warm across renders.

    The engine loads its renderer once and registers a face once; doing that
    per job costs a few seconds every time. Requests are serialized by
    ``_render_lock``, so one process with a simple stdin/stdout protocol is
    enough. If the process dies or times out it is stopped and respawned.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen] = None
        self._variant: Optional[str] = None
        self._seq = 0

    def reset(self) -> None:
        with self._lock:
            self._stop_locked()

    def _stop_locked(self) -> None:
        proc, self._proc, self._variant = self._proc, None, None
        if proc is None:
            return
        try:
            if proc.poll() is None and proc.stdin is not None:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
            elif proc.poll() is None:
                proc.kill()
        except Exception:  # noqa: BLE001 - best-effort cleanup
            pass
        for stream in (proc.stdout, proc.stderr):
            try:
                if stream is not None:
                    stream.close()
            except Exception:  # noqa: BLE001
                pass

    def _start_locked(self, variant: str) -> None:
        self._stop_locked()
        log_path = _data_dir() / "worker.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "ab", buffering=0) as stderr_handle:
            proc = subprocess.Popen(
                [
                    str(_venv_python()),
                    str(_sidecar_script()),
                    "--serve",
                    "--renderer",
                    _RENDERER_FOR_VARIANT[variant],
                ],
                cwd=str(_data_dir()),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=stderr_handle,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                env=_renderer_env(variant),
            )
        self._proc = proc
        self._variant = variant
        logger.info("avatar worker started (variant=%s pid=%s)", variant, proc.pid)

    def request(self, payload: dict[str, Any], *, timeout: float) -> dict[str, Any]:
        variant = str(payload["variant"])
        with self._lock:
            last: Optional[Exception] = None
            for _attempt in (1, 2):
                try:
                    proc = self._proc
                    if proc is None or proc.poll() is not None or self._variant != variant:
                        self._start_locked(variant)
                    return self._send_locked(payload, timeout)
                except _WorkerDied as exc:
                    last = exc
                    logger.warning("avatar worker stopped (%s); restarting", exc)
                    self._stop_locked()
            raise RuntimeError(f"avatar worker stopped unexpectedly: {last}")

    def _send_locked(self, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
        proc = self._proc
        assert proc is not None and proc.stdin is not None and proc.stdout is not None
        self._seq += 1
        rid = self._seq
        body = {k: v for k, v in payload.items() if k != "variant"}
        body["id"] = rid
        timed_out = threading.Event()

        def _kill() -> None:
            timed_out.set()
            try:
                proc.kill()
            except Exception:  # noqa: BLE001
                pass

        timer = threading.Timer(timeout, _kill)
        timer.daemon = True
        timer.start()
        try:
            try:
                proc.stdin.write(json.dumps(body) + "\n")
                proc.stdin.flush()
            except (BrokenPipeError, OSError, ValueError) as exc:
                raise _WorkerDied(f"could not send request: {exc}") from exc
            while True:
                try:
                    line = proc.stdout.readline()
                except (OSError, ValueError) as exc:
                    if timed_out.is_set():
                        raise TimeoutError("render timed out") from exc
                    raise _WorkerDied(f"read failed: {exc}") from exc
                if not line:
                    if timed_out.is_set():
                        raise TimeoutError("render timed out")
                    raise _WorkerDied("worker exited")
                text = line.strip()
                if not text.startswith(_RESULT_PREFIX):
                    continue
                try:
                    message = json.loads(text[len(_RESULT_PREFIX):])
                except json.JSONDecodeError:
                    continue
                if message.get("id") == rid:
                    return message
        finally:
            timer.cancel()


_worker = _AvatarWorker()
atexit.register(_worker.reset)


# ── render jobs ───────────────────────────────────────────────────────────

def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _public_job(job: dict[str, Any]) -> dict[str, Any]:
    out = {k: v for k, v in job.items() if not k.startswith("_")}
    if out.get("status") == "done":
        out["video_url"] = f"/avatar/jobs/{job['id']}/video"
    return out


def get_job(job_id: str) -> Optional[dict[str, Any]]:
    if not _JOB_ID_RE.match(job_id or ""):
        return None
    with _jobs_lock:
        job = _jobs.get(job_id)
        return _public_job(job) if job else None


def job_video_path(job_id: str) -> Optional[Path]:
    if not _JOB_ID_RE.match(job_id or ""):
        return None
    with _jobs_lock:
        job = _jobs.get(job_id)
        if not job or job.get("status") != "done":
            return None
        path = job.get("_video")
    return Path(path) if path and Path(path).is_file() else None


def _update_job(job_id: str, **fields: Any) -> None:
    with _jobs_lock:
        job = _jobs.get(job_id)
        if job is not None:
            job.update(fields)
            job["updated_at"] = _utc_now()


def new_job_dir(prefix: str) -> tuple[str, Path]:
    job_id = uuid.uuid4().hex[:12]
    path = _jobs_dir() / f"{prefix}-{job_id}"
    path.mkdir(parents=True, exist_ok=True)
    return job_id, path


def start_render_job(
    *,
    photo_path: Path,
    audio_path: Optional[Path],
    text: Optional[str],
    engine: Optional[str],
    language: Optional[str],
    preset_voice: Optional[str],
    emotion: Optional[str],
    head_motion: Optional[float],
    gestures: Optional[str],
    seed: int,
    job_id: Optional[str] = None,
) -> dict[str, Any]:
    """Queue a render; text narration is synthesized first inside the worker."""
    job_id = job_id or uuid.uuid4().hex[:12]
    workdir = _jobs_dir() / job_id
    workdir.mkdir(parents=True, exist_ok=True)
    job: dict[str, Any] = {
        "id": job_id,
        "status": "queued",
        "stage": "queued",
        "created_at": _utc_now(),
        "updated_at": _utc_now(),
        "error": None,
        "result": None,
        "narration": None,
        "_photo": str(photo_path),
        "_audio": str(audio_path) if audio_path else None,
        "_workdir": str(workdir),
        "_options": {
            "text": text,
            "engine": engine,
            "language": language,
            "preset_voice": preset_voice,
            "emotion": emotion,
            "head_motion": head_motion,
            "gestures": gestures,
            "seed": seed,
        },
    }
    with _jobs_lock:
        _jobs[job_id] = job
    threading.Thread(target=_render_worker, args=(job_id,), name="avatar-render", daemon=True).start()
    return _public_job(job)


def _render_worker(job_id: str) -> None:
    with _jobs_lock:
        job = _jobs.get(job_id)
    if job is None:
        return
    workdir = Path(job["_workdir"])
    opts = job["_options"]
    variant = detect_plan()["variant"]
    t_start = time.perf_counter()
    try:
        with _render_lock:
            if not _is_installed():
                raise RuntimeError("avatar engine is not installed")
            audio = job.get("_audio")
            if not audio:
                text = (opts.get("text") or "").strip()
                if not text:
                    raise RuntimeError("no narration: give text or an audio clip")
                _update_job(job_id, status="rendering", stage="narration")
                narration_wav = workdir / "narration.wav"
                info = synthesize_narration(
                    text,
                    narration_wav,
                    engine=opts.get("engine"),
                    language=opts.get("language"),
                    preset_voice=opts.get("preset_voice"),
                )
                audio = str(narration_wav)
                _update_job(job_id, narration=info)

            out_mp4 = workdir / "avatar.mp4"
            payload: dict[str, Any] = {
                "variant": variant,
                "photo": str(job["_photo"]),
                "audio": str(audio),
                "out": str(out_mp4),
                "seed": int(opts.get("seed") or 1),
            }
            if opts.get("emotion"):
                payload["emotion"] = str(opts["emotion"])
            if opts.get("head_motion") is not None:
                payload["head_motion"] = float(opts["head_motion"])
            if opts.get("gestures"):
                payload["gestures"] = str(opts["gestures"])

            _update_job(job_id, status="rendering", stage="rendering")
            timeout = float(os.environ.get("OMNIVOICE_AVATAR_TIMEOUT_S", "7200"))
            parsed = _worker.request(payload, timeout=timeout)
            if not parsed.get("ok") or not out_mp4.is_file():
                raise RuntimeError(parsed.get("error") or "avatar renderer returned no video")
            stats = dict(parsed.get("stats") or {})
            result = {
                "backend": stats.get("backend") or variant,
                "ms_per_frame": stats.get("ms_per_frame"),
                "frames": stats.get("frames"),
                "seconds": stats.get("seconds"),
                "total_s": round(time.perf_counter() - t_start, 2),
                "stats": stats,
            }
            _update_job(job_id, status="done", stage="done", result=result, _video=str(out_mp4))
    except TimeoutError:
        _update_job(job_id, status="error", stage=None, error="render timed out")
    except Exception as exc:  # noqa: BLE001 - a failed render is job state
        logger.warning("avatar render %s failed: %s", job_id, exc)
        _update_job(job_id, status="error", stage=None, error=str(exc))


# ── upload helpers (used by the router) ───────────────────────────────────

def validate_photo_name(filename: str | None) -> str:
    suffix = Path(filename or "").suffix.lower()
    if suffix not in _IMAGE_SUFFIXES:
        raise ValueError("photo must be a JPG, PNG or WebP image")
    return suffix


def validate_audio_name(filename: str | None) -> str:
    suffix = Path(filename or "").suffix.lower()
    if suffix not in _AUDIO_SUFFIXES:
        raise ValueError("audio must be a WAV, MP3, M4A, FLAC or OGG file")
    return suffix


def limits() -> dict[str, int]:
    return {"photo_bytes": _MAX_PHOTO_BYTES, "audio_bytes": _MAX_AUDIO_BYTES, "text_chars": _MAX_TEXT_CHARS}
