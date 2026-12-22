"""Avatar video endpoints: one photo + text/audio -> lip-synced talking-head MP4.

The engine is installed on demand and picks its runtime from the machine's
hardware (Core ML on Apple Silicon, CUDA on NVIDIA, DirectML on Windows GPUs,
PyTorch CPU elsewhere). See ``services.avatar_studio`` for the details.
"""
from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from api.dependencies import require_admin
from core.upload_copy import copy_upload
from services import avatar_studio

logger = logging.getLogger("omnivoice.api.avatar")

router = APIRouter(prefix="/avatar", tags=["avatar"])

_EMOTIONS = {"happy", "sad", "angry", "surprised", "neutral"}
_GESTURES = {"auto"}


@router.get("/status")
def avatar_status():
    """Detected hardware plan, install state and available TTS engines."""
    return avatar_studio.status()


@router.post("/install", dependencies=[Depends(require_admin)])
def avatar_install():
    """Start (or report) the one-click engine install for this machine."""
    return {"install": avatar_studio.install_async(), "plan": avatar_studio.detect_plan()}


@router.post("/render", dependencies=[Depends(require_admin)])
async def avatar_render(
    photo: UploadFile = File(...),
    audio: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    engine: Optional[str] = Form(None),
    language: Optional[str] = Form(None),
    preset_voice: Optional[str] = Form(None),
    emotion: Optional[str] = Form(None),
    head_motion: Optional[float] = Form(None),
    gestures: Optional[str] = Form(None),
    seed: int = Form(1),
):
    """Queue one talking-head render from a photo plus text or an audio clip."""
    if not avatar_studio.status()["installed"]:
        raise HTTPException(status_code=409, detail="The avatar engine is not installed yet.")

    limits = avatar_studio.limits()
    try:
        photo_suffix = avatar_studio.validate_photo_name(photo.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    clean_text = (text or "").strip()
    if not audio and not clean_text:
        raise HTTPException(status_code=400, detail="Give a narration text or an audio clip.")
    if clean_text and len(clean_text) > limits["text_chars"]:
        raise HTTPException(
            status_code=400,
            detail=f"Narration text is longer than {limits['text_chars']} characters. Shorten it or use an audio clip.",
        )
    if emotion and emotion not in _EMOTIONS:
        raise HTTPException(status_code=400, detail=f"Unknown emotion {emotion!r}.")
    if gestures and gestures not in _GESTURES:
        raise HTTPException(status_code=400, detail=f"Unsupported gestures value {gestures!r}.")
    if head_motion is not None and not (0.0 <= head_motion <= 3.0):
        raise HTTPException(status_code=400, detail="head_motion must be between 0 and 3.")
    if seed < 0 or seed > 2_147_483_647:
        raise HTTPException(status_code=400, detail="seed must be a non-negative integer.")

    audio_suffix: Optional[str] = None
    if audio is not None:
        try:
            audio_suffix = avatar_studio.validate_audio_name(audio.filename)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    job_id = uuid.uuid4().hex[:12]
    workdir = avatar_studio._jobs_dir() / job_id
    workdir.mkdir(parents=True, exist_ok=True)

    try:
        photo_path = workdir / ("photo" + photo_suffix)
        with photo_path.open("wb") as handle:
            await copy_upload(photo, handle)
        if photo_path.stat().st_size > limits["photo_bytes"]:
            raise HTTPException(status_code=413, detail="Photo is larger than 25 MB.")
        if photo_path.stat().st_size == 0:
            raise HTTPException(status_code=400, detail="Photo file is empty.")

        audio_path: Optional[Path] = None
        if audio is not None and audio_suffix is not None:
            audio_path = workdir / ("narration_in" + audio_suffix)
            with audio_path.open("wb") as handle:
                await copy_upload(audio, handle)
            if audio_path.stat().st_size > limits["audio_bytes"]:
                raise HTTPException(status_code=413, detail="Audio is larger than 100 MB.")
            if audio_path.stat().st_size == 0:
                raise HTTPException(status_code=400, detail="Audio file is empty.")
    except Exception:
        # Do not leave an empty job folder behind for a rejected upload.
        import shutil

        shutil.rmtree(workdir, ignore_errors=True)
        raise

    job = avatar_studio.start_render_job(
        photo_path=photo_path,
        audio_path=audio_path,
        text=clean_text or None,
        engine=(engine or "").strip() or None,
        language=(language or "").strip() or None,
        preset_voice=(preset_voice or "").strip() or None,
        emotion=emotion or None,
        head_motion=head_motion,
        gestures=gestures or None,
        seed=seed,
        job_id=job_id,
    )
    return job


@router.get("/jobs/{job_id}")
def avatar_job(job_id: str):
    job = avatar_studio.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Avatar job not found.")
    return job


@router.get("/jobs/{job_id}/video")
def avatar_job_video(job_id: str):
    path = avatar_studio.job_video_path(job_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Avatar video is not ready.")
    return FileResponse(path, media_type="video/mp4", filename="avatar.mp4")
