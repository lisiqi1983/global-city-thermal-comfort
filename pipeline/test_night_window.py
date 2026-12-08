"""Check real local clock minutes independently of the hourly overlap algorithm."""
import unittest
from collections import Counter
from datetime import timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd
from night_window import night_window


class NightClockTests(unittest.TestCase):
    def test_local_clock_minutes(self):
        # Include fractional offsets, jumps inside a UTC hour, midnight DST, and both study edges.
        for zone, day in [("Asia/Kathmandu","2024-02-29"), ("America/St_Johns","2006-10-28"),
                          ("America/New_York","2024-11-02"), ("America/New_York","2024-03-09"),
                          ("Australia/Lord_Howe","2024-04-06"), ("America/Santiago","2019-09-07"),
                          ("Pacific/Auckland","2005-12-31"), ("Pacific/Honolulu","2025-12-31")]:
            with self.subTest(zone=zone, day=day):
                times = pd.date_range(day, periods=72, freq="h")
                indices, hours, months = night_window(times, zone)
                actual = Counter()
                for idx, amount, month in zip(indices, hours, months):
                    actual[int(idx), int(month)] += round(amount*60)
                expected = Counter()
                tz = ZoneInfo(zone)
                for i,t in enumerate(times):
                    utc = t.to_pydatetime().replace(tzinfo=timezone.utc)
                    for minute in range(60):
                        local = (utc + timedelta(minutes=minute)).astimezone(tz)
                        if local.hour >= 20 or local.hour < 2:
                            evening = local.date() - timedelta(days=int(local.hour < 2))
                            if 2006 <= evening.year <= 2025:
                                expected[i, (evening.year-2006)*12+evening.month-1] += 1
                self.assertEqual(actual, expected)
