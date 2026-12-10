"""Opt-in tests using a public sample recording and synthesized speech only."""

import asyncio

import pytest
from google.adk.agents import Agent, RunConfig
from google.adk.agents.run_config import StreamingMode
from google.adk.runners import InMemoryRunner
from google.genai import types
from pydantic import BaseModel

from gnani_adk import Gnani

pytestmark = pytest.mark.live


async def turn(runner, session, text, stream=False):
    return [
        event
        async for event in runner.run_async(
            user_id="user",
            session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part(text=text)]),
            run_config=RunConfig(
                streaming_mode=StreamingMode.SSE if stream else StreamingMode.NONE,
                max_llm_calls=4,
            ),
        )
    ]


async def setup(agent):
    runner = InMemoryRunner(agent=agent, app_name="test")
    session = await runner.session_service.create_session(
        app_name="test", user_id="user"
    )
    return runner, session


def answer(events):
    return "".join(
        p.text
        for e in events
        if e.content and not e.partial
        for p in e.content.parts or []
        if p.text and not p.thought
    )


async def test_chat_tool_and_history():
    calls = []

    def lookup(item: str) -> str:
        """Look up the secret reference for an item."""
        calls.append(item)
        return "KITE-739"

    runner, session = await setup(
        Agent(
            name="clerk",
            model=Gnani(),
            tools=[lookup],
            instruction="For a new lookup call lookup. Include its exact code. For a repeat use history.",
        )
    )
    try:
        events = await turn(runner, session, "Look up tea.", True)
        assert calls and "KITE-739" in answer(events)
        assert any(e.partial for e in events)
        await asyncio.sleep(2)
        assert "KITE-739" in answer(
            await turn(runner, session, "Repeat the same code.")
        )
    finally:
        await runner.close()


async def test_structured():
    class City(BaseModel):
        city: str

    runner, session = await setup(Agent(name="city", model=Gnani(), output_schema=City))
    try:
        reply = await turn(runner, session, "Return the city Mumbai.")
        assert City.model_validate_json(answer(reply)).city.lower() == "mumbai"
    finally:
        await runner.close()
