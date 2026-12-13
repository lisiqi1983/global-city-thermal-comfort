"""Compare threshold prefix sums to direct enumeration of short outings."""
import gzip
import struct
import unittest

import numpy as np

from build_custom_windows import PROJECT, counts


class CustomWindowTests(unittest.TestCase):
    def test_release_tiles(self):
        source = PROJECT / "site/custom-data/outdoor-v1"
        directory = source / "windows"
        for low in range(6, 23):
            for high in range(max(18, low+3), 31):
                self.assertTrue((directory / f"{low}-{high}.zbin").is_file())
        calendar = gzip.decompress((directory / "calendar.zbin").read_bytes())
        data = gzip.decompress((directory / "13-26.zbin").read_bytes())
        magic, lo, hi, count, periods = struct.unpack("<4sHHII", data[:16])
        self.assertEqual((magic, lo, hi, periods), (b"WIN1", 13, 26, 48))
        days = np.frombuffer(calendar, dtype="u1", offset=16).reshape(count+1, 4, 12)
        hits = np.frombuffer(data, dtype="u1", offset=16).reshape(2, 2, 2, 3, count, 4, 12)[0, 0]
        hits = hits.cumsum(axis=0, dtype="u1").cumsum(axis=1, dtype="u1").sum(axis=1)
        for i, year in enumerate(range(2006, 2026, 5)):
            ref = gzip.decompress((source / f"opportunities-{year}-{year+4}.zbin").read_bytes())
            expected = np.frombuffer(ref, dtype="<u2", offset=16).reshape(count, 12, 4)
            np.testing.assert_array_equal(np.broadcast_to(days[0, i], (count, 12)), expected[:, :, 0])
            np.testing.assert_array_equal(days[1:, i], expected[:, :, 1])
            np.testing.assert_array_equal(hits[:, :, i].transpose(1,2,0), expected[:, :, 2:])

    def test_all_bands(self):
        rng = np.random.default_rng(981)
        u = rng.uniform(4, 32, size=(32, 15))
        u[:4, :] = np.array([6, 22, 26, 30])[:, None]
        u[4, :6] = [13, 13, 26, 26.00001, 12.99999, 13.5]
        rain = rng.choice([0, 0, 0.099, 0.1, 0.49, 0.5, 1.0], size=u.shape)
        rain[:4] = 0
        valid = np.ones_like(u, dtype=bool)
        valid[-2:, -1] = False
        u[-1, -1] = np.nan
        periods = np.arange(len(u)) % 16
        observed, complete = counts(u, rain, valid, periods)
        np.testing.assert_array_equal(complete[:16], [2]*14 + [1, 1])
        for n in (2, 3, 4):
            sliding = np.lib.stride_tricks.sliding_window_view
            samples = sliding(u, n, axis=1)
            r = sliding(rain, n, axis=1)
            wet = r >= 0.1
            passes = ((r < 0.5).all(axis=2) & (wet.sum(axis=2)*2 <= n)
                      & ~(wet[:, :, 1:] & wet[:, :, :-1]).any(axis=2))
            for i, low in enumerate(np.arange(6, 22.5, .5)):
                for j, high in enumerate(np.arange(18, 30.5, .5)):
                    if high - low < 3:
                        continue
                    inside = ((samples >= low) & (samples <= high)).all(axis=2)
                    for mode, eligible in enumerate((inside, inside & passes)):
                        days = eligible.any(axis=1) & valid.all(axis=1)
                        direct = np.bincount(periods[days], minlength=48)
                        self.assertTrue(np.array_equal(observed[i, j, :, mode, n-2], direct),
                                        (low, high, n, mode))


if __name__ == "__main__":
    unittest.main()
