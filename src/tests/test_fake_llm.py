import pytest
from pydantic import BaseModel, ValidationError

from app.llm.fake import FakeLLMClient


class Out(BaseModel):
    name: str


async def test_returns_canned_and_records_call():
    fake = FakeLLMClient({"name": "x"})
    r = await fake.complete([{"role": "user", "content": "hi"}], Out)
    assert r.data == Out(name="x")
    assert r.usage.model == "fake"
    assert fake.calls == [([{"role": "user", "content": "hi"}], Out)]


async def test_canned_data_must_match_schema():
    with pytest.raises(ValidationError):
        await FakeLLMClient({"nope": 1}).complete([], Out)
