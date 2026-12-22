"""POST /speak — one-call REST speech for agents that do not speak MCP.

Ported from Voicebox (https://github.com/jamiepine/voicebox, MIT) —
``backend/routes/speak.py``. Shell scripts, ACP/A2A agents or any tool that
can POST JSON can call this endpoint to speak text in a saved voice profile,
with the same per-client voice bindings as the MCP tools
(``X-OmniVoice-Client-Id``; Settings -> MCP).

Markdown in ``text`` is reduced to plain speakable text first
(``services.speakable.to_speakable``), so headings, code fences, links and
emphasis markers are not read out literally. The reply is the rendered audio
itself — WAV by default, or MP3/Ogg (Opus) with ``format`` — carrying the
same ``X-Audio-Id`` / ``X-Gen-Time`` / ``X-Audio-Duration`` headers that
``POST /generate`` sends. The take also lands in history like any other
render.
"""
from __future__ import annotations

import logging
import re
from typing import Literal, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field

from api.dependencies import require_consumer

logger = logging.getLogger("omnivoice.speak")

router = APIRouter()

_SAFE_AUDIO_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_MEDIA_TYPES = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "ogg": "audio/ogg",
    "opus": "audio/ogg",
}
_FORWARD_REQUEST_HEADERS = ("origin", "referer", "x-requested-with")
_SPEAK_TIMEOUT_S = 600.0


class SpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Text to speak; markdown is removed first.")
    language: Optional[str] = Field(
        None, description='ISO language code or "Auto". Omit to use the voice profile language.'
    )
    profile_id: Optional[str] = Field(
        None, description="Saved voice profile id. Omit to use this client's bound voice."
    )
    engine: Optional[str] = Field(
        None, description="TTS engine id. Omit to use the bound engine or the active engine."
    )
    instruct: Optional[str] = Field(
        None, description="Style / delivery instruction for engines that support it."
    )
    speed: Optional[float] = Field(None, description="Speech speed multiplier, e.g. 1.25.")
    format: Literal["wav", "mp3", "ogg", "opus"] = Field(
        "wav", description="Audio format of the reply: wav (default), mp3, ogg or opus."
    )


def _relay_error(response: httpx.Response) -> HTTPException:
    """Turn a failed inner /generate (or encoded-audio) reply into an HTTP error."""
    detail = None
    try:
        payload = response.json()
        if isinstance(payload, dict) and "detail" in payload:
            detail = payload["detail"]
    except Exception:
        pass
    if detail is None:
        detail = f"Generation failed (HTTP {response.status_code})."
    status = response.status_code if 400 <= response.status_code < 600 else 502
    return HTTPException(status_code=status, detail=detail)


@router.post("/speak", dependencies=[Depends(require_consumer)])
async def speak(body: SpeakRequest, request: Request):
    """Speak ``text`` in a saved voice and return the audio bytes.

    Voice pick order: ``profile_id`` in the body, then the voice profile bound
    to ``X-OmniVoice-Client-Id``, then the app default. Errors mirror
    ``POST /generate`` (400 for input the engine rejects, 422 for an invalid
    field, 404 when the named profile does not exist).
    """
    from mcp_server import (
        _DELEGATED_CALLER_HEADER,
        _http_backend_headers,
        _http_backend_params,
    )
    from core.auth import DELEGATED_CONSUMER_HEADER
    from services import mcp_bindings
    from services.speakable import to_speakable

    text = to_speakable(body.text)
    if not text:
        raise HTTPException(
            status_code=400,
            detail="Nothing left to speak after removing markdown formatting.",
        )

    client_id = (request.headers.get("x-omnivoice-client-id") or "").strip() or None
    profile_id = body.profile_id
    bound_engine = None
    try:
        resolved = mcp_bindings.resolve_voice(client_id, profile_id)
        profile_id = resolved.get("profile_id")
        bound_engine = resolved.get("default_engine")
    except Exception:
        logger.debug("speak: voice binding lookup failed", exc_info=True)
    if client_id:
        mcp_bindings.touch_last_seen(client_id)

    form: dict[str, str] = {"text": text}
    if body.language:
        form["language"] = body.language
    if profile_id:
        form["profile_id"] = profile_id
    engine = body.engine or bound_engine
    if engine:
        form["engine"] = engine
    if body.instruct:
        form["instruct"] = body.instruct
    if body.speed is not None:
        form["speed"] = str(body.speed)

    # Re-enter the API in-process as the same caller: keep the real peer and
    # the caller's own credentials, never the server's operator key.
    from core.csrf import effective_scheme

    peer = request.client.host if request.client else "127.0.0.1"
    base = str(request.url.replace(
        scheme=effective_scheme(request), path="/", query="", fragment="",
    ))
    headers = _http_backend_headers(request, "http://127.0.0.1")
    headers.pop(DELEGATED_CONSUMER_HEADER, None)
    headers.pop(_DELEGATED_CALLER_HEADER, None)
    for name in _FORWARD_REQUEST_HEADERS:
        value = request.headers.get(name)
        if value:
            headers[name] = value
    params = _http_backend_params(request)

    transport = httpx.ASGITransport(app=request.app, client=(peer, 0))
    async with httpx.AsyncClient(
        transport=transport,
        base_url=base,
        timeout=httpx.Timeout(_SPEAK_TIMEOUT_S, connect=5.0),
        headers=headers,
        params=params,
    ) as client:
        resp = await client.post("/generate", data=form)
        if resp.status_code >= 400:
            raise _relay_error(resp)

        audio_id = resp.headers.get("x-audio-id", "")
        if body.format == "wav":
            payload = resp.content
        else:
            if not _SAFE_AUDIO_ID.fullmatch(audio_id):
                raise HTTPException(
                    status_code=502, detail="Backend returned an invalid audio id."
                )
            encoded = await client.get(f"/audio/{audio_id}.{body.format}")
            if encoded.status_code >= 400:
                raise _relay_error(encoded)
            payload = encoded.content

    out_headers = {
        name: value
        for name, value in resp.headers.items()
        if name.lower().startswith("x-")
    }
    return Response(
        content=payload,
        media_type=_MEDIA_TYPES[body.format],
        headers=out_headers,
    )
