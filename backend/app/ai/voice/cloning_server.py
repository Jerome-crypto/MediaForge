"""Chatterbox / OpenAI-compatible standalone Zero-Shot Voice Cloning Server.

Exposes /v1/audio/speech (multipart and json) and /health.
Can be run via:
    python -m app.ai.voice.cloning_server --port 8004
"""
from __future__ import annotations

import argparse
from typing import Annotated, Optional

import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.ai.voice.cloning_engine import synthesize_cloned_voice
from app.ai.voice.providers.edge_tts import EdgeTTSProvider

app = FastAPI(
    title="MediaForge Voice Cloning Server",
    description="Zero-shot Voice Cloning API (OpenAI and Chatterbox compatible)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SpeechJsonRequest(BaseModel):
    input: str
    voice: Optional[str] = "default"
    model: Optional[str] = "chatterbox"
    response_format: Optional[str] = "wav"


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "mediaforge-voice-cloning",
        "engine": "native-zero-shot-cloning",
        "rubberband_dsp": True,
    }


@app.post("/v1/audio/speech")
async def create_speech(
    request: Request,
    # Form fields (multipart)
    input: Annotated[Optional[str], Form()] = None,
    model: Annotated[Optional[str], Form()] = "chatterbox",
    voice: Annotated[Optional[str], Form()] = "default",
    response_format: Annotated[Optional[str], Form()] = "wav",
    voice_sample: Annotated[Optional[UploadFile], File()] = None,
):
    content_type = request.headers.get("content-type", "")

    # 1. Handle JSON body
    if "application/json" in content_type:
        try:
            body = await request.json()
            text = body.get("input", "")
            voice_id = body.get("voice", "default")
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON body")

        if not text:
            raise HTTPException(status_code=400, detail="'input' text is required")

        # Standard neural synthesis
        provider = EdgeTTSProvider()
        target_voice = voice_id if voice_id and voice_id != "default" else "en-US-GuyNeural"
        audio = await provider.synthesize(text, target_voice)
        return Response(content=audio.data, media_type="audio/wav")

    # 2. Handle Multipart Form body (Zero-Shot Voice Cloning)
    text = input or ""
    if not text:
        form = await request.form()
        text = str(form.get("input", ""))

    if not text:
        raise HTTPException(status_code=400, detail="'input' text is required")

    sample_bytes = None
    if voice_sample is not None:
        sample_bytes = await voice_sample.read()
    else:
        form = await request.form()
        uploaded = form.get("voice_sample")
        if isinstance(uploaded, UploadFile):
            sample_bytes = await uploaded.read()

    if sample_bytes and len(sample_bytes) > 0:
        # Perform Zero-Shot Voice Cloning
        wav_bytes = await synthesize_cloned_voice(text=text, sample_bytes=sample_bytes)
        return Response(content=wav_bytes, media_type="audio/wav")

    # Standard fallback synthesis
    provider = EdgeTTSProvider()
    target_voice = voice if voice and voice != "default" else "en-US-GuyNeural"
    audio = await provider.synthesize(text, target_voice)
    return Response(content=audio.data, media_type="audio/wav")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MediaForge Voice Cloning Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host interface")
    parser.add_argument("--port", type=int, default=8004, help="Port to listen on")
    args = parser.parse_args()

    uvicorn.run("app.ai.voice.cloning_server:app", host=args.host, port=args.port, reload=False)
