"""Unit checks for the comfort outlook. No hourly archive required."""
import unittest

import numpy as np
import pandas as pd

import comfort_outlook as co


class ComfortOutlookTests(unittest.TestCase):
    def test_all_daytime_patterns(self):
        patterns = (np.arange(2**15)[:, None] & (1 << np.arange(15))) > 0
        for n in (3, 4):
            expected = np.lib.stride_tricks.sliding_window_view(patterns, n, axis=1).all(2).any(1)
            np.testing.assert_array_equal(co.hit(patterns, n), expected)

    def test_trace_cap_and_continuous_cold(self):
        np.testing.assert_allclose(co.rain_cost(np.array([0., .1, 2.5, 8.])), [0, 0, 1, 1])
        self.assertTrue((np.diff(co.rain_cost(np.linspace(.1, 2.5, 200))) > 0).all())
        u = np.repeat(np.array([[30., 13., 6.5, 0., -7.]]).T, 15, 1)
        for cost in co.daily_costs(np.ones_like(u), u):
            np.testing.assert_allclose(cost / co.SCALE, [1, 1, 1.5, 2, 2])

    def test_flexible_start_never_wraps(self):
        # A four-hour break right at opening is unreachable from an evening booking.
        rain = np.ones((1, 15))
        rain[:, :4] = 0
        best, flex, routine = co.daily_costs(rain, np.full_like(rain, 20.))
        windows = [rain[0, i:i+4].mean() for i in range(12)]
        expected = np.mean([min(windows[max(i-2, 0):i+3]) for i in range(12)])
        np.testing.assert_allclose([best[0], flex[0], routine[0]], np.array([0, expected, 11/15])*co.SCALE)

    def test_preserve_gaps_and_cross_year_trips(self):
        valid = np.ones(len(co.MONTH), bool)
        self.assertEqual(co.TRIP_TARGET[0], len(valid) - 2)
        self.assertEqual(co.TRIP_TARGET[1:].sum(), co.TRIP_TARGET[0])
        self.assertEqual(co.TRIP_TARGET[12], co.TARGET[12] - 2)
        valid[365] = False  # Jan 1, 2007 spoils two December starts and one January start.
        starts = co.totals(co.trip_count(valid) == 3, co.MONTH[:-2])
        np.testing.assert_array_equal((co.TRIP_TARGET-starts)[[0, 12, 1]], [3, 2, 1])

    def test_opportunity_variants(self):
        # Three days of exactly four suitable hours spanning both comfort boundaries.
        u = np.full((3, 15), 35.)
        u[:, :4] = [13., 20., 26., 20.]
        rain = np.zeros_like(u)
        snow = np.zeros_like(u)
        snow[:, 0] = 1.
        sun = np.ones_like(u, dtype=bool)
        sun[:, 3] = False

        def rates():
            result = co.trip_rates(u, rain, snow, sun, np.array([True]), co.totals(np.array([1]), co.MONTH[:1]))
            return {k: v[0] for k, v in result.items()}

        r = rates()
        self.assertEqual((r["trip_3"], r["trip_2plus_sun"], r["trip_2plus_precip"]), (1, 0, 0))
        rain[:2, 0] = .2
        r = rates()
        self.assertEqual((r["trip_1"], r["trip_2plus"], r["trip_2plus_light"], r["trip_2plus_3h"]), (1, 0, 1, 1))

    def test_hourly_thermal_penalty_before_pooling(self):
        # The average of 0 and 32 degrees would appear comfortable. Both hours
        # carry a full penalty even if they each contribute only half an hour.
        u = np.array([0., 32., np.nan, 33., -1.])
        clock = np.ones(5, bool), np.array([.5, .5, 1., 1., 1.]), np.array([1, 1, 1, 2, 2])
        loss, hours, hot, cold = co.thermal_exposure(u, clock)
        np.testing.assert_allclose([loss[1], hours[1], hours[0], hot[0], cold[0]], [1, 1, 3, 1, 1])
        w = np.array([.8, .2])
        n = np.array([100., 87.5])
        penalty = np.array([25., 15.])
        rate = (w @ penalty) / (w @ n)
        self.assertAlmostEqual(w @ co.local_heat(penalty, n, rate, 100.), 100 - co.SCALE*rate)

    def test_season_wrap_coverage_and_weighting(self):
        frame = pd.DataFrame(dict(city_id=1, month=np.arange(1, 13), valid_days=100, target_days=100,
                                  relocation_outdoor=[10, 20] + [99]*9 + [0]))
        frame.loc[1, "valid_days"] = 90
        result = co.toughest(frame)
        self.assertEqual(result.loc[1, "tough_start"], 12)
        self.assertAlmostEqual(result.loc[1, "tough_outdoor"], 2800/290)
        frame.loc[6, "valid_days"] = 89
        self.assertTrue(co.toughest(frame).empty)

    def test_nights_use_elapsed_time_but_local_dates(self):
        ix, frac, starts = co.night_clock("America/New_York")
        counts = np.diff(np.r_[starts, len(ix)])
        self.assertEqual(set(counts), {8, 9, 10})
        self.assertEqual(len(starts), len(co.MONTH))
        self.assertTrue((frac == 0).all())
        _, frac, _ = co.night_clock("Asia/Kathmandu")
        self.assertTrue((frac == .25).all())


if __name__ == "__main__":
    unittest.main()
