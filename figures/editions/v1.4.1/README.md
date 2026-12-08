# City comfort ranking graphics

These posters show the first 20 entries in each selected comparison. Download a different country, month, season, travel window or page from the explorer. Choose **Chart this page of results**, then **Download chart (PNG)**. The export follows the active filters and keeps the published ranks.

| Comparison | English | Español | 简体中文 |
| --- | --- | --- | --- |
| Annual, 07:00–22:00 | [Poster](en-annual.png) | [Cartel](es-annual.png) | [全年榜图](zh-hans-annual.png) |
| June, 07:00–22:00 | [Poster](en-monthly.png) | [Cartel](es-monthly.png) | [6 月榜图](zh-hans-monthly.png) |
| Winter warmth, locally coldest quarter, default 2× | [Poster](en-seasonal.png) | [Cartel](es-seasonal.png) | [避寒榜图](zh-hans-seasonal.png) |
| Summer coolness, locally warmest quarter, default 2× | [Poster](en-summer.png) | [Cartel](es-summer.png) | [避暑榜图](zh-hans-summer.png) |
| Annual nights, 20:00–02:00 | [Poster](en-night.png) | [Cartel](es-night.png) | [夜间榜图](zh-hans-night.png) |

Each city has a score on the 0–100 scale and an equal-width bar for the three shares of valid exposure hours. The middle segment uses the UTCI limits printed on the graphic. Seasonal rows show the actual months scored. The score reflects the severity as well as the duration of exposure outside the band. Equal scores at full precision share a rank. A value below 100 that rounds to 100.00 is shown as <100.00. The poster identifies the results page when a selection spans several pages.

[Landscape share cards](../../../site/share/v1.4.1/) · [Annual data v1.1.0](https://github.com/lisiqi1983/global-city-thermal-comfort/tree/v1.1.0) · [Monthly v1.2.0](https://github.com/lisiqi1983/global-city-thermal-comfort/tree/v1.2.0) · [Seasonal v1.3.0](https://github.com/lisiqi1983/global-city-thermal-comfort/tree/v1.3.0) · [Nighttime v1.4.0](https://github.com/lisiqi1983/global-city-thermal-comfort/tree/v1.4.0)

## Rebuild

Install Playwright for Python, then run `python -m playwright install chromium` and `python site/build_rank_graphics.py` from the repository root. The builder uses the live page renderer for both the portrait PNGs and the 1200 × 630 social cards. An installed Chromium channel can be selected with `--channel`. System fonts affect text metrics and the pixel rendering. The published PNGs are the reference images for this edition.

The visual references include [Datawrapper’s percentage-bar example](https://www.datawrapper.de/docs/how-to-create-a-stacked-bar-chart) and [Our World in Data’s electricity-source comparison](https://ourworldindata.org/grapher/share-electricity-source-facet). The charts here are drawn from the project’s own published data. Credit Global City Thermal Comfort contributors, the graphic and data editions printed on the image, and [CC BY 4.0](../../../LICENSE-DATA.md).
