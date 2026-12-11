# Data dictionary

All four files join on the integer `city_id`. The release uses UN city identifiers for the WUP group and six-digit administrative codes for mainland Chinese entries. Each key is unique within the roster. Fractions range from 0 to 1. Decimal points use a period. CSV files use UTF-8. The Parquet file uses Zstandard compression.

## Supplement for Dr. Li’s 13°C annual ranking

All three files are in [data/li13/v1/](data/li13/v1/). The two annual rankings share the roster, heat exposure, valid hours and target hours.

| File | Contents |
| --- | --- |
| `monthly.parquet` | 165,360 city-months. Join to the original monthly Parquet on `city_id` and `month`. `cold13_sum` is the weighted sum of cold penalties. `below13_hours` and `in13_26_hours` give weighted valid hours below 13°C and from 13°C through 26°C inclusive. `added_penalty_9_to_13` is the additional cold penalty accumulated at 9°C ≤ UTCI < 13°C. |
| `ranking.csv` | The annual ranking schema below, with neutral and cold fractions using the 13°C lower boundary. |
| `comparison.csv` | One row per city, with original and 13°C annual score, global rank and rank within the same ISO group. Positive `rank_gain` means an improved global position. `extra_points_below_9` and `extra_points_9_to_13` break down the additional score deductions in points before the city-level zero floor. |

## Ranking and roster

| Field | Meaning |
| --- | --- |
| rank | Position among all 689 entries, highest unrounded comfort score first. Equal scores share the minimum rank. |
| comfort_score | Outdoor thermal comfort on a 0–100 scale. Average signed hourly scores over valid population-weighted activity hours, then apply a floor of zero to the city result. |
| city_id, city | Stable release key and English display name or romanized proper name |
| country_or_area, iso3 | Country or area name and three-letter code as used for the roster |
| province | First-level administrative area for mainland entries, otherwise empty |
| climate_area | Location whose outdoor weather is evaluated; this can differ from the jurisdiction used for population eligibility |
| annual_penalty | Annualized sum of cold and heat points |
| cold_penalty, heat_penalty | Annualized cold and heat points per standard 5,475-hour year |
| neutral_fraction, cold_fraction, heat_fraction | Shares of valid, population-weighted exposure at 9–26 °C, below 9 °C and above 26 °C UTCI |
| coverage | Valid population-weighted exposure divided by target exposure |
| footprint | WUP urban centre, government-seat urban centre, seat town/suburbs or seat 3 km buffer; see the method for the spatial rules |
| timezone | IANA zone used for local activity hours |
| weather_cell_count | Number of ERA5 nodes with a positive weight for the city |
| eligibility_basis, population_year | Whole-jurisdiction urban residents in the 2020 census, or urban-centre population in UN WUP 2025 |
| eligibility_reference | Source for checking the population criterion. Multiple URLs for a composite census unit are separated by a vertical bar |

## Spatial weights

Each row of `grid_weights.csv` gives one `city_id`, the ERA5 grid coordinates `grid_lat` and `grid_lon` in degrees north and east, and `weight`, the fraction of the footprint population assigned to the grid point. Weights sum to one within a city. Several cities may share a grid point.

## Monthly statistics

The `month` field is the first day of the local calendar month. Each city has 240 months. Hour columns can be fractional because of population weighting and partial UTC intervals.

| Field | Meaning |
| --- | --- |
| target_hours | Population-weighted local activity hours in the month |
| valid_hours | Target hours with a valid UTCI estimate |
| cold_sum, heat_sum | Population- and time-weighted cold and heat penalty points before annualization |
| cool_hours, warm_hours | Valid exposure hours with UTCI below 9 °C or above 26 °C |
| comfortable_hours | Valid exposure hours with UTCI from 9 through 26 °C inclusive |
| cold_rain_hours | Valid rainy exposure below 9 °C, using at least 0.1 mm of liquid precipitation in one hour |
| rain_valid | Exposure hours with valid UTCI and precipitation inputs; denominator for the cold-rain fraction |
| calm_hours | Valid exposure hours for which the original wind speed was below 0.5 m/s |

Annual or seasonal calculations can be built from these sums. For example, the share of March hours in the neutral band is the sum of all March `comfortable_hours` divided by the sum of all March `valid_hours`.

## Calendar-month table

`data/calendar_rankings.csv` has one row per `city_id` and integer `calendar_month` (1–12), across 2006–2025. `rank` is worldwide within that month. City and climate-area fields use the roster. `comfort_score` and the three exposure fractions use the annual definitions for that month's valid hours. `cold_loss` and `heat_loss` are points deducted on the 100-point scale before the floor. `valid_hours` is accumulated population-weighted exposure over all twenty occurrences of the month. `coverage` divides it by target exposure.

## Seasonal inputs and ranking tables

`data/seasonal_inputs.parquet` contains 8,268 rows keyed by integer `city_id` and `calendar_month`. Each row pools the twenty occurrences of a local month. Join it to the same two keys after pooling the original monthly exposures.

| Field | Quantity before scoring |
| --- | --- |
| cold18_sum, heat23_sum | Weighted sums of the hourly penalty curves with lower threshold 18°C and upper threshold 23°C, respectively; no seasonal multiplier applied. |
| below18_hours, above23_hours | Valid weighted UTCI hours strictly below 18°C or above 23°C. |
| air_degree_hours | Weighted sum of hourly mean 2 m air temperature in °C times activity hours. Negative temperatures keep their sign. |
| air_hours | Population-weighted activity hours with finite air temperature; denominator for choosing local quarters. |
| utci_valid_hours | Denominator for UTCI scoring; check against pooled valid hours from the original exposures. |

Each CSV in `data/seasonal/` has 17,914 rows. Its filename identifies the profile. The unique key within one file is `aim`, `period`, `city_id`. `aim` is `winter_warmth` or `summer_coolness`. Read `period` as text: `local_quarter` or a two-digit calendar month (`01`–`12`). The inclusive `start_month` and `end_month` may cross December. `rank` is worldwide within the aim and period. `mainland_rank` ranks the 250 mainland administrative entries within that subset and is blank for other entries.

Target endpoints are inclusive UTCI °C. `cold_weight` and `heat_weight` are penalty multipliers. `cold_loss` and `heat_loss` are the weighted points deducted from 100 before the floor. `below_target_fraction`, `target_fraction` and `above_target_fraction` refer to the selected profile's band and use valid weighted hours as their denominator. `mean_air_c` is the mean 2 m air temperature during activity hours for the selected period. `local_season_range_c` is the warmest quarter's mean air temperature minus the coldest quarter's mean. City and coverage fields use the calendar-month definitions.

## Night exposure inputs and rankings

[`night_inputs.csv`](data/night_inputs.csv) has 8,268 rows keyed by `city_id` and `calendar_month`. Each row pools twenty occurrences of the month of the **evening start**, using the local 20:00–02:00 clock window. All sums include the published footprint weights and the fraction of each UTC interval in the window.

| Fields | Unit and denominator |
| --- | --- |
| `target_hours`, `valid_hours` | Actual population-weighted hours in the clock window, and its subset with valid UTCI. Clock changes affect the target. |
| `cold_sum`, `heat_sum` | Sums of hourly cold and heat penalties times valid exposure hours, before conversion to points on the 100-point scale. |
| `cool_hours`, `comfortable_hours`, `warm_hours` | Valid weighted hours with UTCI below 9°C, from 9°C to 26°C inclusive, and above 26°C. Together they sum to `valid_hours`. |
| `air_degree_hours`, `air_hours` | Weighted °C·h and weighted hours with finite 2 m air temperature. Their ratio selects the coldest and warmest local quarters. |

[`night_rankings.csv`](data/night_rankings.csv) has 10,335 rows keyed by `period` and `city_id`. Standard period keys are `annual`, `month-01` through `month-12`, `local-cold` and `local-hot`. Custom CSVs use `range-MM-MM` and the same fields. Inclusive `start_month` and `end_month` identify the months actually scored. `rank` is among all 689 entries and `country_rank` is within the `country_count` entries sharing the ISO3 country or area. Global and group ranks precede text filtering. Score, cold/heat deductions, exposure fractions and coverage follow the same definitions as the calendar-month table, applied only to night hours. `mean_air_c` is the selected window's mean 2 m air temperature in °C. Source IDs, geography and footprints are shared with the daytime editions.

## Travel outdoors and relocation preferences

The [annual table](data/outdoor/annual.csv) has one row per city. The [monthly table](data/outdoor/monthly.csv) has one row per city and calendar month. Join on the stable integer `city_id` in the city roster. A month number of 1 means January in each city's local time. The method and field guide explain the reference periods, duration and rain settings, coverage and eligibility for ranking. [Field guide and reproducibility](data/outdoor/README.md)
