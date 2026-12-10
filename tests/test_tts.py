import asyncio
import json
from contextlib import aclosing

from google.adk.live import (
    AgentSpokenOutput,
    AudioChunk,
)
from websockets.asyncio.server import serve

from gnani_adk import GnaniTTS
from gnani_adk.tts import _phrases


async def items(*values):
    for value in values:
        yield value


async def test_segment_text_with_boundaries():
    text = "Dr. Sen paid 3.14 rupees. नमस्ते। फिर मिलेंगे! " + "x" * 500
    phrases = [s async for s in _phrases(items(text[:13], text[13:]))]
    assert "".join(phrases) == text
    assert phrases[0] == "Dr. Sen paid 3.14 rupees."
    assert max(map(len, phrases)) <= 240


async def test_timbre_emits_audio_before_spoken_history():
    async def handler(ws):
        req = json.loads(await ws.recv())
        assert req["audio_config"]["container"] == "raw"
        await ws.send(b"\x03\x00" * 160)
        await ws.send('{"type":"complete"}')

    async with serve(handler, "127.0.0.1", 0) as server:
        tts = GnaniTTS(
            api_key="test",
            base_url=f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}",
        )
        events = [e async for e in tts(items("Hello"), cancel=asyncio.Event())]
    assert (
        isinstance(events[0], AudioChunk)
        and events[0].blob.mime_type == "audio/pcm;rate=24000"
    )
    assert events[1:] == [AgentSpokenOutput(text="Hello")]


async def test_cancel_closes_inflight_synthesis():
    received, closed, cancel = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def handler(ws):
        await ws.recv()
        received.set()
        await ws.wait_closed()
        closed.set()

    async with serve(handler, "127.0.0.1", 0) as server:
        tts = GnaniTTS(
            api_key="test",
            base_url=f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}",
        )
        async with aclosing(tts(items("Hi."), cancel=cancel)) as stream:
            first = asyncio.ensure_future(anext(stream, None))
            await asyncio.wait_for(received.wait(), 2)
            cancel.set()
            assert await asyncio.wait_for(first, 2) is None
        await asyncio.wait_for(closed.wait(), 2)
