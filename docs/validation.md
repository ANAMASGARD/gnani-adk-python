# Validation

## gnani-adk 0.1.1 with Google ADK 2.16.1

A fresh CPython 3.12 environment installed the release wheel with `google-adk==2.16.1` and `gnani-vachana==0.12.0`. All 11 live tests passed using the Gnani API and the installed ADK runner.

| Service | Live checks |
| --- | --- |
| Evon v3.5 | Streamed tool calls, tool results, conversation history and schema-constrained JSON |
| Prisma v2.5 and v3.0 | REST and WebSocket transcription, public-URL and multipart batch jobs |
| Timbre v2.5 and v3.0 | REST WAV, SSE audio and native WebSocket PCM |

The ADK artifact tools transcribed and synthesized a session attachment. Native voice passed a two-turn English tool call and a Hindi interruption using recorded speech. The earlier presigned batch limitation is documented below.

Ruff, mypy, all nine offline tests, the wheel and sdist builds, and strict distribution checks passed. Clean pip, uv, Poetry, PDM and Pipenv projects ran the wheel with ADK. Pip also installed the source distribution. An isolated wheel consumer passed with Google ADK 2.16.0.

### Public release verification

On December 11, 2026, the [release workflow](https://github.com/ANAMASGARD/gnani-adk-python/actions/runs/48725731950) published [gnani-adk 0.1.1 to PyPI](https://pypi.org/project/gnani-adk/0.1.1/). The public wheel and source distribution matched their registry SHA-256 digests. Every file in both archives matched its locally tested build.

A fresh pip environment installed `gnani-adk==0.1.1` and `google-adk==2.16.1` from PyPI and passed `pip check`. The README agent answered “Paris” in the ADK CLI. In a separate voice session, Prisma heard “What is the capital of Japan?”, Evon answered, and Timbre returned 1.76 seconds of 24 kHz speech. An offline Whisper transcription of the reply was “The capital of Japan is Tokyo.”

Prisma v3.0 REST transcribed [Gnani’s English sample](https://docs.gnani.ai/audio/samples/en-IN.wav) from the public install. Two requests to transcribe the generated reply WAV received HTTP 403. The second response displayed a Cloudflare block page.

## Initial release coverage

The original 0.1.0 validation used CPython 3.11–3.14, google-adk 2.16.0 and gnani-vachana 0.12.0. Checks below used Linux and synthetic speech or Gnani's public English sample. No physical microphone or speaker was tested.

| Model | Live verification |
| --- | --- |
| Evon v3.5 | ADK chat, streamed deltas, tool call and result, multi-turn recall, structured JSON, CLI and browser chat |
| Prisma v2.5 and v3.0 | REST and realtime transcription of a known recording, and completed batch jobs with matching transcripts |
| Timbre v2.5 and v3.0 | REST WAV, SSE audio chunks, WebSocket audio and native egress PCM |
| Native CascadeLive | Recorded two-turn English tool call and follow-up. Hindi speech interrupted playback and the same session responded to the new utterance. |

ADK web also transcribed Gnani's English sample through a virtual microphone and returned PCM audio. Two interleaved user sessions each recalled their own preference.

One English run produced its first final transcript at 2.72 seconds and its first reply audio at 4.74 seconds from the beginning of input playback. These are observations for one recording, not latency guarantees. Prisma does not report interim hypotheses. ADK controls playback history and interruption timing.

The documented presigned batch creation endpoint returned HTTP 404 on this account before issuing an upload URL. Ordinary multipart and public HTTPS batch inputs worked. Large presigned uploads could only be tested offline. The package does not retry billable job creation. Other cloud storage configurations, every individual voice and every supported language were not exercised.

## Consumer environments

Independent temporary projects installed the built wheel, found its type marker and ran a native ADK cascade text turn against a local HTTP fixture.

| Manager | Tested version |
| --- | --- |
| pip | 26.3.1 |
| uv | 0.13.8 |
| Poetry | 2.5.3 |
| PDM | 2.29.8 |
| Pipenv | 2026.12.6 |

Offline tests passed locally on CPython 3.11.11, 3.12.16, 3.13.1 and 3.14.10. Only Linux was exercised.

## PyPI release 0.1.0

On December 11, 2026, the [release workflow](https://github.com/ANAMASGARD/gnani-adk-python/actions/runs/48721894059) published the wheel and source distribution. Both downloads matched their PyPI SHA-256 digests and contained the same files and file contents as the locally tested builds. The [public project description](https://pypi.org/project/gnani-adk/0.1.0/) displays the README banner above the title.

Fresh pip, uv, Poetry, PDM and Pipenv projects each installed `gnani-adk==0.1.0` from PyPI and passed the ADK runner check. In a separate install, the first Evon response missed the expected word. On a repeat it returned “Mumbai”, and Prisma transcribed Timbre's generated audio as “Hello from Mumbai”.

```sh
scripts/check-install.sh pip 'gnani-adk==0.1.0'
```

## Reproduce

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest -q
uv build
uv run twine check --strict dist/*
scripts/check-install.sh pip dist/*.whl
scripts/check-install.sh pip dist/*.tar.gz
```

Use `uv`, `poetry`, `pdm` or `pipenv` in place of `pip` to check those installers. Live tests are opt-in, run serially and use the server-side `GNANI_API_KEY`. Run `uv run pytest --live -m live -q`. CI uses only offline tests. The manually dispatched release workflow uses the GitHub environment `pypi` and PyPI Trusted Publishing.
