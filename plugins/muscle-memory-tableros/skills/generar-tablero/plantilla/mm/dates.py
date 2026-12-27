"""Fechas del tablero en la zona del entrenador (el contenedor corre en UTC)."""

from __future__ import annotations

import datetime as dt
import os
from zoneinfo import ZoneInfo

DEFAULT_TZ = "America/Bogota"


def tablero_tz() -> ZoneInfo:
    """La zona de TABLERO_TZ (por defecto America/Bogota)."""
    return ZoneInfo(os.environ.get("TABLERO_TZ") or DEFAULT_TZ)


def today(tz: ZoneInfo, now: dt.datetime | None = None) -> dt.date:
    """El día de hoy en tz (now, para tests, debe traer zona)."""
    return (now or dt.datetime.now(dt.UTC)).astimezone(tz).date()
