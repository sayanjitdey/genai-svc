from app.api.v1 import stream


async def test_sse_ten_events_in_order(client, auth_headers, monkeypatch):
    monkeypatch.setattr(stream, "EVENT_INTERVAL_SECONDS", 0)
    r = await client.get("/v1/stream/echo?message=yo", headers=auth_headers)
    assert r.headers["content-type"].startswith("text/event-stream")
    events = [e for e in r.text.split("\n\n") if e]
    assert events == [f"data: {i}/10: yo" for i in range(1, 11)]
