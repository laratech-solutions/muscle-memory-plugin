"""Tablero «Carga y fatiga» de Muscle Memory (ADR-0054): carga de sesión, monotonía y tensión,
y ACWR con su advertencia. Plantilla para los tableros que genera el asistente.

Todo cálculo sale del servidor (/v1/analytics/metrics): el tablero solo dibuja.
"""

from __future__ import annotations

import datetime as dt
import secrets as pysecrets
import time
from typing import Any

import altair as alt
import httpx
import streamlit as st

from mm.client import Analytics, ApiError, method_markdown, missing_days, to_frame
from mm.dates import tablero_tz, today
from mm.oauth import OAuthError, Provider, Tokens, authorize_url, exchange_code, pkce_pair, refresh

st.set_page_config(page_title="Carga y fatiga · Muscle Memory", layout="wide")

PENDING_TTL = 600  # segundos que vive un login a medio camino

EMPTY = "—"  # celda sin valor (p. ej. monotonía con desviación 0); por defecto Streamlit pone «None»
DATE = st.column_config.DateColumn
NUM = st.column_config.NumberColumn
MONO_COLS = {
    "athlete_id": st.column_config.TextColumn("Atleta"),
    "period": DATE("Semana (desde el lunes)", format="YYYY-MM-DD"),
    "days": NUM("Días", help="Días de la semana dentro del rango"),
    "weekly_load": NUM("Carga semanal (UA)", format="%.0f"),
    "daily_mean": NUM("Media diaria (UA)", format="%.1f"),
    "daily_sd": NUM("Desv. estándar diaria (UA)", format="%.1f"),
    "monotony": NUM(
        "Monotonía", format="%.2f", help="Media diaria / desviación estándar. Vacía si no se puede calcular"
    ),
    "strain": NUM("Tensión (UA)", format="%.0f", help="Carga semanal × monotonía"),
    "partial": st.column_config.CheckboxColumn("Semana incompleta"),
}


@st.cache_resource
def _http() -> httpx.Client:
    return httpx.Client(timeout=20)


@st.cache_resource
def _pending() -> dict[str, tuple[str, float]]:
    """state → (code_verifier, creado). Vive en el servidor: Streamlit abre una sesión nueva al
    volver de Keycloak y el session_state no sobrevive a la redirección. Nunca va al navegador."""
    return {}


@st.cache_resource(ttl=3600)
def _provider(issuer: str) -> Provider:
    return Provider.discover(issuer, _http())


def _config() -> dict[str, str] | None:
    try:
        c = dict(st.secrets["muscle_memory"])
    except (KeyError, FileNotFoundError):
        return None
    need = ("issuer", "api_url", "client_id", "redirect_uri")
    return c if all(c.get(k) for k in need) else None


def _login(cfg: dict[str, str], p: Provider) -> None:
    pend = _pending()
    now = time.time()
    for s, (_, t0) in list(pend.items()):
        if now - t0 > PENDING_TTL:
            del pend[s]
    qp = st.query_params
    if "code" in qp and "state" in qp:
        verifier = pend.pop(qp["state"], (None, 0))[0]
        if verifier:
            try:
                st.session_state.tokens = exchange_code(
                    p, cfg["client_id"], cfg["redirect_uri"], qp["code"], verifier, _http()
                )
            except OAuthError as e:
                st.error(f"No se pudo iniciar sesión: {e}")
        st.query_params.clear()
        if "tokens" in st.session_state:
            st.rerun()
    if "error" in qp:
        st.error(f"Keycloak no dio acceso: {qp.get('error_description', qp['error'])}")
    state = pysecrets.token_urlsafe(24)
    verifier, challenge = pkce_pair()
    pend[state] = (verifier, now)
    url = authorize_url(p, cfg["client_id"], cfg["redirect_uri"], state, challenge)
    st.title("Carga y fatiga")
    st.write("Inicia sesión con tu cuenta de Muscle Memory. Este tablero solo puede **leer** tus datos.")
    st.markdown(f'<a href="{url}" target="_self">Iniciar sesión con Muscle Memory</a>', unsafe_allow_html=True)


def _token(cfg: dict[str, str], p: Provider) -> str:
    t: Tokens = st.session_state.tokens
    if t.expired():
        t = refresh(p, cfg["client_id"], t, _http())
        st.session_state.tokens = t
    return t.access_token


def _body(start: dt.date, end: dt.date, athletes: list[str]) -> dict[str, Any]:
    b: dict[str, Any] = {"from": start.isoformat(), "to": end.isoformat()}
    if athletes:
        b["athlete_ids"] = athletes
    return b


def _dashboard(api: Analytics) -> None:
    st.title("Carga y fatiga")
    with st.sidebar:
        hoy = today(tablero_tz())
        rng = st.date_input("Rango", (hoy - dt.timedelta(weeks=8), hoy), max_value=hoy, format="YYYY-MM-DD")
        ids = st.text_area("IDs de alumnos (uno por línea; vacío = tú)", height=80)
        if st.button("Cerrar sesión"):
            st.session_state.pop("tokens", None)
            st.rerun()
    if not isinstance(rng, tuple) or len(rng) != 2:
        st.info("Elige el primer y el último día.")
        return
    athletes = [x.strip() for x in ids.splitlines() if x.strip()]
    body = _body(rng[0], rng[1], athletes)
    try:
        load = api.metric("session_rpe", body)
        mono = api.metric("monotony_strain", body)
        acwr = api.metric("acwr", body)
    except ApiError as e:
        st.error(f"La API respondió {e.status}: {e.detail}")
        return
    omitted = load["omitted"]
    if omitted:
        st.warning(f"Sin permiso para leer a: {', '.join(omitted)}")
    if days := missing_days(load):
        st.info("Días con rutina sin RPE o sin duración (no suman a la carga): " + ", ".join(days))

    st.subheader("Carga diaria (RPE × minutos)")
    df = to_frame(load)
    several = len(athletes) > 0
    if df.empty or not (df["load"] > 0).any():
        st.write("Sin carga en el rango.")
    else:
        enc = {
            "x": alt.X("date:T", title="Día", axis=alt.Axis(format="%m-%d")),  # sin nombres de mes en inglés
            "y": alt.Y("load:Q", title="Carga (UA)"),
            "tooltip": [alt.Tooltip("date:T", title="Día", format="%Y-%m-%d"), alt.Tooltip("load:Q", title="UA")],
        }
        if several:
            enc["color"] = alt.Color("athlete_id:N", title="Atleta")
        st.altair_chart(alt.Chart(df).mark_bar().encode(**enc), width="stretch")
    with st.expander("Cómo se calcula"):
        st.markdown(method_markdown(load))

    st.subheader("Monotonía y tensión semanales")
    dm = to_frame(mono)
    if dm.empty or not (dm["weekly_load"] > 0).any():
        st.write("Sin carga en el rango.")
    else:
        cols = [c for c in MONO_COLS if c in dm.columns and (several or c != "athlete_id")]
        st.dataframe(
            dm, hide_index=True, width="stretch", column_order=cols, column_config=MONO_COLS, placeholder=EMPTY
        )
    with st.expander("Cómo se calcula"):
        st.markdown(method_markdown(mono))

    st.subheader("ACWR (carga aguda:crónica)")
    st.warning(
        "Evidencia discutida: la relación con las lesiones tiene problemas estadísticos. "
        "Úsala como contexto, no para decidir."
    )
    da = to_frame(acwr)
    da = da[da["sufficient"]]
    if da.empty:
        st.write("Todavía no hay 28 días de historia con carga.")
    else:
        enc = {
            "x": alt.X("date:T", title="Día", axis=alt.Axis(format="%m-%d")),  # sin nombres de mes en inglés
            "y": alt.Y("acwr:Q", title="ACWR"),
            "tooltip": [alt.Tooltip("date:T", title="Día", format="%Y-%m-%d"), alt.Tooltip("acwr:Q", format=".2f")],
        }
        if several:
            enc["color"] = alt.Color("athlete_id:N", title="Atleta")
        st.altair_chart(alt.Chart(da).mark_line(point=True).encode(**enc), width="stretch")
    with st.expander("Cómo se calcula"):
        st.markdown(method_markdown(acwr))


def main() -> None:
    cfg = _config()
    if not cfg:
        st.title("Carga y fatiga")
        st.error("Falta la configuración: corre `python register.py …` (ver README).")
        return
    try:
        p = _provider(cfg["issuer"])
    except (OAuthError, httpx.HTTPError) as e:
        st.error(f"No pude hablar con Keycloak: {e}")
        return
    if "tokens" not in st.session_state:
        _login(cfg, p)
        return
    try:
        api = Analytics(cfg["api_url"], lambda: _token(cfg, p), _http())
        _dashboard(api)
    except OAuthError:
        st.session_state.pop("tokens", None)
        st.warning("La sesión venció. Inicia sesión otra vez.")
        st.rerun()


main()
