import io
import wave

import httpx
import pytest
from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types

from gnani_adk import Gnani
from gnani_adk.tools import synthesis_tool, transcription_tool

pytestmark = pytest.mark.live


async def test_speech_artifacts():
    runner = InMemoryRunner(
        app_name="speech",
        agent=Agent(
            name="speech_tools",
            model=Gnani(),
            tools=[transcription_tool("input.wav"), synthesis_tool("reply.wav")],
            instruction="Transcribe the attachment with transcribe_audio, then synthesize its transcript with synthesize_audio.",
        ),
    )
    session = await runner.session_service.create_session(
        app_name="speech", user_id="test"
    )
    scope = dict(app_name="speech", user_id="test", session_id=session.id)
    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            audio = await client.get("https://docs.gnani.ai/audio/samples/en-IN.wav")
            audio.raise_for_status()
        await runner.artifact_service.save_artifact(
            **scope,
            filename="input.wav",
            artifact=types.Part.from_bytes(data=audio.content, mime_type="audio/wav"),
        )
        calls = []
        async for event in runner.run_async(
            user_id="test",
            session_id=session.id,
            new_message=types.Content(
                role="user",
                parts=[
                    types.Part(
                        text="Transcribe this recording and read the transcript aloud. Use both tools."
                    )
                ],
            ),
        ):
            calls.extend(call.name for call in event.get_function_calls())
        assert calls == ["transcribe_audio", "synthesize_audio"]
        result = await runner.artifact_service.load_artifact(
            **scope, filename="reply.wav"
        )
        with wave.open(io.BytesIO(result.inline_data.data)) as wav:
            assert any(wav.readframes(wav.getnframes()))
    finally:
        await runner.close()
