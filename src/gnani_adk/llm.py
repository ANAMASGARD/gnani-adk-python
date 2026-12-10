"""Evon chat completions through ADK's OpenAI-compatible message adapter."""

from collections.abc import AsyncGenerator
from contextlib import aclosing
from typing import Literal

import httpx
from gnani.llm import DEFAULT_BASE_URL, AsyncGnaniLLMClient
from google.adk.integrations.openai import OpenAIGenerateContentConfig, OpenAILlm
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from pydantic import Field, SecretStr


class Gnani(BaseLlm):
    model: Literal["evon-v3.5"] = "evon-v3.5"
    api_key: SecretStr | None = Field(default=None, exclude=True, repr=False)
    base_url: str = DEFAULT_BASE_URL
    timeout: float = Field(default=120.0, gt=0)
    reasoning_effort: Literal["none", "minimal", "low", "medium", "high"] = "none"

    @classmethod
    def supported_models(cls) -> list[str]:
        return [r"^evon-v3\.5$"]

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        config = llm_request.config
        fields = (
            {k: getattr(config, k) for k in type(config).model_fields} if config else {}
        )
        # ADK's OpenAI config excludes "none". Evon accepts it and uses it for voice.
        effort = fields.pop("effort", None) or self.reasoning_effort
        if effort not in ("none", "minimal", "low", "medium", "high"):
            raise ValueError("Unsupported Evon reasoning effort")
        provider_config = OpenAIGenerateContentConfig(**fields).model_copy(
            update={"effort": effort}
        )
        request = llm_request.model_copy(update={"config": provider_config})
        # A request owns its pool so closing a cancelled stream doesn't affect other sessions.
        async with httpx.AsyncClient(follow_redirects=False) as http:
            async with AsyncGnaniLLMClient(
                self.api_key.get_secret_value() if self.api_key else None,
                base_url=self.base_url,
                timeout=self.timeout,
                max_retries=0,
                http_client=http,
            ) as client:
                adapter = OpenAILlm(model=self.model, client=client)
                async with aclosing(
                    adapter.generate_content_async(request, stream)
                ) as responses:
                    async for response in responses:
                        yield response
