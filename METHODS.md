# How the ranking is calculated

## Population and location

The population threshold is strictly greater than one million. The roster contains 439 UN World Urbanization Prospects 2025 urban centres and 250 mainland Chinese administrative jurisdictions. The latter group was selected from 333 prefecture-level units and four directly administered municipalities using the 2020 Seventh National Population Census. It includes resident urban populations across the entire jurisdiction. The location scored is the government seat's urban area. For Ili Kazakh Autonomous Prefecture, the qualifying population includes the directly administered part, Tacheng and Altay.

The 2025 GHS-WUP urban-centre boundary and resident population grid define a fixed exposure footprint over the full study period. Global urban centres use the WUP polygon. For mainland seats the study used the nearest urban-centre polygon clipped to the administrative boundary if its distance to the seat was at most 6 km. Of the 250 included seats, 247 use this type of urban centre, two use contiguous town/suburban cells from GHS-SMOD and one uses a 3 km seat buffer. Each occupied 1 km population cell is assigned to the nearest 0.25° meteorological grid point. The resident population in each meteorological cell divided by the total in its footprint gives the published weight. Seat names, time zones and final weights are fixed in the release.

## Weather and local time

1. Read ECMWF ERA5 air temperature and dew point at 2 m and both horizontal wind components at 10 m. At each weather grid point, average the two endpoint readings of an hourly interval. Average the wind components before computing speed. Cap dew point at air temperature and use the ECMWF thermofeel saturation vapour pressure at that dew point to obtain vapour pressure in hPa.
2. Use hourly NASA POWER/CERES diffuse, reflected and direct-normal shortwave irradiance, downwelling and upwelling longwave irradiance, and solar zenith angle. Compute absorbed flux on the native 1° grid using the expression below. The archive subsets store flux rounded to 0.1 W/m². Bilinearly interpolate the flux to the ERA5 grid, then convert it to mean radiant temperature.
3. Evaluate the thermofeel UTCI approximation using air temperature, mean radiant temperature, vapour pressure and 10 m wind. Floor wind speed at 0.5 m/s. Include finite UTCI values with air temperature from −50 to 50 °C, wind at most 17 m/s, vapour pressure at most 50 hPa and radiant minus air temperature from −30 to 70 °C. Checking at the grid-hour level preserves local extremes before city aggregation.
4. Convert each UTC interval start to its city’s IANA civil time zone, including daylight-saving changes. Count the fraction of the interval inside [07:00, 22:00). For example, a local interval from 06:45 to 07:45 contributes 0.75 hour. Assign the contribution to its local calendar month. Each city has 109,575 target hours over 2006–2025, including five leap days.

Let solar elevation be $e=90-\min(z,90)$ degrees for zenith angle $z$. For a standing person the projected area factor is $f=0.308\cos(\pi e(0.998-e^2/50000)/180)$. With longwave fluxes $L_d,L_u$, diffuse and reflected shortwave fluxes $D,R$, and direct-normal irradiance $B$, the implementation uses

$$F=0.5(L_d+L_u)+(0.7/0.97)[0.5(D+R)+fB], \qquad T_{mrt}=\left(\frac{F}{5.67\times10^{-8}}\right)^{1/4}.$$

Equivalently, divide the interpolated flux in W/m² by the Stefan–Boltzmann constant used here, $5.67\times10^{-8}$ W m⁻² K⁻⁴, before taking the fourth root. The result is in kelvin. [Radiation implementation](pipeline/fetch_radiation.py) · [Grid interpolation](pipeline/weather_io.py) · [Hourly UTCI and scoring](pipeline/model.py)

## Scoring an hour

| UTCI (°C) | −40 | −27 | −13 | 9 | 26 | 32 | 38 | 46 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Penalty per hour | 3 | 2 | 1 | 0 | 0 | 1 | 2 | 3 |
| Comfort points per hour (rounded here) | 0 | 33.33 | 66.67 | 100 | 100 | 66.67 | 33.33 | 0 |

Interpolate the penalty between adjacent anchors. Below −40 °C, add one penalty point per further 13 °C of cold. Above 46 °C, add one penalty point per further 8 °C of heat. Both endpoints of the 9–26 °C band carry zero penalty. An hour at 0 °C UTCI contributes 9/22 cold penalty points, while an hour at 32 °C UTCI contributes one heat penalty point.

For an hourly penalty $p$, hourly comfort is $100(1-p/3)$. At 54 °C UTCI the penalty is 4 and the hour earns −33⅓ comfort points. With equal exposure to 20 °C and 54 °C, the mean is 33⅓ points. Negative hourly scores carry through the aggregation.

Rain is a separate descriptive indicator. Cold rain requires UTCI below 9 °C and hourly liquid precipitation of at least 0.1 mm, using total precipitation minus snowfall water equivalent at the interval end.

## Scoring a city

For grid cell $g$ and hour $t$, let $w_g$ denote the fixed share of the city population, $h_t$ the selected fraction of the local hour, $I_{gt}$ its valid-UTCI indicator and $p_{gt}$ the hourly cold or heat penalty. Each annualized component is

$$S=5{,}475\;\frac{\sum_{g,t} w_g h_t I_{gt}p_{gt}}{\sum_{g,t} w_g h_t I_{gt}}.$$

The scale is 365 days × 15 hours. Sum all monthly numerators and denominators before dividing. Let $P$ be the sum of the annualized cold and heat penalties. Averaging the signed hourly comfort scores and flooring the final result gives

$$C=\max\left(0,\ 100\left[1-\frac{P}{16{,}425}\right]\right).$$

The denominator is 5,475 hours × 3 penalty points per hour. A city earns 100 when all its valid exposure falls within 9–26 °C and zero when its mean penalty reaches or exceeds 3. Sort the unrounded city scores in descending order and assign exact ties the minimum rank. The neutral fraction uses valid exposure as its denominator. Coverage divides valid exposure by target exposure.

<a id="dr-lis-13c-annual-ranking"></a>

## Dr. Li’s 13°C annual ranking

Both annual rankings use the same hourly UTCI, footprints, population weights, validity filters and local 07:00–22:00 intervals from 2006 through 2025. The 13°C ranking expresses a preference for warmer conditions at the cool end of the scale. The standard UTCI no-thermal-stress category is 9–26°C.

| UTCI (°C) | −40 | −27 | −13 | 0 | 9 | 13 | 26 | 32 | 38 | 46 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original penalty | 3 | 2 | 1 | 9/22 | 0 | 0 | 0 | 1 | 2 | 3 |
| Dr. Li’s penalty | 4 | 3 | 2 | 1 | 4/13 | 0 | 0 | 1 | 2 | 3 |

Interpolate linearly between adjacent anchors. Below −40°C add one penalty unit per additional 13°C drop. Above 46°C add one per additional 8°C rise. An hourly score is 100 × (1 − penalty / 3). Keep negative hourly values during aggregation and apply the zero floor to the final city score. Rank each city by its unrounded score. At 0°C the original and new hourly scores are 86.36 and 66.67. At 9°C they are 100 and 89.74. At 32°C both score 66.67.

To reconstruct the supplemental city-month inputs from the weather cache described below and reproduce both published 13°C CSVs, run:

```sh
python pipeline/rebuild_monthly.py --li13 --out recomputed-li13-monthly.parquet
python rank.py --profile li13 --li13-monthly recomputed-li13-monthly.parquet --check
```

For a check using the published monthly inputs, run `python rank.py --profile li13 --check`. The [comparison CSV](data/li13/v1/comparison.csv) includes each city's global and country or area ranks under both methods. The project's monthly, seasonal and nighttime rankings retain their own scoring definitions.

## Rebuild from hourly archives

The quick route in the README starts from the released monthly sums. The following slower route starts from public weather archives and the released city footprints. It reads the published grid weights, downloads matching ERA5 and radiation subsets into the local `cache/` directory, rebuilds the monthly table and checks the overall ranks.

```sh
python -m pip install -r pipeline/requirements.txt
python pipeline/download.py annual
python pipeline/download.py chunks
python pipeline/download.py radiation
python pipeline/rebuild_monthly.py --out recomputed-monthly.parquet
python rank.py --monthly recomputed-monthly.parquet --check
```

The downloads span two decades. Run the stages sequentially. Finished archive subsets are reused on subsequent runs. The calculation includes UTC boundary hours from December 2005 and January 2026 so that the first and last local days are complete. Source providers maintain the online archive and may revise or rotate objects. The released monthly table fixes the inputs for reproducing the published rank independently of future upstream availability.

## Interpretation

UTCI incorporates temperature, humidity, wind and radiant exposure under its standard activity and clothing assumptions. The neutral fraction reports how often UTCI was in the no-thermal-stress band. The comfort score also reflects how far conditions lay outside that band. Individual preferences, altitude-related oxygen availability, indoor conditions, air pollution and street-level shade are outside the score. Coarse weather and radiation grids can miss topography, street geometry and urban microclimates. A small score difference between cities should be read alongside the components and exposure fractions. This release gives point estimates.

## Calendar-month rankings

For each city, sum the released exposure measures separately for each of the twelve local calendar months. Divide pooled cold and heat penalty sums by pooled valid hours and multiply each by 100/3. The score is 100 minus both deductions, floored at zero. The table ranks the 689 unrounded scores within each calendar month, with equal scores sharing the minimum rank. Where city names coincide, the stable city ID distinguishes the records. A comparison is climatic and covers 2006–2025.

Run `python calendar_rankings.py --write` to generate the CSV or `python calendar_rankings.py --check` to compare every field with it. The released `data/monthly.parquet` supplies all necessary exposures; the hourly archive route above reproduces that input.

## Seasonal preference rankings

**Time and place.** Use the same 689 footprints, population weights, local interval overlaps and 2006–2025 coverage as the annual edition. For each city and local calendar month, pool 2 m air-temperature degree-hours and activity hours with finite air temperature across all years. Evaluate all twelve consecutive three-month windows, including November–January and December–February. Divide each window's pooled degree-hours by its pooled air hours. Choose the lowest mean for winter warmth and the highest for summer coolness. In an exact tie choose the lowest numeric starting month. This temperature-based selection is independent of the comfort score. A specified calendar month instead evaluates the same dates everywhere.

**Preference.** The default winter-warmth profile moves the cold threshold to 18°C UTCI and doubles the cold penalty. The heat threshold stays at 26°C. Summer coolness moves the heat threshold to 23°C and doubles the heat penalty. The cold threshold stays at 9°C. Interpolate from the respective threshold (zero penalty) to −13°C (one cold penalty point) or 32°C (one heat penalty point). Beyond these anchors use the annual curves. Both endpoints are included in the target band. The thresholds and weights are project preferences. UTCI supplies the thermal index.

Each profile pools all valid weighted hours in the chosen period before dividing. For accumulated cold and heat penalties C and H, weights a and b, and valid exposure V, the score is max(0, 100 × [1 − (aC + bH)/(3V)]). Rank full-precision scores within each aim, period and comparison group. Exact ties share the minimum rank, including scores at zero.

| Profile | Band and scoring |
| --- | --- |
| baseline | Annual 9–26°C band and original weights in the selected period |
| weighted-2 | Same band, double the cold penalty in winter or heat penalty in summer |
| preference-2 | Winter 18–26°C or summer 9–23°C and double the corresponding penalty |
| preference-1.5, preference-3 | Same seasonal targets with a 1.5× or 3× multiplier for sensitivity comparisons |

**Quick reproduction.** Install the root requirements, then run `python seasonal_rankings.py --check` to compare every published column across all five profiles. Use `--write` to regenerate the CSV files. Inputs are the published city roster, monthly exposures and seasonal aggregates in [the data dictionary](DATA.md#seasonal-inputs-and-ranking-tables).

**Rebuild the additional inputs.** Follow the hourly archive download steps above. With the published grid weights and the prepared cache, run:

```sh
python pipeline/rebuild_monthly.py --seasonal --out recomputed-seasonal-inputs.parquet
python seasonal_rankings.py --inputs recomputed-seasonal-inputs.parquet --check
```

The archive path evaluates the hourly thermal index and both one-sided curves, applies validity masks before aggregation and separately accumulates temperature degree-hours and hours. The release was checked against twenty years of locally archived ERA5 and CERES subsets and the independent study calculations. The frozen Parquet inputs allow quick reproduction when upstream archives change.

## Travel outdoors and relocation preferences

The travel and relocation rankings count opportunities to go outside and account for where people live. The methods cover the three rain settings, daylight and activity hours, recent particulate exposure, elevation, and how points are lost in each component. [Methods and scientific references](OUTDOOR_METHODS.md) · [Inputs and reproducibility](data/outdoor/README.md)

## Nighttime outdoor thermal comfort

The explorer presents this measure as *Outdoor comfort for nightlife*. Where a city spans several weather grid cells, each cell contributes according to its share of residents in the sampled area. A more densely populated part of the city therefore has more influence on the result for the same area of land.

**Clock and date.** Include the portion of every hourly weather interval falling between 20:00 inclusive and 02:00 exclusive on each city's local clock. Assign it to the evening on which the window starts. The first evening starts on 1 January 2006 and the final evening ends on 1 January 2026. A December 31 evening belongs entirely to December. Weight fractional-hour time zones by the actual overlap. When clocks move forward, skipped clock minutes contribute zero exposure. When clocks move back, each real occurrence in the window contributes once. The hourly rebuild uses UTC padding at both ends of the study and includes UTCI input endpoints beyond the last selected hour. Temperature, humidity, wind and radiation use the published hourly physics, including the observed radiation during bright high-latitude evenings.

**Periods and score.** The 12 input rows per city pool the twenty occurrences of each evening-start month. Add the cold and heat penalty sums and divide by the pooled valid population-weighted hours. The score is `max(0, 100 × (1 − (cold_sum + heat_sum) / (3 × valid_hours)))`. All night comparisons use the project's original cold and heat curves with the 9–26°C UTCI band and unit multipliers. Choose the local cold and warm seasons from all twelve three-month windows by mean nighttime 2 m air temperature, using pooled degree-hours divided by air hours. The lowest numbered start month wins an exact temperature tie. Every city keeps its own displayed start and end months in these two views.

**Travel months.** Start and end are inclusive. July–August uses the same two calendar months in every city. December–February pools the twenty Decembers, Januaries and Februaries within the study. Equal endpoints select one month and all twelve months reproduce the annual comparison. Worldwide and country or area ranks use unrounded scores and minimum competition ranks. A city search preserves both ranks and their denominators. A displayed score of `<100.00` indicates a value below 100 that would otherwise round to 100.00.

The index describes outdoor thermal exposure for the sampled urban footprint. Coarse grids cannot resolve the temperature at a particular night market or terrace. The score does not measure venue availability, cost, safety, indoor sleeping conditions or individual thermal preferences.

```sh
python night_rankings.py --check
python night_rankings.py --range 12 2 --out december-february.csv
# After the hourly archive download steps above
python pipeline/rebuild_nights.py --out recomputed-night-inputs.csv
python night_rankings.py --inputs recomputed-night-inputs.csv --check
python -m unittest discover -s pipeline -p test_night_window.py
```
