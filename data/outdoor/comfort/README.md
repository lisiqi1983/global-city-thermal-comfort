# Whole-day comfort data

[Annual CSV](annual.csv) · [Calendar-month CSV](monthly.csv) · [Scoring formulas and evidence](../../../OUTDOOR_METHODS.md#whole-day-comfort) · [Default outing opportunity tables](../README.md)

The annual table has 689 rows. The monthly table has 8,268 rows, one per urban area and local calendar month. Join `city_id` to [cities.csv](../../cities.csv) for the name, time zone and assessed footprint. For example, the Kunming row covers Chenggong. The monthly key also includes `month` (1–12). Each period pools local dates from 2006 through 2025. Fractions range from 0 to 1. Multiply by 100 for percentages.

## Scores and ranks

| Field | Meaning |
| --- | --- |
| `thermal_raw` | Dr. Li's 13°C thermal score before applying any floor. It can be negative. |
| `thermal_hours` | Population-weighted valid activity hours underlying `thermal_raw`. A full annual record has 109,575 hours. |
| `thermal` | Thermal score after limiting each weather grid point's period score to 0–100, then averaging over residents. |
| `travel_outdoor`, `travel` | Whole-day score with the lowest four-hour rain cost each day, before and after elevation. |
| `travel_flex_outdoor`, `travel_flex` | Corresponding scores for shifting each planned start by at most two hours. |
| `rank_travel`, `rank_travel_flex` | Ranks for the two travel schedules after elevation, within the whole period or within the calendar month. |
| `relocation_outdoor`, `relocation`, `rank_relocation` | Annual only. Whole-day score using all 15 hours of rain exposure, final score with air and elevation, and its rank. |

Rank unrounded scores from highest to lowest. Exact ties share the best rank in the tied group. Each city's rain loss before elevation is the gap between `thermal` and the chosen outdoor score. Calculate each period separately. Averaging the 12 published monthly scores can give a different result from calculating the annual score directly.

## Three-day trips

One qualifying day requires four consecutive local hours with both 13–26°C UTCI inclusive and liquid rain at or below 0.1 mm/h in every hour. In the [default opportunity tables](../README.md), the dry setting requires less than 0.1 mm/h. The trip tests here allow a numerical tolerance of 10⁻⁸ mm/h at the rain threshold.

| Field | Fraction of valid three-day starts |
| --- | --- |
| `trip_0`, `trip_1`, `trip_2`, `trip_3` | Exactly 0, 1, 2 or 3 qualifying days. The four fractions sum to one. |
| `trip_2plus` | At least two qualifying days, equal to `trip_2 + trip_3`. |
| `trip_2plus_3h` | At least two, reducing the required duration to three hours. |
| `trip_2plus_light` | At least two, raising the hourly liquid rain limit to 0.2 mm/h. |
| `trip_2plus_sun` | At least two, also requiring the sun's centre to be above the horizon at every hour's midpoint. Overcast daylight counts. |
| `trip_2plus_precip` | At least two, applying the 0.1 mm/h limit to liquid rain plus the water equivalent of snow. |

Each alternative changes just one condition. The calculation keeps the same weather grid point for all three days and then averages the fractions using population weights. Starts overlap, so nearby trips may share weather. A trip starting on 31 December stays in December even if both qualifying days fall in January. Missing dates break the sequence. The last possible start is 29 December 2025.

## Other diagnostics

These measurements and the three-day fractions add no points to either score.

| Field | Meaning |
| --- | --- |
| `hot_hours`, `cold_hours` | Fractions of valid activity hours with UTCI strictly above 32°C or strictly below 0°C. |
| `rh_below30` | Fraction of all 07:00–22:00 hours with outdoor relative humidity below 30%. Assess each weather grid point separately before weighting by population. |
| `hot_nights` | Average number of nights per year or per occurrence of the selected month when every local hourly outdoor air temperature from 22:00 through 06:00 is at least 25°C. |
| `tough_start`, `tough_outdoor` | Annual only. First month and outdoor score of the lowest-scoring three consecutive calendar months for relocation. |

**Humidity.** For each UTC interval, average the two endpoint values of 2 m air temperature and do the same for dew point. Cap dew point at air temperature. Compute `100 × eₛ(dew point) / eₛ(air temperature)` using the saturation vapour pressure over water in `thermofeel` with temperatures in kelvin. Weight by overlap with each local hour before applying the 30% threshold. All activity hours count here, including hours with unavailable UTCI. This measures dry air directly. A [controlled chamber study](https://www.jstage.jst.go.jp/article/jpa2/25/1/25_1_7/_article) tested humidity levels including 30%. It cannot establish a universal outdoor penalty or a measure of drought.

**Nights.** Use outdoor 2 m air temperature at actual whole clock hours, counting repeated clock hours and skipping those lost to a clock change. Interpolate linearly between neighbouring UTC observations for fractional offsets. Assign the night to the evening's date. Count qualifying nights at each grid point, average over residents and divide by 20 years. The 25°C threshold follows the [Japan Meteorological Agency's definition of a tropical night](https://www.jma.go.jp/jma/kishou/know/yougo_hp/kion.html). The sampling hours are specific to this project. Hourly outdoor readings can miss a brief dip and do not measure indoor conditions or sleep.

**Difficult season.** Calculate the monthly relocation outdoor scores before air and elevation, using the same rules as the annual score. For each of 12 possible starts, average three consecutive monthly scores weighted by their `valid_days`, allowing the sequence to wrap from December to January. Choose the lowest average, breaking exact ties by earliest starting month. This describes typical seasonal conditions across 20 years. A single unusually difficult year can look different. Both fields require all 12 months to meet the day coverage rule.

## Coverage and calculation order

Thermal penalties apply to the original UTC intervals before weighting by the minutes that overlap 07:00–22:00 local time. For the rain adjustment and trip tests, first form local hourly UTCI and precipitation by overlap. The latter uses accumulations labelled by interval end. In fractional-offset time zones, one local hour may include parts of two source hours.

For the thermal mean, let `Lᵢ` and `hᵢ` be a grid point's summed thermal penalties and valid hours, `wᵢ` its resident weight and `N = 15 × target_days`. The city mean penalty `p = Σ(wᵢ Lᵢ) / Σ(wᵢ hᵢ)` gives `thermal_raw = 100 − (100/3) × p`. Use `Hᵢ = 100 − (100/3) × [Lᵢ + (N − hᵢ)p] / N` for the grid point. Filling only missing thermal hours with the city-period mean preserves the city mean before clipping and keeps the original population weights for air and elevation. This fill never creates a complete day or a trip start.

| Coverage fields | Publication rule |
| --- | --- |
| `valid_days`, `target_days` | All 15 hours must have valid UTCI at every contributing weather grid point for the day to count toward rain costs. At least 90% of dates must qualify to publish scores with rain and their ranks. There are 7,305 target dates. |
| `trip_starts`, `trip_target` | All three successive days must pass the completeness check. At least 90% of possible starts must qualify to publish trip fractions. There are 7,303 possible starts. |

All 689 areas meet both annual requirements. Of the 8,268 monthly rows, **8,267** have travel scores and **8,263** have trip fractions. Ahwaz in July has 541 complete days out of 620 and lacks a travel score. Trip fractions are missing for Astana in March, Al Hillah and Basra in July, and Ahwaz in July and August. Ahwaz also lacks the annual difficult-season fields. A blank denotes insufficient coverage. A score of zero is a valid result.

## Rebuild

To verify the included tables without downloading weather archives, install the root requirements and run `python pipeline/check_comfort_outlook.py`. This checks ranks, independent coverage rules, the thermal reference and agreement of monthly totals with annual records.

Start in the repository root with the released [environment weights](../environment_weights.parquet), grid weights, city register and both sets of thermal reference tables. The [hourly archive instructions](../../../METHODS.md#rebuild-from-hourly-archives) describe the weather and radiation downloads. With an existing archive, only the last command is needed after installing dependencies.

```sh
python -m pip install -r pipeline/requirements.txt
python pipeline/download.py annual
python pipeline/download.py chunks
python pipeline/download.py radiation
python pipeline/comfort_outlook.py --workers 4
```

The [builder](../../../pipeline/comfort_outlook.py) needs hourly data because monthly sums cannot reconstruct the timing of rain or consecutive days. It checks the unrounded thermal baseline against the published [13°C series](../../li13/v1/ranking.csv) and monthly sums to within 10⁻⁶ points. It also checks the trip fractions and score bounds before writing the CSVs. Use `--out-dir` for a separate output directory and `--temp-dir` to select a volume with space for the unpacked arrays.

To check the [calculation rules](../../../pipeline/test_comfort_outlook.py) without downloading weather archives, install the pipeline requirements and run `python pipeline/test_comfort_outlook.py`.
