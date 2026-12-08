# Data dictionary

All four files join on the integer `city_id`. The release uses UN city identifiers for the WUP group and six-digit administrative codes for mainland Chinese entries. Each key is unique within the roster. Fractions range from 0 to 1. Decimal points use a period. CSV files use UTF-8. The Parquet file uses Zstandard compression.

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
