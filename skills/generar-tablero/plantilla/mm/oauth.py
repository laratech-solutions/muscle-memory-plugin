"""OAuth 2.1 contra el Keycloak de Muscle Memory: Authorization Code + PKCE, cliente público.

El tablero no guarda secretos: se registra una vez por registro dinámico (DCR, RFC 7591) con
una URL de redirección local y pide solo `analytics:read` (y `offline_access` para no pedir
login a cada rato). El token que recibe solo sirve en /v1/analytics (su `aud`).
"""

from __future__ import annotations

import base64
import hashlib
import secrets
import time
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx

SCOPE = "openid analytics:read offline_access"
# En el registro van solo client scopes del realm: «openid» no es uno (es un valor especial del
# login) y la política «Allowed Client Scopes» de Keycloak rechaza el registro con 403.
REGISTER_SCOPE = "analytics:read offline_access"


class OAuthError(Exception):
    """Falló un paso del login (descubrimiento, registro, código o refresco)."""


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def pkce_pair() -> tuple[str, str]:
    """Devuelve (code_verifier, code_challenge S256), RFC 7636."""
    verifier = _b64url(secrets.token_bytes(48))  # 64 caracteres, dentro de 43..128
    challenge = _b64url(hashlib.sha256(verifier.encode()).digest())
    return verifier, challenge


@dataclass(frozen=True)
class Provider:
    """Los endpoints del servidor de autorización (de su metadata OpenID)."""

    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    registration_endpoint: str = ""

    @classmethod
    def discover(cls, issuer: str, http: httpx.Client) -> Provider:
        url = issuer.rstrip("/") + "/.well-known/openid-configuration"
        r = http.get(url)
        if r.status_code != 200:
            raise OAuthError(f"no pude leer la metadata de {url} ({r.status_code})")
        m = r.json()
        return cls(
            issuer=m["issuer"],
            authorization_endpoint=m["authorization_endpoint"],
            token_endpoint=m["token_endpoint"],
            registration_endpoint=m.get("registration_endpoint", ""),
        )


def authorize_url(p: Provider, client_id: str, redirect_uri: str, state: str, challenge: str) -> str:
    """URL a la que se manda al usuario para iniciar sesión y dar su consentimiento."""
    q = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": SCOPE,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return f"{p.authorization_endpoint}?{urlencode(q)}"


@dataclass(frozen=True)
class Tokens:
    access_token: str
    refresh_token: str
    expires_at: float  # epoch en segundos

    def expired(self, now: float | None = None, leeway: float = 30) -> bool:
        return (now if now is not None else time.time()) >= self.expires_at - leeway


def _tokens(r: httpx.Response, now: float, previous_refresh: str = "") -> Tokens:
    if r.status_code != 200:
        try:
            err = r.json().get("error_description") or r.json().get("error")
        except ValueError:
            err = r.text[:200]
        raise OAuthError(f"Keycloak respondió {r.status_code}: {err}")
    b = r.json()
    return Tokens(
        access_token=b["access_token"],
        refresh_token=b.get("refresh_token", previous_refresh),
        expires_at=now + float(b.get("expires_in", 60)),
    )


def exchange_code(
    p: Provider,
    client_id: str,
    redirect_uri: str,
    code: str,
    verifier: str,
    http: httpx.Client,
    now: float | None = None,
) -> Tokens:
    """Cambia el código de la redirección por los tokens (con el code_verifier de PKCE)."""
    r = http.post(
        p.token_endpoint,
        data={
            "grant_type": "authorization_code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "code": code,
            "code_verifier": verifier,
        },
    )
    return _tokens(r, now if now is not None else time.time())


def refresh(p: Provider, client_id: str, t: Tokens, http: httpx.Client, now: float | None = None) -> Tokens:
    """Pide un access token nuevo con el refresh token (Keycloak puede rotarlo)."""
    if not t.refresh_token:
        raise OAuthError("no hay refresh token: inicia sesión otra vez")
    r = http.post(
        p.token_endpoint,
        data={"grant_type": "refresh_token", "client_id": client_id, "refresh_token": t.refresh_token},
    )
    return _tokens(r, now if now is not None else time.time(), t.refresh_token)


def register_client(p: Provider, redirect_uri: str, client_name: str, http: httpx.Client) -> str:
    """Registra el tablero como cliente público (DCR) y devuelve su client_id.

    Keycloak solo acepta redirecciones a hosts de confianza (localhost y 127.0.0.1 para los
    tableros; ADR-0048 y ADR-0054) y solo los scopes permitidos.
    """
    if not p.registration_endpoint:
        raise OAuthError("el servidor no anuncia registration_endpoint (¿corriste make kc-mcp?)")
    r = http.post(
        p.registration_endpoint,
        json={
            "client_name": client_name,
            "redirect_uris": [redirect_uri],
            "grant_types": ["authorization_code", "refresh_token"],
            "response_types": ["code"],
            "token_endpoint_auth_method": "none",
            "scope": REGISTER_SCOPE,
        },
    )
    if r.status_code not in (200, 201):
        raise OAuthError(f"el registro falló ({r.status_code}): {r.text[:300]}")
    return r.json()["client_id"]
