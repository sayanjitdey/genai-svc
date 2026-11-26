import time

import jwt
import pytest
from pydantic import ValidationError

from app.config import Settings
from tests.conftest import TEST_DATABASE_URL, TEST_JWT_SECRET

OTHER_SECRET = "another-secret-0123456789abcdef0123456789"


def _claims(**over):
    now = int(time.time())
    c = {"sub": "u1", "iat": now, "exp": now + 300}
    c.update(over)
    return {k: v for k, v in c.items() if v is not None}


def _enc(claims, secret=TEST_JWT_SECRET, alg="HS256"):
    return jwt.encode(claims, secret, algorithm=alg)


BAD_TOKENS = {
    "missing": None,
    "garbage": "not-a-jwt",
    "wrong_secret": _enc(_claims(), OTHER_SECRET),
    "expired": _enc(_claims(exp=int(time.time()) - 10)),
    "alg_none": jwt.encode(_claims(), None, algorithm="none"),
    "no_sub": _enc(_claims(sub=None)),
    "no_exp": _enc(_claims(exp=None)),
}


@pytest.mark.parametrize("token", BAD_TOKENS.values(), ids=BAD_TOKENS.keys())
async def test_rejects_bad_token(client, token):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    r = await client.get("/v1/documents/1", headers=headers)
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


async def test_valid_token_passes_auth(client, auth_headers):
    # 404 (not 401) proves auth passed and the handler ran.
    assert (
        await client.get("/v1/documents/1", headers=auth_headers)
    ).status_code == 404


def test_weak_secret_rejected_in_prod():
    with pytest.raises(ValidationError, match="jwt_secret"):
        Settings(
            app_env="prod",
            database_url=TEST_DATABASE_URL,
            jwt_secret="short",  # pyright: ignore
            _env_file=None,  # type: ignore[call-arg]
        )


async def test_staging_has_no_dev_token_route(monkeypatch):
    from httpx import ASGITransport, AsyncClient

    from app.main import create_app

    monkeypatch.setenv("APP_ENV", "staging")
    async with AsyncClient(
        transport=ASGITransport(app=create_app()), base_url="http://test"
    ) as c:
        assert (await c.post("/auth/dev-token")).status_code == 404
