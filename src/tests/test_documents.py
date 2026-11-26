import pytest


async def test_create_get_delete(client, auth_headers):
    r = await client.post(
        "/v1/documents", json={"title": "  hi  "}, headers=auth_headers
    )
    assert r.status_code == 201
    doc = r.json()
    assert doc["title"] == "hi"  # whitespace stripped

    assert (
        await client.get(f"/v1/documents/{doc['id']}", headers=auth_headers)
    ).json() == doc
    assert (
        await client.delete(f"/v1/documents/{doc['id']}", headers=auth_headers)
    ).json() == doc
    assert (
        await client.get(f"/v1/documents/{doc['id']}", headers=auth_headers)
    ).status_code == 404


async def test_get_missing_is_404(client, auth_headers):
    assert (
        await client.get("/v1/documents/999999", headers=auth_headers)
    ).status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {"title": ""},
        {"title": "   "},
        {"title": "x", "extra": 1},
        {},
        {"title": "x" * 201},
    ],
)
async def test_create_invalid_is_422(client, auth_headers, body):
    r = await client.post("/v1/documents", json=body, headers=auth_headers)
    assert r.status_code == 422
