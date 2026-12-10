"""Run from the checkout: uv run python examples/recorded.py input.wav."""

import argparse
import asyncio
import wave
from contextlib import aclosing
from pathlib import Path

from google.adk.live import LiveRequestQueue
from google.adk.runners import InMemoryRunner
from google.genai import types
from voice_agent.agent import root_agent


async def converse(path: Path, output: Path) -> None:
    runner = InMemoryRunner(agent=root_agent, app_name="recorded")
    queue = LiveRequestQueue()
    session = await runner.session_service.create_session(
        app_name="recorded", user_id="sample"
    )

    async def play() -> None:
        with wave.open(str(path)) as source:
            if source.getparams()[:3] != (1, 2, 16000):
                raise ValueError("Use a mono 16-bit WAV at 16000 Hz")
            while frame := source.readframes(512):
                queue.send_realtime(
                    types.Blob(data=frame, mime_type="audio/pcm;rate=16000")
                )
                await asyncio.sleep(0.032)
        queue.send_audio_stream_end()

    task = asyncio.create_task(play())
    try:
        with wave.open(str(output), "wb") as wav:
            wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            async with (
                asyncio.timeout(90),
                aclosing(
                    runner.run_live(
                        user_id="sample",
                        session_id=session.id,
                        live_request_queue=queue,
                    )
                ) as events,
            ):
                async for event in events:
                    if event.error_code:
                        raise RuntimeError(event.error_message)
                    if event.input_transcription and event.input_transcription.finished:
                        print(event.input_transcription.text)
                    for part in event.content.parts or [] if event.content else []:
                        if part.inline_data and part.inline_data.data:
                            wav.writeframes(part.inline_data.data)
                    if event.turn_complete:
                        break
            await task
    finally:
        queue.close()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await runner.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("reply.wav"))
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Choose a different output path")
    asyncio.run(converse(args.input, args.output))
