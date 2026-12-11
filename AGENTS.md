# Gnani ADK Python

Use the public Google ADK model and speech interfaces. Evon uses ADK's Chat
Completions adapter and Gnani's authenticated async client. Prisma adapts PCM
input and Timbre streams PCM output. ADK owns tools, sessions, interruption and
playback history. Reuse gnani-vachana for synthesis and ordinary batch jobs.

## Engineering and release checks

- Use uv and commit its lockfile. Keep the wheel typed and runtime dependencies explicit.
- Keep provider credentials on the server. Never check in keys, logs or user audio.
  Storage uploads must never receive provider authentication.
- Scope mutable voice state to each session. Close streams on errors and cancellation.
  Avoid automatic retries for potentially billable operations.
- Run Ruff, mypy and pytest. Opt into billable API tests with `--live` only.
- Build a wheel and sdist. Verify clean installs before publishing via the manual
  Trusted Publishing workflow. Verify the public registry after each release.

## Implementation and validation

- Evon v3.5 works with native ADK text agents, stream aggregation, explicit
  registry registration, tool calls, structured output and conversation history.
- Both Prisma generations passed REST, WebSocket and batch recognition.
  The provider reports speech onset and final transcripts. Presigned batch
  creation returned HTTP 404 before issuing a URL.
- Both Timbre generations passed REST, SSE and WebSocket synthesis. Native
  egress handles PCM, segment boundaries and cancellation.
- Native CascadeLive processed recorded multi-turn English and Hindi audio,
  including a tool round-trip and interruption. ADK CLI and web text chat passed.
- The wheel ran in pip, uv, Poetry, PDM and Pipenv consumers. The offline suite
  passed on CPython 3.11–3.14. See [validation](docs/validation.md) for exact
  versions, commands and limits.
- Published [0.1.0 on PyPI](https://pypi.org/project/gnani-adk/0.1.0/) on
  December 11, 2026. All five installers passed the ADK runner check against
  the public release. A fresh install also passed live chat and speech checks.
- Release 0.1.1 supports Google ADK 2.16.0 and 2.16.1. The wheel passed all
  11 live tests on 2.16.1 and the consumer smoke test on 2.16.0.
- Published [0.1.1 on PyPI](https://pypi.org/project/gnani-adk/0.1.1/).
  A fresh pip install passed ADK CLI chat and recorded voice on 2.16.1.
  [Validation](docs/validation.md#public-release-verification) records the
  independent audio transcription and the REST readback limitation.
