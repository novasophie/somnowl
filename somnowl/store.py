"""Persist the user's log (drinks, sleep) and settings as one JSON file."""

from __future__ import annotations

import csv
import json
import os
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median

from .model import CaffeineParams, Dose, Person, calibrate
from .model.sleep import SleepParams

# A logged sleep shorter than this counts as a nap: Process S still decays during
# it, but it isn't used as a "night" for schedule suggestions.
NAP_MAX_H = 2.0


def data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "Somnowl"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "somnowl"


def short_label(label: str) -> str:
    """'Club-Mate (500 ml)' -> 'Club-Mate', for toasts, chips and the undo entry."""
    return label.split(" (")[0]


def _local_iso(iso: str) -> str:
    """Validate an ISO time and normalise it. A timezone-aware one becomes local naive
    time: all the math here is naive, and naive minus aware raises."""
    t = datetime.fromisoformat(iso)
    if t.tzinfo:
        t = t.astimezone().replace(tzinfo=None)
    return t.isoformat()  # canonical "T" form: to_model compares these strings


def _good_preset(p) -> bool:
    """A my_drinks entry: [non-empty label, 0 < mg <= 1000]."""
    return (isinstance(p, list) and len(p) == 2 and isinstance(p[0], str) and bool(p[0].strip())
            and type(p[1]) in (int, float) and 0 < p[1] <= 1000)


@dataclass
class Settings:
    body_mass_kg: float = 60.0
    caffeine_half_life_h: float = 5.0
    usual_bedtime: float = 23.0  # hours, used to calibrate the thresholds
    usual_wake: float = 7.0
    nudge_time: str = "03:00"  # Lumi's 3AM owl lives on
    nudge_enabled: bool = True
    start_with_windows: bool = False
    window_pos: list[int] | None = None  # top-left [x, y] of the locked spot
    position_locked: bool = False  # locked: opens at window_pos and can't be dragged; else opens centred
    owl_scale: int = 2  # owl size: 1 Small, 2 Medium (default), 3 Large: sprite and meter 128/256/384 px
    my_drinks: list[list] = field(default_factory=list)  # user presets: [[label, mg], ...]
    # Optional model extensions, off by default (see docs/SCIENCE.md):
    caffeine_tolerance: float = 0.0  # habitual use: fraction of caffeine's effect lost, 0-0.9
    skewed_circadian: bool = False  # five-harmonic Process C instead of a pure sinusoid

    def check(self) -> str | None:
        """Why these settings are unusable, or None if they're fine."""
        if not 30 <= self.body_mass_kg <= 200:
            return "Body mass must be between 30 and 200 kg."
        if not 1.5 <= self.caffeine_half_life_h <= 12:
            return "Caffeine half-life must be between 1.5 and 12 h."
        if not (0 <= self.usual_bedtime < 24 and 0 <= self.usual_wake < 24):
            return "Usual bedtime and wake-up must be clock times (00:00-23:59)."
        sleep_h = (self.usual_wake - self.usual_bedtime) % 24
        if not 3 <= sleep_h <= 14:
            return f"Usual sleep would be {sleep_h:g} h; it must be between 3 and 14 h."
        try:
            hh, mm = map(int, self.nudge_time.split(":"))
        except ValueError:
            hh = mm = -1
        # a 12:00 nudge would nag for 18 h: it stays up from nudge_time until 06:00
        if not (0 <= mm < 60 and (18 <= hh < 24 or 0 <= hh < 6)):
            return "Pick a nudge time in the evening or night, between 18:00 and 05:59."
        if self.owl_scale not in (1, 2, 3):
            return "Owl size must be Small, Medium or Large."
        if not 0 <= self.caffeine_tolerance <= 0.9:
            return "Caffeine tolerance must be between 0 and 0.9."
        return None


@dataclass
class Log:
    drinks: list[dict] = field(default_factory=list)  # {"time": iso, "mg": float, "label": str}
    sleeps: list[dict] = field(default_factory=list)  # {"start": iso, "end": iso | None}
    settings: Settings = field(default_factory=Settings)
    broken = None  # set by load(): where an unreadable log.json was moved to (not saved)

    # ---- persistence -------------------------------------------------
    @classmethod
    def load(cls, path: Path | None = None) -> "Log":
        """Read the log. An unreadable file is renamed (never deleted) and a fresh log returned."""
        path = path or data_dir() / "log.json"
        if not path.exists():
            return cls()
        try:
            return cls._parse(json.loads(path.read_text(encoding="utf-8")))
        except (ValueError, TypeError, KeyError, AttributeError):
            stem = f"log.broken-{datetime.now():%Y-%m-%d}"
            n, dest = 1, path.with_name(f"{stem}.json")
            while dest.exists():
                n += 1
                dest = path.with_name(f"{stem}-{n}.json")
            path.rename(dest)  # on Windows rename refuses to overwrite, a second guard
            log = cls()
            log.broken = dest
            return log

    @classmethod
    def _parse(cls, raw: dict) -> "Log":
        """Bad drinks/sleeps raise (load() quarantines the file). A bad setting is only
        reset to its default and a bad my_drinks entry dropped: not worth losing the log."""
        log = cls(drinks=list(raw.get("drinks", [])), sleeps=list(raw.get("sleeps", [])))
        for d in log.drinks:
            d["time"] = _local_iso(d["time"])
            float(d["mg"])
        for s in log.sleeps:
            s["start"] = _local_iso(s["start"])
            if s["end"] is not None:
                s["end"] = _local_iso(s["end"])
        raw_settings = raw.get("settings")
        defaults, kept = Settings(), {}
        for k, v in (raw_settings if isinstance(raw_settings, dict) else {}).items():
            if k not in Settings.__dataclass_fields__:
                continue  # written by a newer or older Somnowl
            want = getattr(defaults, k)
            if k == "window_pos":
                v = v if isinstance(v, list) and len(v) == 2 and all(type(c) is int for c in v) else None
            elif k == "my_drinks":
                v = [p for p in v if _good_preset(p)] if isinstance(v, list) else []
            elif not isinstance(v, (int, float) if type(want) is float else type(want)):
                continue
            if k in ("usual_bedtime", "usual_wake"):
                ok = 0 <= v < 24  # only valid as a pair: the combined check below resets both
            else:
                ok = Settings(**{k: v}).check() is None
            if ok:
                kept[k] = v
        log.settings = Settings(**kept)
        if log.settings.check():  # each value fine alone, e.g. bedtime + wake give a 1 h night
            log.settings.usual_bedtime, log.settings.usual_wake = defaults.usual_bedtime, defaults.usual_wake
        return log

    def save(self, path: Path | None = None) -> None:
        path = path or data_dir() / "log.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"drinks": self.drinks, "sleeps": self.sleeps,
                       "settings": asdict(self.settings)}, f, indent=2)
            f.flush()
            os.fsync(f.fileno())  # else a power cut can leave an empty log.json after replace()
        tmp.replace(path)

    def export_csv(self, path: Path) -> None:
        """Two sections in one file, split by a blank line: drinks (time,label,mg), then
        sleeps (start,end; end is empty while still asleep). Times are local ISO 8601."""
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time", "label", "mg"])
            for d in sorted(self.drinks, key=lambda d: d["time"]):
                w.writerow([d["time"], d.get("label", ""), f"{float(d['mg']):g}"])
            w.writerow([])
            w.writerow(["start", "end"])
            for s in sorted(self.sleeps, key=lambda s: s["start"]):
                w.writerow([s["start"], s["end"] or ""])

    # ---- events ------------------------------------------------------
    def add_drink(self, mg: float, label: str, when: datetime | None = None) -> None:
        self.drinks.append({"time": (when or datetime.now()).isoformat(timespec="seconds"),
                            "mg": mg, "label": label})

    def delete_drink(self, index: int) -> None:
        del self.drinks[index]

    def _newest(self) -> str | None:
        """Kind of the newest event: 'drink', 'sleep' or 'wake'; None if there's nothing."""
        t = datetime.fromisoformat
        drink_t = t(self.drinks[-1]["time"]) if self.drinks else None
        last = self.sleeps[-1] if self.sleeps else None
        sleep_t = t(last["end"] or last["start"]) if last else None
        if drink_t is None and sleep_t is None:
            return None
        if sleep_t is None or (drink_t is not None and drink_t >= sleep_t):
            return "drink"
        return "wake" if last["end"] else "sleep"

    def undo(self) -> str | None:
        """Revert the newest event: 'drink', 'sleep' or 'wake'; None if there's nothing."""
        kind = self._newest()
        if kind == "drink":
            self.drinks.pop()
        elif kind == "wake":
            self.sleeps[-1]["end"] = None
        elif kind == "sleep":
            self.sleeps.pop()
        return kind

    def last_entry(self) -> tuple[str, datetime] | None:
        """(short label, time) of the entry undo() would revert, for 'Undo: Espresso 14:02'."""
        kind = self._newest()
        if kind == "drink":
            d = self.drinks[-1]
            return short_label(d.get("label") or f"{float(d['mg']):g} mg"), datetime.fromisoformat(d["time"])
        if kind == "wake":
            return "Wake-up", datetime.fromisoformat(self.sleeps[-1]["end"])
        if kind == "sleep":
            return "Bedtime", datetime.fromisoformat(self.sleeps[-1]["start"])
        return None

    def recent_drinks(self, n: int = 3) -> list[tuple[str, float]]:
        """The n most recent distinct (label, mg) drinks, newest first."""
        out: list[tuple[str, float]] = []
        for d in reversed(self.drinks):
            item = (d.get("label") or "Custom", float(d["mg"]))
            if item not in out:
                out.append(item)
                if len(out) == n:
                    break
        return out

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
            sleep=calibrate(s.usual_bedtime, s.usual_wake, SleepParams(skewed=s.skewed_circadian)),
            caffeine=CaffeineParams(half_life=s.caffeine_half_life_h, body_mass=s.body_mass_kg,
                                    tolerance=s.caffeine_tolerance),
        )

    def nights(self) -> list[tuple[datetime, datetime]]:
        """Finished main sleeps (start, end), oldest first. Naps (< NAP_MAX_H) aren't nights."""
        t = datetime.fromisoformat
        return sorted((t(x["start"]), t(x["end"])) for x in self.sleeps
                      if x["end"] and (t(x["end"]) - t(x["start"])).total_seconds() >= NAP_MAX_H * 3600)

    def suggest_schedule(self, min_nights: int = 3, last_n: int = 14) -> tuple[float, float] | None:
        """(usual bedtime, usual wake) in hours: medians of the last `last_n` logged
        main nights, or None with fewer than `min_nights`. Naps (< NAP_MAX_H) are
        ignored. Only a suggestion for Settings; nothing is changed here."""
        nights = self.nights()[-last_n:]
        if len(nights) < min_nights:
            return None
        clock = lambda d: d.hour + d.minute / 60
        # shortcut: fixed windows (bedtime 12:00-36:00, wake -06:00-18:00) instead of
        # circular stats; wrong only for people who go to bed before noon or wake after 18:00.
        bed = median((clock(a) - 12) % 24 + 12 for a, _ in nights)
        wake = median((clock(b) + 6) % 24 - 6 for _, b in nights)
        return round(bed % 24, 2), round(wake % 24, 2)

    def to_model(self, now: datetime, ref: datetime) -> tuple[list[tuple[float, float]], list[Dose]]:
        """Sleep intervals and doses in hours since `ref` (a midnight)."""
        h = lambda iso: (datetime.fromisoformat(iso) - ref).total_seconds() / 3600
        now_h = (now - ref).total_seconds() / 3600
        # Only the window the model simulates matters; parsing a year of log every 30 s doesn't.
        # Local ISO strings compare like the times they hold.
        since = (ref - timedelta(days=1)).isoformat()
        schedule = [(h(x["start"]), h(x["end"]) if x["end"] else now_h + 1e6)
                    for x in self.sleeps if x["end"] is None or x["end"] >= since]
        # Before the first logged night (or with no log at all) assume the
        # usual schedule, so a fresh install doesn't think you've been awake
        # for days. A usual-night that would include "now" is skipped: if
        # you're clicking the owl, you're awake.
        cutoff = min((start for start, _ in schedule), default=now_h)  # logged nights in the window
        s = self.settings
        sleep_len = (s.usual_wake - s.usual_bedtime) % 24
        day = 0
        while (start := day * 24 + s.usual_bedtime - 24) < cutoff:
            end = start + sleep_len
            if end <= cutoff:
                schedule.append((start, end))
            day += 1
        schedule.sort()
        doses = [Dose(h(d["time"]), float(d["mg"]), d.get("label", "")) for d in self.drinks
                 if d["time"] >= since]
        return schedule, doses


def reference_midnight(now: datetime, days_back: int = 7) -> datetime:
    return (now - timedelta(days=days_back)).replace(hour=0, minute=0, second=0, microsecond=0)
