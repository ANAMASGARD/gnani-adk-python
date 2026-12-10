"""Recorded-speech tools scoped to an application-selected ADK artifact."""

import asyncio
from pathlib import PurePosixPath

from gnani.stt import AsyncGnaniSTTBatchClient
from gnani.tts import GnaniTTSClient
from google.adk.tools import FunctionTool, ToolContext
from google.genai import types

from .prisma import PrismaModel, transcribe
from .tts import TimbreModel


def transcription_tool(
    artifact: str,
    *,
    model: PrismaModel = "prisma-v3.0",
    language_code: str = "en-IN",
    batch: bool = False,
) -> FunctionTool:
    async def transcribe_audio(tool_context: ToolContext) -> dict[str, str]:
        """Transcribe the audio attached to this session."""
        part = await tool_context.load_artifact(filename=artifact)
        blob = part.inline_data if part else None
        if not blob or not (blob.mime_type or "").startswith("audio/") or not blob.data:
            raise ValueError("Expected an audio artifact")
        filename = PurePosixPath(artifact).name
        if batch:
            job = await AsyncGnaniSTTBatchClient().create_job(
                [(filename, blob.data)], language_code=language_code, model=model
            )
            return {"job_id": job.id}
        result = await transcribe(
            blob.data, filename=filename, language_code=language_code, model=model
        )
        return {"text": str(result.get("transcript") or result.get("text") or "")}

    return FunctionTool(transcribe_audio)


def synthesis_tool(
    artifact: str,
    *,
    model: TimbreModel = "timbre-v3.0",
    voice: str = "Arko",
) -> FunctionTool:
    async def synthesize_audio(
        text: str, tool_context: ToolContext
    ) -> dict[str, str | int]:
        """Speak the supplied text and save the recording in this session."""
        if not text.strip() or len(text) > 2048:
            raise ValueError("Supply 1 to 2048 characters of text")
        audio = await asyncio.to_thread(
            GnaniTTSClient().synthesize, text, voice, model=model
        )
        version = await tool_context.save_artifact(
            filename=artifact,
            artifact=types.Part.from_bytes(data=audio, mime_type="audio/wav"),
        )
        return {"artifact": artifact, "version": version}

    return FunctionTool(synthesize_audio)
