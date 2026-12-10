import asyncio
import io
import time
import wave
from contextlib import aclosing

import pytest
from gnani.tts import AudioConfig, GnaniTTSClient
from google.adk.agents import Agent
from google.adk.live import CascadeLive, LiveRequestQueue
from google.adk.runners import InMemoryRunner
from google.genai import types

from gnani_adk import Gnani, GnaniSTT, GnaniTTS

pytestmark = pytest.mark.live


async def recording(text, language):
    wav = await asyncio.to_thread(
        GnaniTTSClient().synthesize,
        text,
        "Arko",
        model="timbre-v3.0",
        language=language,
        audio_config=AudioConfig(sample_rate=16000),
    )
    with wave.open(io.BytesIO(wav)) as reader:
        raw = reader.readframes(reader.getnframes())
    return raw + bytes(48000)


async def play(queue, raw):
    for i in range(0, len(raw), 1024):
        queue.send_realtime(
            types.Blob(data=raw[i : i + 1024], mime_type="audio/pcm;rate=16000")
        )
        await asyncio.sleep(0.032)


@pytest.mark.parametrize("interrupt", [False, True])
async def test_recorded_conversation(interrupt):
    lang = "hi-IN" if interrupt else "en-IN"
    utterances = (
        ["भारत की राजधानी के बारे में विस्तार से बताओ।", "सिर्फ नमस्ते कहो।"]
        if interrupt
        else ["Look up the code for tea.", "Repeat that code again."]
    )
    recordings = []
    for line in utterances:
        recordings.append(await recording(line, lang))
        await asyncio.sleep(2)
    calls = []

    def lookup(item: str) -> str:
        """Look up a secret product code."""
        calls.append(item)
        return "KITE-739"

    model = CascadeLive(
        model=Gnani(), stt=GnaniSTT(language_code=lang), tts=GnaniTTS(language=lang)
    )
    runner = InMemoryRunner(
        app_name="voice_test",
        agent=Agent(
            name="voice_agent",
            model=model,
            tools=[] if interrupt else [lookup],
            instruction=(
                "उत्तर हिंदी में दें।"
                if interrupt
                else "Look up new codes with lookup. Reply with the exact code. Use history for repeats."
            ),
        ),
    )
    session = await runner.session_service.create_session(
        app_name="voice_test", user_id="user"
    )
    queue = LiveRequestQueue()
    prompts, replies = [], []
    playback = [asyncio.create_task(play(queue, recordings[0]))]
    audio_bytes = 0
    interrupted = False
    started = time.monotonic()
    timings = []
    try:
        async with (
            asyncio.timeout(110),
            aclosing(
                runner.run_live(
                    user_id="user", session_id=session.id, live_request_queue=queue
                )
            ) as events,
        ):
            async for event in events:
                if event.error_code:
                    pytest.fail(
                        f"ADK live error {event.error_code}: {event.error_message}"
                    )
                if event.input_transcription and event.input_transcription.finished:
                    prompts.append(event.input_transcription.text)
                    timings.append(("transcript", round(time.monotonic() - started, 2)))
                if event.output_transcription and event.output_transcription.text:
                    replies.append(event.output_transcription.text)
                if event.interrupted:
                    interrupted = True
                for part in event.content.parts if event.content else []:
                    if part.inline_data and part.inline_data.data:
                        assert (
                            part.inline_data.mime_type == "audio/pcm;rate=24000"
                            and not part.inline_data.data.startswith(b"RIFF")
                        )
                        if not audio_bytes:
                            timings.append(
                                ("first_audio", round(time.monotonic() - started, 2))
                            )
                        audio_bytes += len(part.inline_data.data)
                        if interrupt and len(playback) == 1:
                            await playback[0]
                            playback.append(
                                asyncio.create_task(play(queue, recordings[1]))
                            )
                if event.turn_complete:
                    if len(playback) == 1:
                        await playback[0]
                        playback.append(asyncio.create_task(play(queue, recordings[1])))
                    elif (
                        len(prompts) >= 2
                        and audio_bytes
                        and (not interrupt or interrupted)
                    ):
                        break
    finally:
        queue.close()
        for task in playback:
            task.cancel()
        await asyncio.gather(*playback, return_exceptions=True)
        await runner.close()
    print("Voice timing (s):", timings, "input:", prompts, "output:", replies)
    assert len(prompts) >= 2 and audio_bytes and replies
    if interrupt:
        assert interrupted and "नमस्ते" in "".join(replies)
    else:
        assert calls and "KITE-739" in "".join(replies)
