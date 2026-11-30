import time
from typing import Any

from ollama import AsyncClient

from app.llm.base import LLMResult, T, Usage


class OllamaClient:
    def __init__(self, model: str, host: str | None = None) -> None:
        self._model = model
        self._client = AsyncClient(host=host)

    async def complete(self, messages: list[dict[str, Any]], schema: type[T]) -> LLMResult[T]:
        start = time.perf_counter()
        resp = await self._client.chat(
            model=self._model,
            messages=messages,
            format=schema.model_json_schema(),
            options={"temperature": 0},
        )
        latency_ms = (time.perf_counter() - start) * 1000
        return LLMResult(
            data=schema.model_validate_json(resp.message.content or ""),
            # Ollama omits prompt_eval_count when the prompt is served from cache.
            usage=Usage(
                input_tokens=resp.prompt_eval_count or 0,
                output_tokens=resp.eval_count or 0,
                latency_ms=latency_ms,
                model=resp.model or self._model,
            ),
        )
