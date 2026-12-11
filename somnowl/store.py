"""Persist the user's log (drinks, sleep) and settings as one JSON file."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from .model import CaffeineParams, Dose, Person, calibrate
from .model.sleep import SleepParams


def data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "Somnowl"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "somnowl"


@dataclass
class Settings:
    body_mass_kg: float = 60.0
    caffeine_half_life_h: float = 5.0
    usual_bedtime: float = 23.0  # hours, used to calibrate the thresholds
    usual_wake: float = 7.0
    nudge_time: str = "03:00"  # Lumi's 3AM owl lives on
    nudge_enabled: bool = True


@dataclass
class Log:
    drinks: list[dict] = field(default_factory=list)  # {"time": iso, "mg": float, "label": str}
    sleeps: list[dict] = field(default_factory=list)  # {"start": iso, "end": iso | None}
    settings: Settings = field(default_factory=Settings)

    # ---- persistence -------------------------------------------------
    @classmethod
    def load(cls, path: Path | None = None) -> "Log":
        path = path or data_dir() / "log.json"
        if not path.exists():
            return cls()
        raw = json.loads(path.read_text(encoding="utf-8"))
        return cls(drinks=raw.get("drinks", []), sleeps=raw.get("sleeps", []),
                   settings=Settings(**raw.get("settings", {})))

    def save(self, path: Path | None = None) -> None:
        path = path or data_dir() / "log.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"drinks": self.drinks, "sleeps": self.sleeps,
                                   "settings": asdict(self.settings)}, indent=2),
                       encoding="utf-8")
        tmp.replace(path)

    # ---- events ------------------------------------------------------
    def add_drink(self, mg: float, label: str, when: datetime | None = None) -> None:
        self.drinks.append({"time": (when or datetime.now()).isoformat(timespec="seconds"),
                            "mg": mg, "label": label})

    @property
    def is_asleep(self) -> bool:
        return bool(self.sleeps) and self.sleeps[-1]["end"] is None

    def go_to_sleep(self, when: datetime | None = None) -> None:
        if not self.is_asleep:
            self.sleeps.append({"start": (when or datetime.now()).isoformat(timespec="seconds"),
                                "end": None})

    def wake_up(self, when: datetime | None = None) -> None:
        if self.is_asleep:
            self.sleeps[-1]["end"] = (when or datetime.now()).isoformat(timespec="seconds")

    # ---- conversion to model time -----------------------------------
    def person(self) -> Person:
        s = self.settings
        return Person(
            sleep=calibrate(s.usual_bedtime, s.usual_wake, SleepParams()),
            caffeine=CaffeineParams(half_life=s.caffeine_half_life_h, body_mass=s.body_mass_kg),
        )

    def to_model(self, now: datetime, ref: datetime) -> tuple[list[tuple[float, float]], list[Dose]]:
        """Sleep intervals and doses in hours since `ref` (a midnight)."""
        h = lambda iso: (datetime.fromisoformat(iso) - ref).total_seconds() / 3600
        now_h = (now - ref).total_seconds() / 3600
        schedule = [(h(x["start"]), h(x["end"]) if x["end"] else now_h + 1e6) for x in self.sleeps]
        # Before the first logged night (or with no log at all) assume the
        # usual schedule, so a fresh install doesn't think you've been awake
        # for days. A usual-night that would include "now" is skipped: if
        # you're clicking the owl, you're awake.
        cutoff = min([start for start, _ in schedule], default=now_h)
        s = self.settings
        sleep_len = (s.usual_wake - s.usual_bedtime) % 24
        day = 0
        while (start := day * 24 + s.usual_bedtime - 24) < cutoff:
            end = start + sleep_len
            if end <= cutoff:
                schedule.append((start, end))
            day += 1
        schedule.sort()
        doses = [Dose(h(d["time"]), float(d["mg"]), d.get("label", "")) for d in self.drinks]
        return schedule, doses


def reference_midnight(now: datetime, days_back: int = 7) -> datetime:
    return (now - timedelta(days=days_back)).replace(hour=0, minute=0, second=0, microsecond=0)
