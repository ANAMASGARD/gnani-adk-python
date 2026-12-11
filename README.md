![Gnani AI and Google ADK](https://raw.githubusercontent.com/ANAMASGARD/gnani-adk-python/main/docs/assets/gnani-google-adk-confetti-banner.png)

# Gnani ADK

Use [Gnani AI](https://www.gnani.ai/) with [Google ADK for Python](https://adk.dev/get-started/python/). Evon chats and calls tools, Prisma transcribes audio, and Timbre speaks the reply.

## Installation

```sh
pip install gnani-adk
```

Requires Python 3.11–3.14. The package installs Google ADK 2.16.1 and also supports 2.16.0.

## Usage

Get a key from the [Gnani dashboard](https://app.gnani.ai/voice) and set it in your shell.

```sh
export GNANI_API_KEY="your-api-key"
```

Save this as `assistant/agent.py`. Create an empty `assistant/__init__.py` next to it.

```python
from google.adk.agents import Agent
from gnani_adk import Gnani

root_agent = Agent(
    name="assistant",
    model=Gnani(),
    instruction="Answer in the user's language.",
)
```

```sh
adk run assistant
```

## Documentation

- [Voice agents, tools and speech APIs](https://github.com/ANAMASGARD/gnani-adk-python/blob/main/docs/guide.md) · [Runnable examples](https://github.com/ANAMASGARD/gnani-adk-python/tree/main/examples)
- [Gnani API reference](https://docs.gnani.ai/) · [Google ADK CascadeLive](https://adk.dev/live/architectures/cascade/)
- [Compatibility and validation](https://github.com/ANAMASGARD/gnani-adk-python/blob/main/docs/validation.md) · [PyPI](https://pypi.org/project/gnani-adk/)

This is an independent integration. Google's native cascade interface is experimental.
