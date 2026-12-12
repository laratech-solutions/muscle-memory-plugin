"""Cliente de /v1/analytics (catálogo, consultas y métricas con nombre)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx
import pandas as pd


class ApiError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(f"{status}: {detail}")
        self.status = status
        self.detail = detail


class Analytics:
    """token() devuelve un access token vigente (el que llama se encarga de refrescarlo)."""

    def __init__(self, base_url: str, token: Callable[[], str], http: httpx.Client):
        self.base = base_url.rstrip("/") + "/v1/analytics"
        self.token = token
        self.http = http

    def _call(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        r = self.http.request(method, self.base + path, json=body, headers={"Authorization": f"Bearer {self.token()}"})
        if r.status_code != 200:
            try:
                b = r.json()
                detail = b.get("detail") or b.get("title") or ""
            except ValueError:
                detail = r.text[:200]
            raise ApiError(r.status_code, detail)
        return r.json()

    def catalog(self) -> dict[str, Any]:
        return self._call("GET", "/catalog")

    def query(self, body: dict[str, Any]) -> dict[str, Any]:
        return self._call("POST", "/query", body)

    def metric(self, name: str, body: dict[str, Any]) -> dict[str, Any]:
        return self._call("POST", f"/metrics/{name}", body)


def to_frame(result: dict[str, Any]) -> pd.DataFrame:
    """Columnas y filas de la respuesta a un DataFrame; las columnas de fecha quedan como fechas."""
    cols = result["columns"]
    df = pd.DataFrame(result["rows"], columns=[c["name"] for c in cols])
    for c in cols:
        if c["type"] == "date":
            df[c["name"]] = pd.to_datetime(df[c["name"]])
        elif c["type"] == "number":
            df[c["name"]] = pd.to_numeric(df[c["name"]])
    return df


def missing_days(result: dict[str, Any]) -> list[str]:
    """Los días con rutina hecha sin RPE o duración, de todos los atletas (ordenados)."""
    return sorted({d for days in result.get("missing", {}).values() for d in days})


def method_markdown(result: dict[str, Any]) -> str:
    """El método de una métrica (fórmula, advertencias y referencias) en Markdown."""
    m = result["method"]
    refs = "\n".join(f"- {r['authors']} ({r['year']}). {r['title']}. *{r['journal']}*." for r in m["references"])
    caveats = "\n".join(f"- {c}" for c in m["caveats"])
    evidence = "evidencia discutida" if result.get("evidence") == "debated" else "evidencia establecida"
    return f"**Fórmula** ({evidence}): {m['formula']}\n\n**Advertencias**\n{caveats}\n\n**Referencias**\n{refs}"
