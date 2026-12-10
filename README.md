![Gnani AI and Google ADK](https://raw.githubusercontent.com/ANAMASGARD/gnani-adk-python/main/docs/assets/gnani-google-adk-confetti-banner.png)

# Gnani ADK

Use [Gnani AI](https://www.gnani.ai/) with [Google ADK for Python](https://adk.dev/get-started/python/). Evon chats and calls tools, Prisma transcribes audio, and Timbre speaks the reply.

## Installation

```sh
pip install gnani-adk
```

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
