"""Hourly UTCI and exposure scoring for the 2006-2025 city ranking."""

import numpy as np
import thermofeel as tf


def penalties(utci, lower=9, upper=26):
    """Return cold and heat points per hour, including the two linear tails."""
    cold = np.maximum((lower - utci) / (lower + 13), 0)
    cold = np.where(utci < -13, 1 + (-13 - utci) / 14, cold)
    cold = np.where(utci < -27, 2 + (-27 - utci) / 13, cold)
    heat = np.maximum((utci - upper) / (32 - upper), 0)
    heat = np.where(utci > 32, 1 + (utci - 32) / 6, heat)
    return cold, np.where(utci > 38, 2 + (utci - 38) / 8, heat)


LI13_MEASURES = ["cold13_sum", "below13_hours", "in13_26_hours", "added_penalty_9_to_13"]


def li13_cold(utci):
    """Hourly cold-penalty magnitude, including the unbounded tail."""
    cold = np.maximum((13 - utci) / 13, 0)
    cold = np.where(utci < -13, 2 + (-13 - utci) / 14, cold)
    return np.where(utci < -27, 3 + (-27 - utci) / 13, cold)


def li13_measures(air, dewpoint, wind_u, wind_v, radiant):
    _, _, utci, valid = thermal_interval(air, dewpoint, wind_u, wind_v, radiant)
    cold = li13_cold(utci)
    return (np.where(valid, cold, 0), valid & (utci < 13), valid & (utci >= 13) & (utci <= 26),
            np.where(valid & (utci >= 9) & (utci < 13), cold, 0))


def local_window(times, timezone):
    """Assign each UTC interval its overlap in hours and its local calendar month."""
    local = times.tz_localize("UTC").tz_convert(timezone)
    start = local.hour.to_numpy() + local.minute.to_numpy() / 60
    overlap = np.maximum(0, np.minimum(start + 1, 22) - np.maximum(start, 7))
    month = (local.year.to_numpy() - 2006) * 12 + local.month.to_numpy() - 1
    take = (overlap > 0) & (month >= 0) & (month < 240)
    return take, overlap[take], month[take]


MEASURES = [
    "target_hours",
    "valid_hours",
    "cold_sum",
    "heat_sum",
    "cool_hours",
    "warm_hours",
    "comfortable_hours",
    "cold_rain_hours",
    "rain_valid",
    "calm_hours",
]


def thermal_interval(air, dewpoint, wind_u, wind_v, radiant):
    """Convert meteorological endpoints and interval-mean radiant temperature to UTCI."""
    temp = (air[:-1] + air[1:]) * 0.5
    dew = np.minimum(temp, (dewpoint[:-1] + dewpoint[1:]) * 0.5)
    speed = 0.5 * np.hypot(wind_u[:-1] + wind_u[1:], wind_v[:-1] + wind_v[1:])
    vapor = tf.calculate_saturation_vapour_pressure(dew.astype(float) + 273.15)
    radiant = radiant.astype(float)
    difference = radiant - 273.15 - temp
    valid = (
        (temp >= -50)
        & (temp <= 50)
        & (speed <= 17)
        & (vapor <= 50)
        & (difference >= -30)
        & (difference <= 70)
    )
    utci = (
        tf.calculate_utci(
            temp.astype(float) + 273.15,
            np.maximum(0.5, speed.astype(float)),
            radiant,
            ehPa=vapor,
        )
        - 273.15
    )
    valid &= np.isfinite(utci)
    return temp, speed, utci, valid


SEASONAL_MEASURES = [
    "cold18_sum", "heat23_sum", "below18_hours", "above23_hours",
    "air_degree_hours", "air_hours", "utci_valid_hours",
]


def seasonal_measures(air, dewpoint, wind_u, wind_v, radiant):
    temp, _, utci, valid = thermal_interval(air, dewpoint, wind_u, wind_v, radiant)
    cold, heat = penalties(utci, lower=18, upper=23)
    finite_air = np.isfinite(temp)
    return (np.where(valid, cold, 0), np.where(valid, heat, 0),
            valid & (utci < 18), valid & (utci > 23),
            np.where(finite_air, temp, 0), finite_air, valid)


def hourly_measures(air, dewpoint, wind_u, wind_v, precipitation, snow, radiant):
    """Aggregate UTCI, calm wind and liquid precipitation from hourly inputs."""
    temp, speed, utci, valid = thermal_interval(air, dewpoint, wind_u, wind_v, radiant)
    cold, heat = penalties(utci)
    rain = np.maximum(0, precipitation[1:] - snow[1:])
    rain_valid = valid & np.isfinite(rain)
    return (
        np.ones_like(temp),
        valid,
        np.where(valid, cold, 0),
        np.where(valid, heat, 0),
        valid & (utci < 9),
        valid & (utci > 26),
        valid & (utci >= 9) & (utci <= 26),
        rain_valid & (utci < 9) & (rain >= 0.1 - 1e-6),
        rain_valid,
        valid & (speed < 0.5),
    )
