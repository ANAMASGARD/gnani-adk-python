"""Timbre streaming speech for ADK's native cascade."""

import asyncio
import re
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import aclosing
from typing import Literal, cast

from gnani.tts import (
    AudioConfig,
    GnaniTTSClient,
    GnaniTTSRealtimeClient,
    TTSAudioChunkEvent,
    TTSCompletedEvent,
    TTSStreamEvent,
)
from google.adk.live import AgentSpokenOutput, AudioChunk, EgressEvent, LiveEgress
from google.genai import types

TimbreModel = Literal["timbre-v2.5", "timbre-v3.0"]
_BOUNDARY = re.compile(
    r"[!?।॥]+|(?<!\b[A-Z])(?<!\bMr)(?<!\bMs)(?<!\bDr)(?<!\bMrs)\.(?=\s)|\n+"
)


async def _phrases(text: AsyncIterator[str]) -> AsyncIterator[str]:
    buffer = ""
    async for delta in text:
        buffer += delta
        while buffer:
            match = _BOUNDARY.search(buffer, 0, 240)
            if match:
                cut = match.end()
            elif len(buffer) >= 240:
                cut = buffer.rfind(" ", 0, 240) + 1 or 240
            else:
                break
            yield buffer[:cut]
            buffer = buffer[cut:]
    if buffer:
        yield buffer


class GnaniTTS(LiveEgress):
    def __init__(
        self,
        *,
        model: TimbreModel = "timbre-v3.0",
        voice: str | None = None,
        language: str | None = None,
        api_key: str | None = None,
        base_url: str = "https://api.vachana.ai",
        timeout: float = 60,
    ) -> None:
        if model not in ("timbre-v2.5", "timbre-v3.0") or timeout <= 0:
            raise ValueError("Unknown Timbre model or nonpositive timeout")
        self.model = model
        self.voice = (
            voice
            if voice is not None
            else ("Arko" if model == "timbre-v3.0" else "Kaveri")
        )
        if self.voice not in GnaniTTSClient.supported_voices(model):
            raise ValueError(f"Unknown voice for {model}")
        self.language = language
        self._api_key = api_key
        self._base_url = base_url
        self.timeout = timeout

    async def __call__(
        self, text: AsyncIterator[str], *, cancel: asyncio.Event
    ) -> AsyncGenerator[EgressEvent, None]:
        if cancel.is_set():
            return
        stop = asyncio.create_task(cancel.wait())
        try:
            async with aclosing(self._speak(text)) as events:
                while not cancel.is_set():
                    next_event = asyncio.ensure_future(anext(events))
                    try:
                        done, _ = await asyncio.wait(
                            (stop, next_event), return_when=asyncio.FIRST_COMPLETED
                        )
                        if stop in done:
                            return
                        try:
                            event = next_event.result()
                        except StopAsyncIteration:
                            return
                    finally:
                        next_event.cancel()
                        await asyncio.gather(next_event, return_exceptions=True)
                    yield event
        finally:
            stop.cancel()
            await asyncio.gather(stop, return_exceptions=True)

    async def _speak(
        self, text: AsyncIterator[str]
    ) -> AsyncGenerator[EgressEvent, None]:
        client = GnaniTTSRealtimeClient(self._api_key, base_url=self._base_url)
        async for phrase in _phrases(text):
            if not phrase.strip():
                continue
            stream = client.synthesize_events(
                phrase.strip(),
                self.voice,
                model=self.model,
                language=self.language,
                audio_config=AudioConfig(sample_rate=24000, container="raw"),
            )
            complete = False
            delivered = False
            async with aclosing(cast(AsyncGenerator[TTSStreamEvent, None], stream)):
                while True:
                    try:
                        event = await asyncio.wait_for(anext(stream), self.timeout)
                    except StopAsyncIteration:
                        break
                    if isinstance(event, TTSAudioChunkEvent) and event.data:
                        delivered = True
                        yield AudioChunk(
                            blob=types.Blob(
                                data=event.data, mime_type="audio/pcm;rate=24000"
                            )
                        )
                    elif isinstance(event, TTSCompletedEvent):
                        complete = True
            if not complete or not delivered:
                raise RuntimeError(
                    "Timbre stream ended without a complete audio response"
                )
            yield AgentSpokenOutput(text=phrase)
