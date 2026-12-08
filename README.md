# Global City Thermal Comfort

Explore the annual, monthly, seasonal and nighttime rankings in [English](https://lisiqi1983.github.io/global-city-thermal-comfort/), [Spanish](https://lisiqi1983.github.io/global-city-thermal-comfort/es/) or [Simplified Chinese](https://lisiqi1983.github.io/global-city-thermal-comfort/zh-hans/). Each language uses the same published city IDs and scores.

[Spanish feature: Quito, Bogotá and Lima through the seasons](https://lisiqi1983.github.io/global-city-thermal-comfort/es/quito-bogota-lima/) · [Three ways to help improve the rankings](CONTRIBUTING.md#choose-a-first-contribution)

Quito leads the 689 urban areas studied with **99.73 out of 100** for outdoor thermal comfort, followed by Bogotá (98.69) and Lima (98.44). The study covers **128 countries and areas**, using hourly weather during **07:00–22:00 local time** from **2006 through 2025**.

[Browse all 689 scores](data/ranking.csv) · [Download the versioned CSV](https://raw.githubusercontent.com/lisiqi1983/global-city-thermal-comfort/v1.1.0/data/ranking.csv) · [Full-size ranking graphic](figures/top-10.png) · [Method](METHODS.md) · [Sources and reuse](SOURCES.md)

**Million-plus city charts** · [Full global poster](figures/rankings/global/complete.png) · [English gallery](figures/rankings/README.md) · [Local-language gallery for all 128 countries and areas](figures/local/README.md). Country and area charts show local and global ranks side by side. The graphics use the v1.1.0 scores. [English PNG bundle](https://github.com/lisiqi1983/global-city-thermal-comfort/releases/download/v1.1.1/million-plus-city-charts.zip) · [Local-language PNG bundle](https://github.com/lisiqi1983/global-city-thermal-comfort/releases/download/v1.1.2/local-language-city-charts.zip)

![Global top ten for outdoor thermal comfort, with city scores and shares of hours in the no-thermal-stress band. Quito, Bogotá and Lima lead.](figures/top-10.png)

## Illustrated ranking charts

The explorer opens in **Visual ranking** view. Each city has a score and a proportional bar for cold, comfort-band and hot exposure hours. The figures update with the selected period, country and scoring profile. On a phone the bar sits below the city and score. Use **Data table** for the full metrics or **Chart this page of results** for the downloadable PNG. Country or area selections show both ranks. The v1.4.4 graphic edition uses a light hatched blue for cold hours and a solid dark green for the comfort band. Select a city to see its day and night scores, monthly pattern and local seasons. [Download edition graphics](figures/editions/v1.4.4/README.md).

## Calendar-month rankings

[Explore all twelve months](https://lisiqi1983.github.io/global-city-thermal-comfort/monthly.html) · [8,268 city-month rankings (CSV)](data/calendar_rankings.csv) · [Method](METHODS.md#calendar-month-rankings)

In the March ranking, Yuxi is second among 689 urban areas. Lima leads in June through September. Select a city on the monthly page to inspect its twelve scores and positions. Each month pools twenty years of valid activity hours; the annual ranking and its underlying data retain their published values.

## Winter warmth and summer coolness

[Explore the seasonal rankings](https://lisiqi1983.github.io/global-city-thermal-comfort/seasonal.html) · [Default profile CSV](data/seasonal/preference-2.csv) · [All five profiles](data/seasonal/) · [Recalculation inputs](data/seasonal_inputs.parquet) · [Method](METHODS.md#seasonal-preference-rankings)

Each city is assessed in its own coldest or hottest consecutive three months. The default project preference gives double weight to cold below 18°C UTCI for winter warmth, or heat above 23°C UTCI for summer coolness. Bogotá leads the winter-warmth ranking in its May–July cold season. Dublin leads the summer-coolness ranking in June–August. To compare trips at the same time of year, choose a calendar month. Each profile CSV includes both comparisons for all 689 urban areas.

## Nighttime outdoor thermal comfort

Which cities have mild evenings for a walk or an outdoor meal? The nighttime edition covers **20:00 to 02:00 local time**. Cali (Colombia) and Beni (Democratic Republic of the Congo) share first place for the year. All their valid population-weighted exposure fell in the 9–26°C UTCI band.

Compare the full year, any month, or each city's coldest or warmest three consecutive months at night. Choose a start and end month for a holiday or trip, including a range that crosses December. The 128 country and area filters show the selected group's size and both ranks. [Night rankings](https://lisiqi1983.github.io/global-city-thermal-comfort/night.html) · [Standard comparisons (CSV)](data/night_rankings.csv) · [Monthly night inputs (CSV)](data/night_inputs.csv) · [Method and custom exports](METHODS.md#nighttime-outdoor-thermal-comfort)

## Reading the score

An hour within **9–26 °C UTCI** earns 100 points. Hourly scores reach zero at −40 °C and 46 °C and turn negative beyond those anchors. The city score is the average over valid hours, weighted by population and local activity time, with a minimum of zero applied after averaging. Higher scores indicate greater overall thermal comfort. Quito's score is **99.73 points** and its share of valid hours in the no-thermal-stress band is **94.2%**. The CSV gives both measures alongside the annual cold and heat penalties.

[Version 1.0.0](https://github.com/lisiqi1983/global-city-thermal-comfort/tree/v1.0.0) presents the ranking by annual penalty. Version 1.1.0 expresses the same exposure on a fixed 0–100 city scale. All 689 rank positions match across these two editions. The stress thresholds come from UTCI research. The point scale and city ranking are this project's choices.

## What counts as a city?

- **439 urban centres**, including records for Hong Kong, Macao and Taiwan, qualify by their 2025 UN urban-centre population exceeding one million.
- **250 mainland Chinese jurisdictions** qualify by their 2020 census urban resident population exceeding one million across the whole administrative unit. Their climate is measured in the urban area around the government seat. For example, Dali Bai Autonomous Prefecture qualifies as a prefecture, and its scored area is Xiaguan in Dali City. Macao–Zhuhai and the separate Zhuhai entry partially overlap.

## Reproduce the results

From the repository root, use Python 3.12 and install the dependencies. The quick check runs offline after installation.

```sh
python -m pip install -r requirements.txt
python rank.py --check
python calendar_rankings.py --check
python seasonal_rankings.py --check
python night_rankings.py --check
python rank.py --out recomputed-ranking.csv
```

The check compares all 689 ranks, scores, exposure fractions and coverage values. It also checks city identifiers, monthly exposure totals and grid weights. For the original exposure release, the hourly code was run on the archived weather inputs for all 20 years. Across 165,360 city-months, the largest absolute difference for any of the ten monthly measures was below 5 × 10⁻¹³. To reproduce this step, follow the [archive reconstruction instructions](METHODS.md#rebuild-from-hourly-archives).

| File | Contents |
| --- | --- |
| [ranking.csv](data/ranking.csv) | Rank, comfort score (0–100), climate area, cold and heat penalties and exposure fractions |
| [cities.csv](data/cities.csv) | City identifiers, population criteria and reference links, footprint definitions and time zones |
| [grid_weights.csv](data/grid_weights.csv) | 2,523 population weights linking city footprints to 2,414 distinct ERA5 grid points |
| [monthly.parquet](data/monthly.parquet) | 165,360 rows of weighted exposure and penalty sums, one row per city and local month |
| [Data dictionary](DATA.md) | Units, denominators and join keys for the published tables |

## Credit and reuse

Suggested citation: **Global City Thermal Comfort contributors (2026). Global City Thermal Comfort: 689 urban areas, 2006–2025, version 1.4.4.** Include the [versioned repository link](https://github.com/lisiqi1983/global-city-thermal-comfort/tree/v1.4.4) and the version used. Credit the upstream providers for the inputs you use.

Original software is available under the [MIT License](LICENSE). Original documentation, rankings and derived statistics are available under [CC BY 4.0](LICENSE-DATA.md) to the extent of the contributors' rights. The [source register](SOURCES.md) identifies third-party inputs, changes and attribution terms.

Siqi Li started the project. To report a city correction or propose a reproducible comparison, see [Contributing](CONTRIBUTING.md).
