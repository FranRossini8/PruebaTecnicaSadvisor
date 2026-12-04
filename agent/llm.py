from typing import Protocol

from openai import OpenAI, OpenAIError

from agent.config import LLMSettings


class LLMError(Exception):
    pass


class ChatModel(Protocol):
    def complete(self, messages: list[dict]) -> str: ...


class OpenAICompatibleLLM:
    def __init__(self, settings: LLMSettings) -> None:
        self._settings = settings
        self._client = OpenAI(
            api_key=settings.api_key,
            base_url=settings.base_url,
            timeout=settings.timeout_seconds,
            max_retries=settings.network_retries,
        )

    def complete(self, messages: list[dict]) -> str:
        options = {
            "model": self._settings.model,
            "messages": messages,
            "response_format": {"type": "json_object"},
        }
        if self._settings.temperature is not None:
            options["temperature"] = self._settings.temperature
        try:
            completion = self._client.chat.completions.create(**options)
        except OpenAIError as exc:
            raise LLMError(f"{type(exc).__name__}: {exc}") from exc
        return completion.choices[0].message.content or ""
