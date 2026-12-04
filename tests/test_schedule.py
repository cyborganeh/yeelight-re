from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from yeelight_re.schedule import (
    ACTION_OFF,
    ACTION_ON,
    DAY_LABELS,
    DEFAULT_GRACE,
    EVERY_DAY,
    WEEKEND,
    WORKDAYS,
    Schedule,
    ScheduleStore,
    describe_days,
    format_hhmm,
    normalize_days,
    parse_hhmm,
)

# 2026-12-04 is a Friday (weekday 4).
FRIDAY = datetime(2026, 12, 4, 6, 30, 0)
SATURDAY = datetime(2026, 12, 5, 6, 30, 0)


class TimeParsingTests(unittest.TestCase):
    def test_parse(self) -> None:
        self.assertEqual(parse_hhmm("06:30"), (6, 30))
        self.assertEqual(parse_hhmm("6:05"), (6, 5))
        self.assertEqual(parse_hhmm(" 23.59 "), (23, 59))

    def test_parse_rejects(self) -> None:
        for bad in ("", "24:00", "6:60", "abc", "0630", "-1:00"):
            with self.assertRaises(ValueError):
                parse_hhmm(bad)

    def test_format(self) -> None:
        self.assertEqual(format_hhmm(6, 5), "06:05")
        self.assertEqual(format_hhmm(23, 59), "23:59")

    def test_normalize_days(self) -> None:
        self.assertEqual(normalize_days([4, 0, 4]), (0, 4))
        self.assertEqual(normalize_days(EVERY_DAY), EVERY_DAY)
        with self.assertRaises(ValueError):
            normalize_days([])
        with self.assertRaises(ValueError):
            normalize_days([7])

    def test_describe_days(self) -> None:
        self.assertEqual(describe_days(EVERY_DAY), "setiap hari")
        self.assertEqual(describe_days(WORKDAYS), "hari kerja")
        self.assertEqual(describe_days(WEEKEND), "akhir pekan")
        self.assertEqual(describe_days([4, 0, 2]), "Sen, Rab, Jum")
        self.assertEqual(len(DAY_LABELS), 7)


class ScheduleTests(unittest.TestCase):
    def test_defaults_and_validation(self) -> None:
        schedule = Schedule(at="7:5")
        self.assertEqual(schedule.at, "07:05")
        self.assertEqual(schedule.action, ACTION_ON)
        self.assertTrue(schedule.enabled)
        self.assertEqual(schedule.days, EVERY_DAY)
        with self.assertRaises(ValueError):
            Schedule(at="25:00")
        with self.assertRaises(ValueError):
            Schedule(action="dim")
        with self.assertRaises(ValueError):
            Schedule(days=())

    def test_clamps(self) -> None:
        schedule = Schedule(brightness=0, ct=9000, fade=-5)
        self.assertEqual(schedule.brightness, 1)
        self.assertEqual(schedule.ct, 6500)
        self.assertEqual(schedule.fade, 0)

    def test_next_run_same_day(self) -> None:
        schedule = Schedule(at="07:00", days=(4,))  # Friday only
        self.assertEqual(schedule.next_run(FRIDAY), datetime(2026, 12, 4, 7, 0))

    def test_next_run_rolls_to_next_matching_day(self) -> None:
        schedule = Schedule(at="07:00", days=(4,))
        self.assertEqual(schedule.next_run(SATURDAY), datetime(2026, 12, 11, 7, 0))

    def test_next_run_none_when_disabled(self) -> None:
        self.assertIsNone(Schedule(at="07:00", enabled=False).next_run(FRIDAY))

    def test_is_due_window(self) -> None:
        schedule = Schedule(at="06:30")
        self.assertTrue(schedule.is_due(FRIDAY))
        self.assertTrue(schedule.is_due(datetime(2026, 12, 4, 6, 31, 59)))
        self.assertFalse(schedule.is_due(datetime(2026, 12, 4, 6, 32, 1)))
        self.assertFalse(schedule.is_due(datetime(2026, 12, 4, 6, 29, 59)))

    def test_is_due_respects_days_and_last_run(self) -> None:
        weekday_only = Schedule(at="06:30", days=WORKDAYS)
        self.assertFalse(weekday_only.is_due(SATURDAY))
        ran = Schedule(at="06:30", last_run="2026-12-04")
        self.assertFalse(ran.is_due(FRIDAY))

    def test_is_due_custom_grace(self) -> None:
        schedule = Schedule(at="06:30")
        late = datetime(2026, 12, 4, 6, 35, 0)
        self.assertFalse(schedule.is_due(late))
        self.assertTrue(schedule.is_due(late, grace=600))
        self.assertEqual(DEFAULT_GRACE, 120)

    def test_commands_on(self) -> None:
        schedule = Schedule(at="06:30", action=ACTION_ON, brightness=40, ct=2700, fade=5000)
        self.assertEqual(
            schedule.commands(),
            [
                ("set_power", ["on", "smooth", 5000]),
                ("set_bright", [40, "smooth", 5000]),
                ("set_ct_abx", [2700, "smooth", 5000]),
            ],
        )

    def test_commands_off(self) -> None:
        schedule = Schedule(at="23:00", action=ACTION_OFF, fade=800)
        self.assertEqual(schedule.commands(), [("set_power", ["off", "smooth", 800])])

    def test_describe(self) -> None:
        self.assertEqual(
            Schedule(at="6:30", days=WORKDAYS, brightness=30, ct=2700).describe(),
            "06:30 hari kerja · nyalakan 30% · 2700 K",
        )
        self.assertEqual(
            Schedule(at="23:00", action=ACTION_OFF, label="Malam").describe(),
            "Malam: 23:00 setiap hari · padamkan lampu",
        )

    def test_roundtrip_dict(self) -> None:
        original = Schedule(at="21:15", days=WEEKEND, brightness=15, ct=1900, label="Film")
        clone = Schedule.from_dict(json.loads(json.dumps(original.to_dict())))
        self.assertEqual(clone, original)
        with self.assertRaises(ValueError):
            Schedule.from_dict({"at": "99:99"})
        with self.assertRaises(ValueError):
            Schedule.from_dict("nope")  # type: ignore[arg-type]


class ScheduleStoreTests(unittest.TestCase):
    def test_add_remove_toggle(self) -> None:
        store = ScheduleStore()
        late = store.add(Schedule(at="22:00", action=ACTION_OFF))
        early = store.add(Schedule(at="06:00"))
        self.assertEqual([item.at for item in store], ["06:00", "22:00"])
        toggled = store.toggle(late.id)
        assert toggled is not None
        self.assertFalse(toggled.enabled)
        self.assertTrue(store.remove(early.id))
        self.assertFalse(store.remove("missing"))
        self.assertEqual(len(store), 1)

    def test_due_marks_and_fires_once(self) -> None:
        store = ScheduleStore()
        schedule = store.add(Schedule(at="06:30"))
        fired = store.due(FRIDAY)
        self.assertEqual([item.id for item in fired], [schedule.id])
        self.assertEqual(fired[0].last_run, "2026-12-04")
        self.assertEqual(store.due(FRIDAY), [])
        # Next Friday it fires again.
        self.assertEqual(len(store.due(datetime(2026, 12, 11, 6, 30))), 1)

    def test_due_skips_disabled(self) -> None:
        store = ScheduleStore()
        store.add(Schedule(at="06:30", enabled=False))
        self.assertEqual(store.due(FRIDAY), [])

    def test_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "schedules.json"
            store = ScheduleStore(path)
            store.add(Schedule(at="06:30", days=WORKDAYS, label="Bangun"))
            store.add(Schedule(at="23:00", action=ACTION_OFF))
            store.due(FRIDAY)

            reloaded = ScheduleStore(path).load()
            self.assertEqual(len(reloaded), 2)
            self.assertEqual(reloaded.items[0].label, "Bangun")
            self.assertEqual(reloaded.items[0].last_run, "2026-12-04")

            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["version"], 1)
            self.assertEqual(len(payload["schedules"]), 2)

    def test_load_tolerates_garbage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "schedules.json"
            path.write_text("{not json", encoding="utf-8")
            self.assertEqual(len(ScheduleStore(path).load()), 0)
            path.write_text(
                json.dumps({"schedules": [{"at": "bad"}, {"at": "07:00"}]}),
                encoding="utf-8",
            )
            store = ScheduleStore(path).load()
            self.assertEqual(len(store), 1)
            self.assertEqual(store.items[0].at, "07:00")

    def test_no_path_is_memory_only(self) -> None:
        store = ScheduleStore()
        store.add(Schedule(at="07:00"))
        store.save()  # tidak boleh meledak


if __name__ == "__main__":
    unittest.main()
