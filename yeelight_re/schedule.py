"""Jadwal (alarm) lokal: nyalakan atau padamkan lampu pada jam tertentu.

Semua logika di sini murni Python (tanpa I/O jaringan) supaya bisa diuji dan
dipakai ulang oleh GUI. Jadwal disimpan di aplikasi, bukan di firmware: bulb
hanya mendukung hitung mundur mati (``cron_add`` tipe 0), bukan jadwal nyala.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Iterable, Iterator, Sequence

DAY_LABELS = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
EVERY_DAY: tuple[int, ...] = (0, 1, 2, 3, 4, 5, 6)
WORKDAYS: tuple[int, ...] = (0, 1, 2, 3, 4)
WEEKEND: tuple[int, ...] = (5, 6)

ACTION_ON = "on"
ACTION_OFF = "off"
ACTIONS = (ACTION_ON, ACTION_OFF)

#: Toleransi (detik) agar jadwal tetap terpicu walau tick aplikasi meleset.
DEFAULT_GRACE = 120


def parse_hhmm(text: str) -> tuple[int, int]:
    """``"6:30"`` / ``"06:30"`` -> ``(6, 30)``."""
    raw = str(text).strip().replace(".", ":")
    if ":" not in raw:
        raise ValueError("jam harus dalam format HH:MM")
    hour_text, minute_text = raw.split(":", 1)
    try:
        hour = int(hour_text)
        minute = int(minute_text)
    except ValueError as exc:
        raise ValueError("jam harus dalam format HH:MM") from exc
    if not 0 <= hour <= 23:
        raise ValueError("jam harus 0-23")
    if not 0 <= minute <= 59:
        raise ValueError("menit harus 0-59")
    return hour, minute


def format_hhmm(hour: int, minute: int) -> str:
    return f"{int(hour):02d}:{int(minute):02d}"


def normalize_days(days: Iterable[int]) -> tuple[int, ...]:
    cleaned: set[int] = set()
    for day in days:
        value = int(day)
        if not 0 <= value <= 6:
            raise ValueError("hari harus 0 (Senin) sampai 6 (Minggu)")
        cleaned.add(value)
    if not cleaned:
        raise ValueError("pilih minimal satu hari")
    return tuple(sorted(cleaned))


def describe_days(days: Sequence[int]) -> str:
    picked = set(days)
    if picked == set(EVERY_DAY):
        return "setiap hari"
    if picked == set(WORKDAYS):
        return "hari kerja"
    if picked == set(WEEKEND):
        return "akhir pekan"
    return ", ".join(DAY_LABELS[day] for day in sorted(picked))


@dataclass(frozen=True)
class Schedule:
    """Satu baris jadwal, mis. "06:30 setiap hari: nyalakan 60% 4000 K"."""

    at: str = "06:30"
    action: str = ACTION_ON
    days: tuple[int, ...] = EVERY_DAY
    brightness: int = 60
    ct: int = 4000
    fade: int = 3000
    enabled: bool = True
    label: str = ""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    last_run: str = ""

    def __post_init__(self) -> None:
        hour, minute = parse_hhmm(self.at)
        object.__setattr__(self, "at", format_hhmm(hour, minute))
        if self.action not in ACTIONS:
            raise ValueError("aksi harus 'on' atau 'off'")
        object.__setattr__(self, "days", normalize_days(self.days))
        object.__setattr__(self, "brightness", max(1, min(100, int(self.brightness))))
        object.__setattr__(self, "ct", max(1700, min(6500, int(self.ct))))
        object.__setattr__(self, "fade", max(0, min(60_000, int(self.fade))))
        object.__setattr__(self, "enabled", bool(self.enabled))
        object.__setattr__(self, "label", str(self.label).strip()[:40])
        if not self.id:
            object.__setattr__(self, "id", uuid.uuid4().hex[:8])

    # ---------------------------------------------------------------- helpers

    @property
    def time_of_day(self) -> time:
        hour, minute = parse_hhmm(self.at)
        return time(hour, minute)

    def matches(self, day: date) -> bool:
        return day.weekday() in self.days

    def next_run(self, now: datetime) -> datetime | None:
        """Waktu berikutnya jadwal ini menyala, atau ``None`` bila nonaktif."""
        if not self.enabled:
            return None
        today = now.date()
        for offset in range(8):
            candidate_day = today + timedelta(days=offset)
            if not self.matches(candidate_day):
                continue
            candidate = datetime.combine(candidate_day, self.time_of_day)
            if candidate > now:
                return candidate
        return None

    def is_due(self, now: datetime, grace: int = DEFAULT_GRACE) -> bool:
        """True bila jadwal harus dijalankan sekarang dan belum jalan hari ini."""
        if not self.enabled or not self.matches(now.date()):
            return False
        if self.last_run == now.date().isoformat():
            return False
        scheduled = datetime.combine(now.date(), self.time_of_day)
        delta = (now - scheduled).total_seconds()
        return 0 <= delta <= max(1, int(grace))

    def marked_run(self, now: datetime) -> "Schedule":
        return replace(self, last_run=now.date().isoformat())

    def commands(self) -> list[tuple[str, list[Any]]]:
        """Perintah JSON-RPC yang dikirim saat jadwal terpicu."""
        fade = self.fade
        if self.action == ACTION_OFF:
            return [("set_power", ["off", "smooth", fade])]
        return [
            ("set_power", ["on", "smooth", fade]),
            ("set_bright", [self.brightness, "smooth", fade]),
            ("set_ct_abx", [self.ct, "smooth", fade]),
        ]

    def describe(self) -> str:
        clock = self.at
        days = describe_days(self.days)
        if self.action == ACTION_OFF:
            action = "padamkan lampu"
        else:
            action = f"nyalakan {self.brightness}% · {self.ct} K"
        prefix = f"{self.label}: " if self.label else ""
        return f"{prefix}{clock} {days} · {action}"

    # ------------------------------------------------------------ serialisasi

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "at": self.at,
            "action": self.action,
            "days": list(self.days),
            "brightness": self.brightness,
            "ct": self.ct,
            "fade": self.fade,
            "enabled": self.enabled,
            "label": self.label,
            "last_run": self.last_run,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Schedule":
        if not isinstance(data, dict):
            raise ValueError("jadwal harus berupa objek")
        return cls(
            id=str(data.get("id") or ""),
            at=str(data.get("at") or ""),
            action=str(data.get("action") or ACTION_ON),
            days=tuple(data.get("days") or EVERY_DAY),
            brightness=int(data.get("brightness", 60)),
            ct=int(data.get("ct", 4000)),
            fade=int(data.get("fade", 3000)),
            enabled=bool(data.get("enabled", True)),
            label=str(data.get("label") or ""),
            last_run=str(data.get("last_run") or ""),
        )


class ScheduleStore:
    """Daftar jadwal + penyimpanan JSON opsional."""

    def __init__(self, path: str | os.PathLike[str] | None = None) -> None:
        self.path = Path(path) if path is not None else None
        self._items: list[Schedule] = []

    # ------------------------------------------------------------------ list

    def __iter__(self) -> Iterator[Schedule]:
        return iter(self._items)

    def __len__(self) -> int:
        return len(self._items)

    @property
    def items(self) -> tuple[Schedule, ...]:
        return tuple(self._items)

    def add(self, schedule: Schedule) -> Schedule:
        self._items.append(schedule)
        self._sort()
        self.save()
        return schedule

    def remove(self, schedule_id: str) -> bool:
        for index, item in enumerate(self._items):
            if item.id == schedule_id:
                del self._items[index]
                self.save()
                return True
        return False

    def toggle(self, schedule_id: str) -> Schedule | None:
        for index, item in enumerate(self._items):
            if item.id == schedule_id:
                updated = replace(item, enabled=not item.enabled)
                self._items[index] = updated
                self.save()
                return updated
        return None

    def _sort(self) -> None:
        self._items.sort(key=lambda item: (item.at, item.id))

    # --------------------------------------------------------------- persist

    def load(self) -> "ScheduleStore":
        if self.path is None or not self.path.exists():
            return self
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return self
        raw_items = payload.get("schedules", []) if isinstance(payload, dict) else []
        items: list[Schedule] = []
        for raw in raw_items:
            try:
                items.append(Schedule.from_dict(raw))
            except (TypeError, ValueError):
                continue
        self._items = items
        self._sort()
        return self

    def save(self) -> None:
        if self.path is None:
            return
        payload = {
            "version": 1,
            "schedules": [item.to_dict() for item in self._items],
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(self.path.suffix + ".tmp")
            tmp.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            os.replace(tmp, self.path)
        except OSError:
            pass

    # ------------------------------------------------------------------ fire

    def due(self, now: datetime, grace: int = DEFAULT_GRACE) -> list[Schedule]:
        """Jadwal yang harus jalan sekarang; menandai ``last_run`` dan menyimpan."""
        fired: list[Schedule] = []
        changed = False
        for index, item in enumerate(self._items):
            if item.is_due(now, grace):
                updated = item.marked_run(now)
                self._items[index] = updated
                fired.append(updated)
                changed = True
        if changed:
            self.save()
        return fired
