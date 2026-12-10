# Using Gnani with Google ADK

Install with `pip install gnani-adk`, `uv add gnani-adk`, `poetry add gnani-adk`, `pdm add gnani-adk`, or `pipenv install gnani-adk`. Inside an existing virtual environment, `uv pip install gnani-adk` also works. Only the Gnani API key is needed. Keep it on your server.

## Chat, tools and structured output

Use `Gnani()` as an ADK model. It defaults to Evon v3.5 with reasoning disabled for low-latency voice calls. Set `reasoning_effort` to `minimal`, `low`, `medium`, or `high` to enable thinking. The adapter returns visible answers and function calls. Private model reasoning is excluded from speech.

```python
from google.adk.agents import Agent
from gnani_adk import Gnani


def lookup(item: str) -> str:
    """Look up the reference for an item."""
    return {"tea": "KITE-739"}.get(item.lower(), "unknown")


agent = Agent(name="clerk", model=Gnani(), tools=[lookup])
```

Use a Pydantic model as the agent's `output_schema` for structured responses. For streamed text, pass `RunConfig(streaming_mode=StreamingMode.SSE)` to `runner.run_async()`. ADK emits partial deltas and a final aggregate. See the [working runner examples](../tests/test_evon_live.py). To opt into string-based resolution, call `LLMRegistry.register(Gnani)` from `google.adk.models.registry`, then select `evon-v3.5`. No registration occurs on import.

## Native voice

```python
from google.adk.agents import Agent
from google.adk.live import CascadeLive
from gnani_adk import Gnani, GnaniSTT, GnaniTTS

root_agent = Agent(
    name="voice",
    model=CascadeLive(
        model=Gnani(),
        stt=GnaniSTT(model="prisma-v3.0", language_code="indic-auto"),
        tts=GnaniTTS(model="timbre-v3.0", voice="Arko"),
    ),
)
```

`GnaniSTT` receives mono PCM16 and emits ADK speech-start and finished-turn events. Its default input rate is 16 kHz. For push-to-talk or language changes, `async with stt.connect() as socket` exposes the [documented commit and update_settings frames](https://docs.gnani.ai/api/STT/stt-websocket). Prisma currently sends final transcripts only. `GnaniTTS` sends phrases to Timbre and returns raw 24 kHz PCM and spoken-text events. ADK handles barge-in, tool calls and history. These are model and speech providers. ADK lifecycle plugins serve a separate purpose.

From a checkout, try the text agent, ADK Web, or recorded audio:

```sh
uv sync --locked
uv run adk run --session_service_uri memory:// examples/chat_agent "Hello"
uv run adk web --session_service_uri memory:// examples
uv run python examples/recorded.py input.wav --output reply.wav
```

Use a 16 kHz mono PCM16 WAV as input. In ADK Web select `voice_agent` and start a call.

## Recordings and batch jobs

```python
from pathlib import Path
from gnani_adk.prisma import transcribe
from gnani.stt import AsyncGnaniSTTBatchClient

# Inside an async function:
result = await transcribe(Path("clip.wav").read_bytes(), language_code="hi-IN")
print(result["transcript"])

client = AsyncGnaniSTTBatchClient()
job = await client.create_job(["call.wav"], model="prisma-v3.0", start=False)
await job.start()
await job.wait(timeout=180)
for file in await job.files(load=True):
    print(file.text)
```

REST accepts up to 30 seconds. Use `options` for documented model-specific hints, output formats and substitutions. Use the SDK for batch listing, pagination, status, cancellation and result retrieval. For public S3 paths use `gnani_adk.batch.create_cloud_job`. `upload_batch_file` supports the documented presigned path, but job creation returned HTTP 404 during testing. For large inputs, submit a public HTTPS URL individually scoped to the recording. See [Gnani batch documentation](https://docs.gnani.ai/api/STTBatch/Introduction).

## Synthesis and artifacts

```python
from gnani.tts import GnaniTTSClient, GnaniTTSStreamClient, GnaniTTSRealtimeClient

options = {"model": "timbre-v3.0", "voice": "Arko", "language": "en-IN"}
wav = GnaniTTSClient().synthesize("Hello.", **options)
for chunk in GnaniTTSStreamClient().synthesize_stream("Hello.", **options):
    pass  # Consume one PCM chunk at a time.

# Inside an async function:
async for chunk in GnaniTTSRealtimeClient().synthesize("Hello.", **options):
    pass
```

REST and SSE in the official SDK are synchronous. Use them outside the event loop or use the async WebSocket client. Timbre accepts complete phrases, up to 2,048 characters per request. Select voices with `GnaniTTSClient.supported_voices(model)` or use the [official voice catalog](https://docs.gnani.ai/api/TTS/available-voices).

For a regular agent with an artifact service, add `transcription_tool("input.wav")` or `synthesis_tool("reply.wav")` from `gnani_adk.tools` to its tools. The application selects the filename. The LLM receives text, a batch job ID or an artifact reference. Set `batch=True` for asynchronous transcription of a session attachment.
