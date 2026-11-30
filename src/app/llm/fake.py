from typing import Any

from app.llm.base import LLMResult, T, Usage


class FakeLLMClient:
    """Returns canned output; records calls so tests can assert on the prompt."""

    def __init__(self, data: Any, usage: Usage | None = None) -> None:
        self._data = data  # dict or model instance; validated against the requested schema
        self._usage = usage or Usage(input_tokens=10, output_tokens=5, latency_ms=1.0, model="fake")
        self.calls: list[tuple[list[dict[str, Any]], type]] = []

    async def complete(self, messages: list[dict[str, Any]], schema: type[T]) -> LLMResult[T]:
        self.calls.append((messages, schema))
        return LLMResult(data=schema.model_validate(self._data), usage=self._usage)
