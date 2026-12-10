# Gnani ADK for Python

Implement Gnani Evon, Prisma and Timbre through Google ADK's public model and live
speech interfaces. Use the official Gnani SDK for supported speech transports.
Keep async operations cancellable and API keys out of source, logs and artifacts.
Use uv, Ruff, mypy and pytest. Live tests must be explicitly enabled.
Build and exercise both a wheel and a source distribution before publishing.

## Progress

The GitHub repository was empty. PyPI lists google-adk 2.16.0 and gnani-vachana
0.12.0. The gnani-adk project endpoint returned 404 before implementation.
Provider contracts and package compatibility are being checked.

Evon uses ADK's public OpenAILlm adapter with Gnani's authenticated async client.
Live ADK streaming, function execution, multi-turn history, schema output and the
ADK CLI passed. Registry registration is explicit.

Prisma native ingress commits the last utterance and uses speech_start for interruption. Both generations passed real REST, WebSocket and batch tests.

Timbre REST, SSE and WebSocket returned non-silent audio with both generations. Live egress marks a phrase spoken only after completion.

A native CascadeLive runner processed two recorded turns, executed a tool, and
retained its result. A separate Hindi session interrupted active output and
received a follow-up response. Browser chat and the CLI produced real replies.
