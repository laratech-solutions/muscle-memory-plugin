import base64
import hashlib
import json
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from mm import oauth

META = {
    "issuer": "http://kc/realms/mm",
    "authorization_endpoint": "http://kc/realms/mm/auth",
    "token_endpoint": "http://kc/realms/mm/token",
    "registration_endpoint": "http://kc/realms/mm/register",
}


def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_pkce_pair_is_s256():
    v, c = oauth.pkce_pair()
    assert 43 <= len(v) <= 128
    expect = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
    assert c == expect
    assert oauth.pkce_pair()[0] != v


def test_discover_and_authorize_url():
    http = client(lambda r: httpx.Response(200, json=META))
    p = oauth.Provider.discover("http://kc/realms/mm/", http)
    assert p.token_endpoint == META["token_endpoint"]
    q = parse_qs(urlparse(oauth.authorize_url(p, "cid", "http://localhost:8501/", "st", "ch")).query)
    assert q["scope"] == ["openid analytics:read offline_access"]
    assert q["code_challenge_method"] == ["S256"]
    assert q["state"] == ["st"] and q["client_id"] == ["cid"]


def test_discover_fails():
    with pytest.raises(oauth.OAuthError):
        oauth.Provider.discover("http://kc", client(lambda r: httpx.Response(404)))


def test_exchange_and_refresh():
    seen = []

    def h(r):
        form = parse_qs(r.content.decode())
        seen.append(form)
        if form["grant_type"] == ["authorization_code"]:
            return httpx.Response(200, json={"access_token": "a1", "refresh_token": "r1", "expires_in": 300})
        return httpx.Response(200, json={"access_token": "a2", "expires_in": 300})

    p = oauth.Provider(**{k: META[k] for k in ("issuer", "authorization_endpoint", "token_endpoint")})
    t = oauth.exchange_code(p, "cid", "http://localhost:8501/", "code", "ver", client(h), now=1000)
    assert t == oauth.Tokens("a1", "r1", 1300)
    assert seen[0]["code_verifier"] == ["ver"]
    assert not t.expired(now=1200) and t.expired(now=1280)
    t2 = oauth.refresh(p, "cid", t, client(h), now=2000)
    assert t2.access_token == "a2" and t2.refresh_token == "r1"  # sin rotación conserva el anterior


def test_token_errors():
    p = oauth.Provider(**{k: META[k] for k in ("issuer", "authorization_endpoint", "token_endpoint")})
    bad = client(lambda r: httpx.Response(400, json={"error": "invalid_grant"}))
    with pytest.raises(oauth.OAuthError, match="invalid_grant"):
        oauth.exchange_code(p, "c", "u", "x", "v", bad)
    with pytest.raises(oauth.OAuthError):
        oauth.refresh(p, "c", oauth.Tokens("a", "", 0), bad)


def test_register_client():
    def h(r):
        body = json.loads(r.content)
        assert body["token_endpoint_auth_method"] == "none"
        assert body["scope"] == "analytics:read offline_access"  # sin openid: Keycloak lo rechaza
        assert body["redirect_uris"] == ["http://localhost:8501/"]
        return httpx.Response(201, json={"client_id": "new-id"})

    p = oauth.Provider(**META)
    assert oauth.register_client(p, "http://localhost:8501/", "Tablero", client(h)) == "new-id"
    with pytest.raises(oauth.OAuthError):
        oauth.register_client(p, "http://x/", "T", client(lambda r: httpx.Response(403, text="no")))
    with pytest.raises(oauth.OAuthError):
        oauth.register_client(oauth.Provider("i", "a", "t"), "u", "T", client(h))
