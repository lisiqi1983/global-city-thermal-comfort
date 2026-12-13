# Tourism outdoors and relocation preferences

[Annual results](annual.csv) contain one row per assessed urban area. [Calendar-month results](monthly.csv) contain one row per area and calendar month. Join `city_id` to [the city register](../cities.csv) for the place name, country or area, local time zone and assessed footprint. On the Kunming row the footprint is Chenggong. The weather period is 2006–2025. The main air exposure period is 2020–2024. See the [method and scientific references](../../OUTDOOR_METHODS.md).

These tables describe the default **outing opportunity** rankings. The optional [whole-day comfort tables](comfort/README.md) use different scoring rules and separate coverage checks. Both sets share the same city IDs and environmental weights.

## Read the columns

| Field | Definition |
| --- | --- |
| `month` | Local calendar month, 1–12, pooled across the weather period. Appears in the monthly table. |
| `outdoor_thermal_activity`, `outdoor_thermal_daylight` | Outdoor score from the 13–26 °C UTCI band and selected time window, before applying a rain condition. |
| `outdoor_{time}_{rain}` | Outdoor score after the rain condition, before the elevation adjustment. `outdoor` is the activity/shower scenario. |
| `travel_{time}_{rain}` | Population-weighted score after multiplying each inhabited cell's outdoor score by its elevation factor F. |
| `days2_{time}_{rain}` | Average number of days per year (or per occurrence of the calendar month) with an observed qualifying two-hour window. |
| `rank_travel` | Rank for activity/shower, within the annual table or within that calendar month. |
| `weather_coverage_pct` | Population-weighted percentage of target days with complete weather for the activity period. |
| `rain_blocked_days` | Days per year or per typical month with a two-hour thermal window, all such windows lost under the activity/shower rain condition. |
| `wet_spell_days` | Days per year or per typical month belonging to a run of three or more days that each had at least six wet hours and no two-hour activity/shower window. A run can cross a month boundary. |
| `cold_rain_hours` | Average activity hours per year or per typical month with UTCI below 13 °C and liquid precipitation of at least 0.1 mm per hour. |

Here `time` is `activity` (07:00–22:00 local time) or `daylight` (the daylight subset of the activity period). The rain settings are `dry` for a fully dry window, `shower` for intermittent weak rain, and `light` for a window that may contain continuous weak rain. Scores consider consecutive two-, three- and four-hour windows in equal shares. Annual rates use the full twenty years of counts. Months with different lengths and amounts of valid data therefore contribute different denominators.

| Additional annual field | Definition |
| --- | --- |
| `pm25`, `air_score` | Population-weighted mean concentration in µg/m³ and population-weighted mean cell air score, over inhabitants with complete air data for the main period. |
| `air_coverage_pct`, `fine_air_coverage_pct` | Share of the full population covered by the main PM estimate, and share covered specifically by the 0.01° product. The difference represents coverage using the 0.1° fallback. |
| `altitude_coverage_pct` | Share with a usable factor F. Cells above 5,100 m fall outside the selected model range. |
| `elevation_m`, `above_2000_pct` | Population-weighted median elevation in metres and percentage of residents above 2,000 m. |
| `relocation`, `rank_relocation` | Score and rank for the lowland relocation preference. Each cell contributes (0.8 O + 0.2 A) × F². O uses the activity/shower setting. |
| `relocation_low`, `relocation_high` | Bounds with the full population denominator. Missing air gets 0 or 100, missing F gets 0 or 1. When weather fails the coverage rule, unobserved days can earn between 0 and 100 outdoor points. |
| `relocation_coarse`, `relocation_long` | Sensitivity scores from the alternate 0.1° PM field, for 2020–2024 and 2006–2024 respectively. Their corresponding bounds use the same suffix on `relocation_low` and `relocation_high`. |

Scores require at least one complete day in every inhabited weather cell and at least 90% complete days across the area's population. Travel and relocation point estimates require F for the entire population. Relocation also requires air coverage for every inhabited cell. Empty score and rank fields indicate an unavailable estimate. Recorded days and hours retain their observed denominators and can be read alongside weather coverage. Rankings use full-precision scores in descending order. Exact ties share the first occupied rank, e.g. 1, 1, 3.

The score breakdown uses the same spatial averages. H is the pure thermal score in the chosen time window, O the outdoor score, T the tourism score, A the city air score and M the relocation score.

| Profile | Thermal | Rain | Air | Elevation |
| --- | ---: | ---: | ---: | ---: |
| Tourism | 100 − H | H − O | 0 | O − T |
| Relocation | 0.8(100 − H) | 0.8(H − O) | 0.2(100 − A) | 0.8 O + 0.2 A − M |

Each row sums to the gap between 100 and the displayed score. The elevation term includes its interaction with the underlying outdoor and air scores. Full attribution requires a complete point estimate.

## Reproduce the results

With the repository's top-level Python requirements installed, run from the repository root:

```sh
python pipeline/outdoor_scores.py --check
```

Use `--write` to regenerate the CSV files. [Window counts](window_counts.parquet) contain twenty-year totals for each urban area, 0.25° weather grid and calendar month. The key is `city_id, grid_lat, grid_lon, calendar_month`. `days` and `complete` are the target and valid day counts. The prefixes `thermal, dry, shower, light` apply to activity hours and `sun_thermal, sun_dry, sun, sun_light` to their daylight subset. The numeric suffix 2, 3 or 4 is the required window duration in hours. `cold13_rain_hours`, `rain_blocked_days` and `wet_no_window_spell_days` are the unweighted counts behind the corresponding public diagnostics.

[Environment weights](environment_weights.parquet) summarize the inhabited cells assigned to each urban area and weather grid. `weight` is their share of city population, `w_f` their summed population weight times F, and `w_f2_lo/hi` their weighted F² under the two missing-data bounds. `w_air_f2_lo/hi` are the joint weighted air-score × F² terms. Using them preserves the association between air and elevation across neighbourhoods. `w_pm` and `w_air` have only the observed contributions. `w_valid_air`, `w_valid_f` and `w_fine` give the respective population weights. `missing_pm` and `missing_f` count uncovered cells. The suffixes `_coarse` and `_long` distinguish the two alternative exposure series. [Elevation summaries](elevation_summary.csv) hold the citywide median and above-threshold share from the inhabited cells.

To regenerate these summaries from the upstream sources, run [outdoor_windows.py](../../pipeline/outdoor_windows.py) and [outdoor_environment.py](../../pipeline/outdoor_environment.py). Pass their outputs to the [scoring script](../../pipeline/outdoor_scores.py):

```sh
python pipeline/outdoor_scores.py --write --weather work/weather.parquet --environment work/environment.parquet
```

## Custom outing counts

After generating the hourly weather archive, grid weights, environment weights and monthly reference history, run from the repository root

```sh
python pipeline/build_custom_windows.py work/weather_by_year_month.parquet --workers 3
python -m unittest discover -s pipeline -p 'test_*windows.py'
python site/check_outdoor_custom.py --channel chrome
```

The builder uses the same local hours and validity mask as the reference pipeline. It computes each candidate window's minimum and maximum UTCI and checks its own rain sequence. For each day, duration and rain rule, a suffix minimum over lower thresholds gives the smallest acceptable upper threshold. A cumulative count across upper thresholds then yields all band totals. This preserves adjacency and counts a day at most once per duration. No interpolation of scores is involved. Before writing, the builder checks the 13–26°C counts and complete days against all four five-year blocks of the reference history. Use `--temp-dir` on a volume with room for the hourly inputs and the intermediate count array. For split archives, pass `--split-archive-root` as in `outdoor_windows.py`. Optional `--inputs` reuses the same unpacked weather arrays. Optional `--hourly` reuses already validated UTCI with invalid intervals masked as NaN, in batches of 16 sorted grids named `world-0000.npy`, `world-0016.npy` and so on, with `mainland` for the second archive.

For a subset of months or years, the reference mean at 13–26°C keeps the original small files. Other partial-period requests use `site/custom-data/outdoor-v1/windows/`. Each gzip file starts with a 16-byte little-endian header `<4sHHII` containing WIN1, the lower and upper integer degrees, row count and 48 periods. Periods run from January to December in each successive five-year block starting in 2006. Grid order matches `cells.json`. Calendar data contain 48 day counts followed by complete days for each grid. Each band file holds whole and half-degree thresholds within its integer pair, ending at the grid limits. Axes are lower, upper, rain rule (thermal only or passing showers), duration (2, 3, 4), grid, period. One byte holds up to 155 qualifying days. Decode with cumulative sums modulo 256 on the first four axes. The browser loads one band file and the common calendar and weights, then reuses the counts for changes of duration, dates or environmental factors.

For January–December 2006–2025, `python site/build_pages.py` generates smaller files under `site/custom-data/outdoor-v1/annual/` using the same counts. The file name gives the lower and upper UTCI limits in half-degrees, so `44-60.zbin` covers 22–30°C. Each gzip file has the same header layout. ANN1 stores both doubled limits, row count and six series of unsigned 16-bit counts ordered by rain rule, duration and grid. Each count is the sum of 48 period counts. GRD1 in `grid.zbin` stores version 1, 7,305 days, row count and nine float64 columns in column-major order. These contain the eight fields of `cells.json` plus the complete days for each grid. The browser applies the same scoring code to both data paths. Run `python site/check_custom_latency.py --channel chrome` to compare them and check request reuse, retries and interrupted loads.
