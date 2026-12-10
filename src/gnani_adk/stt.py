"""Prisma audio ingress for ADK's native cascade."""

import asyncio
import json
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager

from google.adk.live import (
    IngressEvent,
    LiveIngress,
    UserSpeechStarted,
    UserTurnFinished,
)
from google.genai import types
from websockets.asyncio.client import ClientConnection, connect

from .prisma import PrismaModel, PrismaOptions, fields, resolve_api_key


class _PrismaConnect(connect):
    def process_redirect(self, exc: Exception) -> Exception:
        # The custom authentication header must stay on the configured origin.
        return exc


class GnaniSTT(LiveIngress):
    def __init__(
        self,
        *,
        model: PrismaModel = "prisma-v3.0",
        language_code: str = "en-IN",
        options: PrismaOptions | None = None,
        sample_rate: int = 16000,
        api_key: str | None = None,
        base_url: str = "https://api.vachana.ai",
        flush_timeout: float = 5.0,
    ) -> None:
        self._fields = fields(model, language_code, options)
        if sample_rate not in (8000, 16000, 44100, 48000) or flush_timeout <= 0:
            raise ValueError("Unsupported sample rate or nonpositive flush timeout")
        self.model = model
        self.language_code = language_code
        self.sample_rate = sample_rate
        self._api_key = api_key
        self._url = (
            base_url.rstrip("/")
            .replace("https://", "wss://", 1)
            .replace("http://", "ws://", 1)
            + "/stt/v3/stream"
        )
        self.flush_timeout = flush_timeout

    async def _send(
        self, socket: ClientConnection, audio: AsyncIterator[types.Blob]
    ) -> None:
        tail = bytearray()
        async for blob in audio:
            if not blob.data:
                continue
            mime, *params = (
                (blob.mime_type or "audio/pcm").lower().replace(" ", "").split(";")
            )
            fields = dict(p.split("=", 1) for p in params if "=" in p)
            if (
                mime != "audio/pcm"
                or int(fields.get("rate", self.sample_rate)) != self.sample_rate
                or fields.get("channels", "1") != "1"
                or len(blob.data) % 2
            ):
                raise ValueError(f"Expected mono PCM16 at {self.sample_rate} Hz")
            tail.extend(blob.data)
            end = len(tail) // 1024 * 1024
            for i in range(0, end, 1024):
                await socket.send(bytes(tail[i : i + 1024]))
            del tail[:end]
        if tail:
            await socket.send(bytes(tail).ljust(1024, b"\0"))
        await socket.send('{"type":"commit"}')

    @asynccontextmanager
    async def connect(self) -> AsyncIterator[ClientConnection]:
        """Open a session for applications that send manual commit or update_settings frames."""
        headers = {
            **self._fields,
            "x-api-key-id": resolve_api_key(self._api_key),
            "x-sample-rate": str(self.sample_rate),
        }
        async with _PrismaConnect(
            self._url, additional_headers=headers, max_queue=8, open_timeout=20
        ) as socket:
            hello = json.loads(await asyncio.wait_for(socket.recv(), 20))
            if hello.get("type") != "connected":
                raise RuntimeError("Prisma did not acknowledge the session")
            yield socket

    async def __call__(
        self, audio: AsyncIterator[types.Blob]
    ) -> AsyncGenerator[IngressEvent, None]:
        async with self.connect() as socket:
            sender = asyncio.create_task(self._send(socket, audio))
            receive = asyncio.create_task(socket.recv())
            deadline = None
            seen: set[str] = set()
            speaking = False
            try:
                while True:
                    remaining = (
                        None
                        if deadline is None
                        else max(0.0, deadline - asyncio.get_running_loop().time())
                    )
                    done, _ = await asyncio.wait(
                        [receive, sender] if deadline is None else [receive],
                        timeout=remaining,
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                    if not done:
                        if speaking:
                            raise TimeoutError(
                                "Prisma did not finalize the last utterance"
                            )
                        return
                    if sender in done:
                        sender.result()
                        deadline = (
                            asyncio.get_running_loop().time() + self.flush_timeout
                        )
                    if receive not in done:
                        continue
                    event = json.loads(receive.result())
                    receive = asyncio.create_task(socket.recv())
                    kind = event.get("type")
                    if kind == "error":
                        raise RuntimeError(
                            f"Prisma reported an error: {event.get('message', 'unknown')}"
                        )
                    if kind == "speech_start" and not speaking:
                        speaking = True
                        yield UserSpeechStarted()
                    elif kind == "transcript" and event.get("is_final", True):
                        speaking = False
                        segment = event.get("segment_id") or event.get("utterance_id")
                        if segment and segment in seen:
                            continue
                        if segment:
                            seen.add(segment)
                        if transcript := event.get("text", "").strip():
                            yield UserTurnFinished(text=transcript)
            finally:
                for task in (receive, sender):
                    task.cancel()
                await asyncio.gather(receive, sender, return_exceptions=True)
