import asyncio
import json

import pytest
from google.adk.live import (
    UserSpeechStarted,
    UserTurnFinished,
)
from google.genai import types
from websockets.asyncio.server import serve

from gnani_adk import GnaniSTT


async def items(*values):
    for value in values:
        yield value


async def test_prisma_frames_commit_and_duplicate_turns():
    frames = []

    async def handler(ws):
        assert ws.request.headers["x-api-key-id"] == "test"
        assert ws.request.headers["model"] == "prisma-v3.0"
        await ws.send('{"type":"connected"}')
        async for frame in ws:
            if isinstance(frame, bytes):
                frames.append(frame)
                continue
            assert json.loads(frame) == {"type": "commit"}
            for event in [
                {"type": "speech_start"},
                {"type": "speech_start"},
                {"type": "transcript", "text": "hello", "segment_id": "one"},
                {"type": "transcript", "text": "hello", "segment_id": "one"},
                {"type": "transcript", "text": " ", "segment_id": "two"},
            ]:
                await ws.send(json.dumps(event))

    async with serve(handler, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        stt = GnaniSTT(
            api_key="test", base_url=f"http://127.0.0.1:{port}", flush_timeout=0.2
        )
        events = [
            e
            async for e in stt(
                items(types.Blob(data=b"x" * 1500, mime_type="audio/pcm;rate=16000"))
            )
        ]
    assert events == [UserSpeechStarted(), UserTurnFinished(text="hello")]
    assert frames == [b"x" * 1024, b"x" * 476 + bytes(548)]


async def test_reject_bad_audio_and_close():
    closed = asyncio.Event()

    async def handler(ws):
        await ws.send('{"type":"connected"}')
        await ws.wait_closed()
        closed.set()

    async with serve(handler, "127.0.0.1", 0) as server:
        stt = GnaniSTT(
            api_key="test",
            base_url=f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}",
        )
        with pytest.raises(ValueError, match="PCM16"):
            await anext(stt(items(types.Blob(data=b"invalid!", mime_type="audio/wav"))))
        await asyncio.wait_for(closed.wait(), 2)
