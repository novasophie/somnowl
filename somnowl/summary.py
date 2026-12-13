"""The last 7 days at a glance: bedtimes, sleep debt, caffeine. No Qt, so it's testable."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .store import Log

LATE = 14  # caffeine from this hour on counts as "after 14:00"


@dataclass
class Week:
    days: list[date]  # oldest first, today last
    mg: list[float]  # caffeine per day
    mg_late: list[float]  # of which after 14:00
    nights: int  # finished sleeps that ended in these days
    avg_bed: float | None  # clock hours, may be >= 24 for after-midnight bedtimes (24.5 = 00:30)
    avg_wake: float | None
    sleep_h: float  # total sleep over those nights
    debt_h: float  # usual sleep x nights - actual; negative means you slept more
    latest_bed: datetime | None


def _night_hour(t: datetime) -> float:
    """Clock hours with the day starting at noon, so 23:00 -> 23 and 01:00 -> 25."""
    h = t.hour + t.minute / 60
    return h + 24 if h < 12 else h


def week(log: Log, now: datetime | None = None) -> Week:
    now = now or datetime.now()
    days = [now.date() - timedelta(days=i) for i in range(6, -1, -1)]
    mg = dict.fromkeys(days, 0.0)
    late = dict.fromkeys(days, 0.0)
    for d in log.drinks:
        t = datetime.fromisoformat(d["time"])
        if t.date() in mg and t <= now:
            mg[t.date()] += float(d["mg"])
            if t.hour >= LATE:
                late[t.date()] += float(d["mg"])

    nights = [(a, b) for a, b in log.nights() if b.date() in mg]
    beds = [_night_hour(a) for a, _ in nights]
    wakes = [b.hour + b.minute / 60 for _, b in nights]
    sleep_h = sum((b - a).total_seconds() for a, b in nights) / 3600
    s = log.settings
    usual = (s.usual_wake - s.usual_bedtime) % 24
    return Week(days, [mg[d] for d in days], [late[d] for d in days], len(nights),
                sum(beds) / len(beds) if beds else None,
                sum(wakes) / len(wakes) if wakes else None,
                sleep_h, usual * len(nights) - sleep_h,
                max((a for a, _ in nights), key=_night_hour, default=None))


def clock(h: float | None) -> str:
    """23.5 -> '23:30', 24.25 -> '00:15', None -> '–'."""
    if h is None:
        return "–"
    m = round(h * 60) % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"
