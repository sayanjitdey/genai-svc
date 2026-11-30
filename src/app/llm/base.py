from dataclasses import dataclass
from typing import Any, Generic, Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    latency_ms: float
    model: str


@dataclass(frozen=True)
class LLMResult(Generic[T]):
    data: T
    usage: Usage


class LLMClient(Protocol):
    async def complete(self, messages: list[dict[str, Any]], schema: type[T]) -> LLMResult[T]:
        """Send messages, parse the reply into `schema`, return it with usage."""
        ...
