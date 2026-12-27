import json

import httpx
import pytest

from mm.client import Analytics, ApiError, method_markdown, missing_days, to_frame

RESULT = {
    "metric": "acwr",
    "evidence": "debated",
    "method": {
        "formula": "EWMA aguda / crónica",
        "caveats": ["no predice lesiones"],
        "references": [{"authors": "Williams S", "year": 2017, "title": "Better way", "journal": "BJSM"}],
    },
    "columns": [
        {"name": "date", "type": "date"},
        {"name": "athlete_id", "type": "string"},
        {"name": "acwr", "type": "number"},
        {"name": "sufficient", "type": "bool"},
    ],
    "rows": [["2026-11-01", "a", 1.1, True], ["2026-11-02", "a", None, False]],
    "missing": {"a": ["2026-11-03"], "b": ["2026-11-01", "2026-11-03"]},
    "omitted": [],
}


def test_metric_sends_bearer_and_body():
    def h(r):
        assert r.url.path == "/v1/analytics/metrics/acwr"
        assert r.headers["Authorization"] == "Bearer tok"
        assert json.loads(r.content) == {"from": "2026-11-01", "to": "2026-11-30"}
        return httpx.Response(200, json=RESULT)

    api = Analytics("http://api/", lambda: "tok", httpx.Client(transport=httpx.MockTransport(h)))
    assert api.metric("acwr", {"from": "2026-11-01", "to": "2026-11-30"})["metric"] == "acwr"


def test_catalog_and_query_paths():
    paths = []

    def h(r):
        paths.append((r.method, r.url.path))
        return httpx.Response(200, json={})

    api = Analytics("http://api", lambda: "t", httpx.Client(transport=httpx.MockTransport(h)))
    api.catalog()
    api.query({"dataset": "sets"})
    assert paths == [("GET", "/v1/analytics/catalog"), ("POST", "/v1/analytics/query")]


def test_problem_detail_becomes_api_error():
    h = httpx.MockTransport(lambda r: httpx.Response(422, json={"title": "x", "detail": "rango > 400 días"}))
    api = Analytics("http://api", lambda: "t", httpx.Client(transport=h))
    with pytest.raises(ApiError) as e:
        api.metric("acwr", {})
    assert e.value.status == 422 and "400" in e.value.detail


def test_to_frame_types():
    df = to_frame(RESULT)
    assert str(df["date"].dtype).startswith("datetime64")
    assert df["acwr"].iloc[0] == pytest.approx(1.1)
    assert list(df[df["sufficient"]]["athlete_id"]) == ["a"]


def test_missing_and_method():
    assert missing_days(RESULT) == ["2026-11-01", "2026-11-03"]
    md = method_markdown(RESULT)
    assert "evidencia discutida" in md and "Williams S (2017)" in md and "no predice lesiones" in md
