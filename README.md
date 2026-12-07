# Global City Thermal Comfort

Which large cities have the lowest year-round exposure to outdoor heat and cold stress? This study ranks **689 city areas in 128 countries and areas** using hourly weather from **2006 through 2025**, during **07:00–22:00 local time**. Quito ranks first. Its outdoor Universal Thermal Climate Index (UTCI) fell within the study's zero-penalty range for **94.2%** of valid exposure hours.

[Browse all 689 cities](data/ranking.csv) · [Download the full CSV](https://raw.githubusercontent.com/lisiqi1983/global-city-thermal-comfort/main/data/ranking.csv) · [Read the method](METHODS.md) · [See sources and reuse terms](SOURCES.md)

| Rank | City | Country | Annual cold points | Annual heat points | Annual total | Hours within 9–26 °C |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | Quito | Ecuador | 0.2 | 44.0 | 44.2 | 94.2% |
| 2 | Bogotá | Colombia | 0.1 | 214.7 | 214.8 | 84.1% |
| 3 | Lima | Peru | 14.2 | 242.6 | 256.8 | 81.8% |
| 4 | Cochabamba | Bolivia | 81.6 | 226.5 | 308.2 | 71.9% |
| 5 | Toluca | Mexico | 79.1 | 264.4 | 343.5 | 78.9% |
| 6 | La Paz | Bolivia | 390.9 | 4.9 | 395.8 | 68.7% |

Each hour inside 9–26 °C UTCI earns zero penalty points. Beyond the band, each hour counts in proportion to the severity of cold or heat, using the piecewise-linear curve in the [method](METHODS.md). Lower total points give a better rank. The separate columns reveal a distinction the total can hide: heat accounts for most points in Lima, while cold accounts for almost all of La Paz's. The stress thresholds come from UTCI research. The point scale and ranking are this project's choices.

## What counts as a city?

- **439 urban centres**, including records for Hong Kong, Macao and Taiwan, qualify by their 2025 UN urban-centre population exceeding one million.
- **250 mainland Chinese jurisdictions** qualify by their 2020 census urban resident population exceeding one million across the whole administrative unit. Their climate is measured in the urban area around the government seat. For example, Dali Bai Autonomous Prefecture qualifies as a prefecture, and its scored area is Xiaguan in Dali City. Macao–Zhuhai and the separate Zhuhai entry partially overlap.

## Reproduce the results

From the repository root, use Python 3.12 and install the dependencies. The quick check runs offline after installation.

```sh
python -m pip install -r requirements.txt
python rank.py --check
python rank.py --out recomputed-ranking.csv
```

The check compares all 689 ranks, scores, exposure fractions and coverage values. It also checks city identifiers, monthly exposure totals and grid weights. During release verification, the hourly code was run on the archived weather inputs for all 20 years. Across 165,360 city-months, the largest absolute difference for any of the ten monthly measures was below 5 × 10⁻¹³. To reproduce this step, follow the [archive reconstruction instructions](METHODS.md#rebuild-from-hourly-archives).

| File | Contents |
| --- | --- |
| [ranking.csv](data/ranking.csv) | Current rank, climate area, cold and heat points and exposure fractions |
| [cities.csv](data/cities.csv) | City identifiers, population criteria and reference links, footprint definitions and time zones |
| [grid_weights.csv](data/grid_weights.csv) | 2,523 population weights linking city footprints to 2,414 distinct ERA5 grid points |
| [monthly.parquet](data/monthly.parquet) | 165,360 rows of weighted exposure and penalty sums, one row per city and local month |
| [Data dictionary](DATA.md) | Units, denominators and join keys for all four tables |

## Credit and reuse

Suggested citation: **Global City Thermal Comfort contributors (2026). Global City Thermal Comfort: 689 urban areas, 2006–2025, version 1.0.0.** Include the [repository link](https://github.com/lisiqi1983/global-city-thermal-comfort) and the version used. Credit the upstream providers for the inputs you use.

Original software is available under the [MIT License](LICENSE). Original documentation, rankings and derived statistics are available under [CC BY 4.0](LICENSE-DATA.md) to the extent of the contributors' rights. The [source register](SOURCES.md) identifies third-party inputs, changes and attribution terms.
