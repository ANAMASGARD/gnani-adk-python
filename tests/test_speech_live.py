"""Opt-in tests using a public sample recording and synthesized speech only."""

import asyncio
import io
import re
import wave
from contextlib import aclosing

import httpx
import pytest
from gnani.stt import AsyncGnaniSTTBatchClient
from gnani.tts import AudioConfig, GnaniTTSClient, GnaniTTSStreamClient
from google.adk.live import AudioChunk, UserTurnFinished
from google.genai import types

from gnani_adk import GnaniSTT, GnaniTTS
from gnani_adk.prisma import transcribe

pytestmark = pytest.mark.live
SAMPLE = "https://docs.gnani.ai/audio/samples/en-IN.wav"


@pytest.fixture
async def recording():
    async with httpx.AsyncClient(follow_redirects=True) as client:
        response = await client.get(SAMPLE)
        response.raise_for_status()
        return response.content


def pcm(wav):
    with wave.open(io.BytesIO(wav)) as f:
        assert f.getnchannels() == 1 and f.getsampwidth() == 2
        data = f.readframes(f.getnframes())
        assert any(data)
        return f.getframerate(), data


async def blobs(raw, rate):
    for i in range(0, len(raw), 1024):
        yield types.Blob(data=raw[i : i + 1024], mime_type=f"audio/pcm;rate={rate}")
        await asyncio.sleep(512 / rate)


@pytest.mark.parametrize("generation", ["2.5", "3.0"])
async def test_prisma(recording, generation):
    model = "prisma-v" + generation
    result = await transcribe(recording, model=model)
    assert re.search(
        "help|question", str(result.get("transcript") or result.get("text")), re.I
    )
    rate, raw = pcm(recording)
    events = [
        e async for e in GnaniSTT(model=model, sample_rate=rate)(blobs(raw, rate))
    ]
    assert any(
        isinstance(e, UserTurnFinished) and re.search("help|question", e.text, re.I)
        for e in events
    )


@pytest.mark.parametrize("generation", ["2.5", "3.0"])
async def test_batch(recording, generation):
    source = [SAMPLE] if generation == "2.5" else [("english.wav", recording)]
    result = await AsyncGnaniSTTBatchClient().transcribe(
        source, model="prisma-v" + generation, timeout=150, progress=False
    )
    assert re.search("help|question", result.text, re.I)


@pytest.mark.parametrize(("generation", "voice"), [("2.5", "Kaveri"), ("3.0", "Arko")])
async def test_timbre(generation, voice):
    text = "Hello from Mumbai."
    model = "timbre-v" + generation
    args = dict(model=model, voice=voice, language="en-IN")
    audio = await asyncio.to_thread(
        GnaniTTSClient().synthesize,
        text,
        **args,
        audio_config=AudioConfig(sample_rate=24000),
    )
    assert pcm(audio)[0] == 24000
    await asyncio.sleep(2)
    chunks = await asyncio.to_thread(
        lambda: list(
            GnaniTTSStreamClient().synthesize_stream(
                text,
                **args,
                audio_config=AudioConfig(sample_rate=24000, container="raw"),
            )
        )
    )
    assert chunks and any(b"".join(chunks))
    await asyncio.sleep(2)

    async def words():
        yield text

    async with aclosing(GnaniTTS(**args)(words(), cancel=asyncio.Event())) as events:
        audio = b"".join(
            [e.blob.data async for e in events if isinstance(e, AudioChunk)]
        )
    assert any(audio) and not audio.startswith(b"RIFF")
