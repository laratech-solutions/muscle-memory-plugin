"""Registra este tablero en el Keycloak de Muscle Memory (una sola vez) y guarda su client_id.

Uso:
    python register.py --issuer https://auth.musclememory.co/realms/muscle-memory \
        --api https://api.musclememory.co --name "Carga y fatiga"

Escribe .streamlit/secrets.toml (fuera de git). El client_id no es secreto: el tablero es un
cliente público con PKCE y no guarda contraseñas ni client secret.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import httpx

from mm.oauth import OAuthError, Provider, register_client

SECRETS = pathlib.Path(".streamlit/secrets.toml")


def secrets_toml(issuer: str, api: str, client_id: str, redirect_uri: str) -> str:
    return (
        "[muscle_memory]\n"
        f'issuer = "{issuer}"\n'
        f'api_url = "{api}"\n'
        f'client_id = "{client_id}"\n'
        f'redirect_uri = "{redirect_uri}"\n'
    )


def main(argv: list[str] | None = None, http: httpx.Client | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--issuer", required=True, help="URL del realm de Keycloak")
    ap.add_argument("--api", required=True, help="URL de la API (sin /v1)")
    ap.add_argument("--name", default="Tablero de Muscle Memory", help="nombre que verá el atleta al dar permiso")
    ap.add_argument("--redirect", default="http://localhost:8501/", help="URL del tablero (localhost o 127.0.0.1)")
    ap.add_argument("--force", action="store_true", help="registrar otro cliente aunque ya haya uno")
    a = ap.parse_args(argv)
    if SECRETS.exists() and not a.force:
        print(f"Ya existe {SECRETS}. Usa --force para registrar otro cliente.", file=sys.stderr)
        return 1
    http = http or httpx.Client(timeout=15)
    try:
        p = Provider.discover(a.issuer, http)
        client_id = register_client(p, a.redirect, a.name, http)
    except (OAuthError, httpx.HTTPError) as e:
        print(f"No se pudo registrar: {e}", file=sys.stderr)
        return 2
    SECRETS.parent.mkdir(exist_ok=True)
    SECRETS.write_text(secrets_toml(a.issuer, a.api, client_id, a.redirect), encoding="utf-8")
    print(f"Listo: client_id {client_id} guardado en {SECRETS}. Corre: streamlit run app.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
