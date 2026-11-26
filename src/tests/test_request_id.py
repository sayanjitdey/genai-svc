async def test_echoes_valid_id(client):
    r = await client.get("/health", headers={"X-Request-ID": "abc-123"})
    assert r.headers["x-request-id"] == "abc-123"


async def test_generates_when_absent(client):
    r = await client.get("/health")
    assert len(r.headers["x-request-id"]) == 32


async def test_replaces_junk(client):
    for junk in ("bad id with spaces", "x" * 129, "a;b"):
        r = await client.get("/health", headers={"X-Request-ID": junk})
        assert r.headers["x-request-id"] != junk
        assert len(r.headers["x-request-id"]) == 32
