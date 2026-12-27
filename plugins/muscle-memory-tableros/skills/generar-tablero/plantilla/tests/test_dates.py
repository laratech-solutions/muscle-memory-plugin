import datetime as dt
from zoneinfo import ZoneInfo

from mm.dates import tablero_tz, today


def test_today_in_bogota_when_utc_is_already_tomorrow():
    now = dt.datetime(2026, 12, 11, 1, 9, tzinfo=dt.UTC)  # 20:09 del 10-dic en Bogotá
    assert today(ZoneInfo("America/Bogota"), now) == dt.date(2026, 12, 10)


def test_tablero_tz(monkeypatch):
    monkeypatch.delenv("TABLERO_TZ", raising=False)
    assert str(tablero_tz()) == "America/Bogota"
    monkeypatch.setenv("TABLERO_TZ", "Europe/Madrid")
    assert str(tablero_tz()) == "Europe/Madrid"
