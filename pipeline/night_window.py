"""Map UTC exposure intervals to local evenings and their reporting months."""
import numpy as np
import pandas as pd


def evening_month(local):
    evening = local - pd.Timedelta(hours=12)
    return (evening.year.to_numpy() - 2006) * 12 + evening.month.to_numpy() - 1


def night_window(times, zone):
    """Return UTC interval indices, real overlap hours and the month of the evening's start."""
    utc = times.tz_localize("UTC")
    local = utc.tz_convert(zone).tz_localize(None)
    start = local.hour.to_numpy() * 60 + local.minute.to_numpy()
    # The second interval extends beyond midnight for offsets such as UTC+05:45.
    minutes = np.maximum(0, np.minimum(start + 60, 120) - start)
    minutes += np.maximum(0, np.minimum(start + 60, 1560) - np.maximum(start, 1200))
    month = evening_month(local)
    # Treat a clock transition inside a UTC hour piecewise. IANA offsets and transitions
    # in these cities during 2006–2025 have minute precision.
    last = (utc + pd.Timedelta(minutes=59)).tz_convert(zone).tz_localize(None)
    changed = last != local + pd.Timedelta(minutes=59)
    take = (minutes > 0) & (month >= 0) & (month < 240) & ~changed
    indices, hours, months = np.flatnonzero(take), minutes[take] / 60, month[take]
    for i in np.flatnonzero(changed):
        ticks = pd.date_range(utc[i], periods=60, freq="min").tz_convert(zone).tz_localize(None)
        selected = ticks[(ticks.hour >= 20) | (ticks.hour < 2)]
        groups, counts = np.unique(evening_month(selected), return_counts=True)
        for group, count in zip(groups, counts):
            if 0 <= group < 240:
                indices = np.append(indices, i)
                hours = np.append(hours, count / 60)
                months = np.append(months, group)
    return indices, hours, months
