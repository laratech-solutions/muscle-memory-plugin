"""Humo del tablero con el AppTest de Streamlit (sin red: se reemplazan Keycloak y la API)."""

import pathlib
import time

import pytest
from streamlit.testing.v1 import AppTest

from mm import client, oauth

APP = str(pathlib.Path(__file__).resolve().parents[1] / "app.py")
CFG = {
    "issuer": "http://kc/realms/mm",
    "api_url": "http://api",
    "client_id": "cid",
    "redirect_uri": "http://localhost:8501/",
}
METHOD = {"formula": "f", "caveats": ["c"], "references": [{"authors": "A", "year": 1, "title": "t", "journal": "j"}]}


def result(metric, columns, rows, missing=None):
    return {
        "metric": metric,
        "evidence": "debated" if metric == "acwr" else "established",
        "method": METHOD,
        "columns": [{"name": n, "type": t} for n, t in columns],
        "rows": rows,
        "missing": missing or {},
        "omitted": [],
    }


@pytest.fixture
def no_kc(monkeypatch):
    monkeypatch.setattr(oauth.Provider, "discover", classmethod(lambda cls, i, h: cls(i, i + "/auth", i + "/token")))


def test_without_config():
    at = AppTest.from_file(APP).run()
    assert "register.py" in at.error[0].value


def test_login_link(no_kc):
    at = AppTest.from_file(APP)
    at.secrets["muscle_memory"] = CFG
    at.run()
    assert not at.exception
    html = "".join(m.value for m in at.markdown)
    assert "http://kc/realms/mm/auth?" in html and "code_challenge_method=S256" in html


def data_with(load_value, weekly, monotony=1.2):
    return {
        "session_rpe": result(
            "session_rpe",
            [("date", "date"), ("athlete_id", "string"), ("load", "number")],
            [["2026-11-02", "me", load_value]],
            {"me": ["2026-11-04"]},
        ),
        "monotony_strain": result(
            "monotony_strain",
            [
                ("period", "date"),
                ("athlete_id", "string"),
                ("weekly_load", "number"),
                ("monotony", "number"),
                ("strain", "number"),
                ("partial", "bool"),
            ],
            [["2026-11-02", "me", weekly, monotony, None if monotony is None else 504, False]],
        ),
        "acwr": result(
            "acwr",
            [("date", "date"), ("athlete_id", "string"), ("acwr", "number"), ("sufficient", "bool")],
            [["2026-11-02", "me", None, False]],
        ),
    }


def run_dashboard(monkeypatch, data):
    monkeypatch.setattr(client.Analytics, "metric", lambda self, name, body: data[name])
    at = AppTest.from_file(APP)
    at.secrets["muscle_memory"] = CFG
    at.session_state["tokens"] = oauth.Tokens("a", "r", time.time() + 600)
    at.run()
    assert not at.exception
    return at


def test_dashboard(no_kc, monkeypatch):
    at = run_dashboard(monkeypatch, data_with(420, 420))
    assert len(at.dataframe) == 1
    assert not any("Sin carga" in m.value for m in at.markdown)
    assert "2026-11-04" in at.info[0].value  # día sin RPE
    assert any("Evidencia discutida" in w.value for w in at.warning)
    assert any("28 días" in m.value for m in at.markdown)


def test_dashboard_without_load(no_kc, monkeypatch):
    at = run_dashboard(monkeypatch, data_with(0, 0))
    assert len(at.dataframe) == 0  # sin tabla de ceros
    assert sum("Sin carga en el rango" in m.value for m in at.markdown) == 2


def test_dashboard_blank_cells(no_kc, monkeypatch):
    # Semana con desviación 0: el servidor manda monotonía y tensión vacías; se ven «—», no «None».
    at = run_dashboard(monkeypatch, data_with(420, 420, monotony=None))
    assert len(at.dataframe) == 1
    assert at.dataframe[0].proto.placeholder == "—"
    assert at.dataframe[0].value["monotony"].isna().all()
