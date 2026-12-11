"""Check duration, local clock and wet-spell behavior independently of bit masks."""
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np

from outdoor_windows import DATES, START, local_slots, spells, window_counts


class OutdoorWindowsTests(unittest.TestCase):
    def test_each_four_hour_weather_pattern(self):
        # All 4^4 arrangements of dry, weak rain, heavier rain and cold, surrounded
        # by unsuitable hours. Compare against a direct sliding-window definition.
        patterns = np.indices((4,)*4).reshape(4, -1).T
        u = np.full((len(patterns), 15), 8.)
        u[:, :4] = np.where(patterns == 3, 8., 20.)
        rain = np.zeros_like(u)
        rain[:, :4] = np.choose(patterns, [0.0, 0.1, 0.5, 0.1])
        valid = np.ones_like(rain, dtype=bool)
        sun = valid.copy()
        sun[:, 3] = False
        dummy = np.zeros(len(u))
        got = window_counts(u, rain, valid, sun, dummy, dummy, dummy)
        for n in (2, 3, 4):
            for row, pattern in enumerate(patterns):
                for daytime in (False, True):
                    windows = [pattern[i:i+n] for i in range(5-n)
                               if not daytime or sun[row, i:i+n].all()]
                    for mode in ("thermal", "dry", "shower", "light"):
                        def acceptable(w):
                            if mode == "thermal":
                                return bool((w != 3).all())
                            if mode == "dry":
                                return bool((w == 0).all())
                            if mode == "light":
                                return bool((w < 2).all())
                            return ((w < 2).all() and 2 * np.sum(w == 0) >= n
                                    and not np.any((w[1:] == 1) & (w[:-1] == 1)))
                        prefix = ("sun" if mode == "shower" else f"sun_{mode}") if daytime else mode
                        self.assertEqual(any(acceptable(w) for w in windows), got[f"{prefix}{n}"][row])

    def test_whole_day_validity_and_spells(self):
        u = np.full((8, 15), 20.)
        v = np.ones_like(u, dtype=bool)
        v[0, 0] = False
        blank = np.zeros(8)
        got = window_counts(u, np.zeros_like(u), v, v, blank, blank, blank)
        self.assertFalse(got["complete"][0])
        self.assertFalse(got["shower2"][0])
        np.testing.assert_array_equal(spells(np.array([1,1,0,1,1,1,1,0], dtype=bool)), [0,0,0,1,1,1,1,0])

    def test_clock_overlap(self):
        for zone, date in (("Asia/Kathmandu","2024-02-29"), ("Asia/Kolkata","2006-01-01"),
                           ("Asia/Tehran","2018-07-12"), ("Asia/Tehran","2025-07-12"),
                           ("America/Los_Angeles","2024-03-10"), ("Asia/Colombo","2006-04-14")):
            with self.subTest(zone=zone, date=date):
                indices, fractions, *_ = local_slots(zone)
                day = DATES.get_loc(date)
                for i, hour in enumerate(range(7, 22)):
                    clock = datetime.fromisoformat(f"{date}T{hour:02}:00").replace(tzinfo=ZoneInfo(zone))
                    utc = clock.astimezone(timezone.utc).replace(tzinfo=None)
                    minutes = (utc-START.to_pydatetime()).total_seconds()/60
                    self.assertEqual(indices[day, i], minutes//60)
                    self.assertEqual(0 if fractions is None else fractions[day, i], minutes%60/60)


if __name__ == "__main__":
    unittest.main()
