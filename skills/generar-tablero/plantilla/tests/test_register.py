import httpx

import register

META = {
    "issuer": "http://kc/realms/mm",
    "authorization_endpoint": "http://kc/a",
    "token_endpoint": "http://kc/t",
    "registration_endpoint": "http://kc/r",
}


def handler(r):
    if r.url.path.endswith("openid-configuration"):
        return httpx.Response(200, json=META)
    return httpx.Response(201, json={"client_id": "cid-1"})


def test_writes_secrets(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    http = httpx.Client(transport=httpx.MockTransport(handler))
    args = ["--issuer", "http://kc/realms/mm", "--api", "http://localhost:8080"]
    assert register.main(args, http) == 0
    text = (tmp_path / ".streamlit/secrets.toml").read_text()
    assert 'client_id = "cid-1"' in text and 'redirect_uri = "http://localhost:8501/"' in text
    assert register.main(args, http) == 1  # ya existe
    assert register.main([*args, "--force"], http) == 0


def test_registration_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    http = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    assert register.main(["--issuer", "http://kc", "--api", "http://a"], http) == 2
    assert not (tmp_path / ".streamlit").exists()
