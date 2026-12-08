# Outdoor comfort for nightlife

The posters show the first 20 cities in the annual nightlife ranking. The landscape cards show the leaders. Both use local time from 20:00 to 02:00 the following morning.

| Language | Full poster | Share card |
| --- | --- | --- |
| English | [Nightlife poster](en-night.png) | [Landscape card](../../../site/share/v1.4.6/en-night.png) |
| Español | [Cartel de vida nocturna](es-night.png) | [Tarjeta horizontal](../../../site/share/v1.4.6/es-night.png) |
| 简体中文 | [城市夜生活舒适榜](zh-hans-night.png) | [横版分享图](../../../site/share/v1.4.6/zh-hans-night.png) |

For other months, local seasons or a country or area, choose your filters in the [explorer](https://lisiqi1983.github.io/global-city-thermal-comfort/night.html) and download the chart for that selection. The [scoring method](../../../METHODS.md#nighttime-outdoor-thermal-comfort) and [v1.4.0 data](https://github.com/lisiqi1983/global-city-thermal-comfort/tree/v1.4.0) apply to all three languages. The annual daytime, monthly and seasonal graphics are available in [graphic edition v1.4.4](../v1.4.4/README.md).

To reproduce the charts, install the [site dependencies](../../../site/requirements.txt) and Playwright Chromium, then run `python site/build_pages.py` followed by `python site/build_rank_graphics.py`. To use an installed browser, pass its Chromium channel with `--channel`.

Credit Global City Thermal Comfort contributors, graphic edition v1.4.6 and data edition v1.4.0. Original graphics are distributed under [CC BY 4.0](../../../LICENSE-DATA.md). Flag drawings are from [flag-icons 7.6.0](../../../site/flags/v7.6.0/LICENSE.txt).
