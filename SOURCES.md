# Sources, attribution and reuse

The table identifies the inputs behind the published results. The release includes the project's implementation, city roster, grid weights, monthly exposure sums and ranking. Weather archives, original population workbooks, map files and third-party website tables remain with their providers.

| Input and credit | Use in this study | Source and terms |
| --- | --- | --- |
| Copernicus Climate Change Service (C3S), ECMWF. ERA5 hourly data on single levels. Accessed December 2026 through the Open-Meteo Weather API Database on AWS Open Data. | Air and dew-point temperatures, horizontal wind and precipitation/snow. Subset to urban grids, time-averaged and converted to UTCI exposures. | [ERA5 dataset and DOI](https://doi.org/10.24381/cds.adbb2d47) · [Open-Meteo AWS archive, CC BY 4.0](https://registry.opendata.aws/open-meteo/) · [Copernicus attribution](https://confluence.ecmwf.int/pages/viewpage.action?pageId=673321178) |
| NASA Langley Research Center, Prediction Of Worldwide Energy Resources (POWER) Project, funded by the NASA Earth Science Division. Hourly CERES SYN1deg UTC archive, POWER version 10.0.0 in the Zarr metadata, accessed 7 December 2026. | Shortwave and longwave fluxes and solar zenith converted to body-absorbed flux and mean radiant temperature, then used in UTCI. | [NASA POWER CERES SYN1deg](https://power.larc.nasa.gov/docs/methodology/data/derived/syn1deg/) · [POWER referencing guide](https://power.larc.nasa.gov/docs/referencing/) |
| United Nations, Department of Economic and Social Affairs, Population Division (2025). World Urbanization Prospects 2025, Online Data, file F21. © 2025 United Nations, CC BY 3.0 IGO. | City identifiers, names, countries/areas and the population threshold for 439 urban centres. Selected records and standardized display names. | [WUP downloads](https://population.un.org/wup/downloads) · [WUP licensing and citation](https://population.un.org/wup/assets/Publications/undesa_pd_2025_faq_wup25.pdf) · [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/) |
| European Commission, Joint Research Centre (JRC). GHS-WUP-MTUC R2025A urban-centre boundaries, GHS-WUP-POP R2025A (2025 epoch, 1 km, World Mollweide), and GHSL settlement classification. © European Union. | Matched urban footprints to government seats, clipped boundaries, aggregated resident counts to ERA5 nodes and normalized within each city. The two town footprints use GHS-SMOD. | [Urban centres](https://human-settlement.emergency.copernicus.eu/ghs_wup_mtuc_r2025a.php) · [Population grid and citation](https://doi.org/10.2905/adba95af-db56-4569-acd3-9513201eba30) · [GHSL use conditions](https://human-settlement.emergency.copernicus.eu/datasets.php) |
| National Bureau of Statistics of China and local census authorities, Seventh National Population Census (2020). Figures checked through China Population Atlas and the sources linked for each city. | Eligibility of mainland jurisdictions. The release provides the inclusion decision and reference URLs. Site-compiled numeric population columns, translations and original tables are excluded. | [National Bureau of Statistics of China](https://www.stats.gov.cn/english/) · [National census bulletin](https://www.stats.gov.cn/sj/tjgb/rkpcgb/qgrkpcgb/202302/t20230206_1902007.html) · [NBS terms](https://www.stats.gov.cn/english/nbs/200701/t20070104_59236.html) · [Population Atlas sources](https://chinacensus.org/en/data-sources/) · [Population Atlas terms](https://chinacensus.org/en/terms/) |
| Administrative reference material. Government seat addresses, cn-pcas-geo, and administrative outlines accessed through DataV. | Identified the seat and clipped the urban footprint. The government-seat locations and boundary datasets used during preparation are not redistributed. | [Administrative centres](https://github.com/simonkuang/cn-pcas-geo) · [DataV boundary reference](https://datav.aliyun.com/portal/school/atlas/area_selector) |

Modified Copernicus Climate Change Service information, retrieved in 2026. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.

The UN geographic designations identify data records. The rankings and interpretations are the work of this project.

## Mainland administrative inputs

The mainland footprint workflow located government seats using administrative references, including coordinates attributed by cn-pcas-geo to Amap. It also used Amap administrative boundaries distributed through Alibaba Cloud DataV GeoAtlas to clip candidate urban areas and select the final footprint. Alibaba Cloud describes the GeoAtlas data as available for learning and exchange. The maintainers have not established a separate commercial reuse permission for these administrative inputs. The published values are population weights and aggregate exposure statistics; the original boundaries and seat coordinate files are held by the providers. The project's licence covers the contributors' own rights only.

[DataV usage notice](https://help.aliyun.com/zh/datav/datav-7-0/user-guide/datav-geoatlas-widgets/) · [cn-pcas-geo source statement](https://github.com/simonkuang/cn-pcas-geo) · [Licence scope](LICENSE-DATA.md)

## Time zone assignments

The international roster's IANA time zone identifiers were assigned by point lookup with timezonefinder 9.2.0 and timezonefinder-data 4.2026.6. Time zone boundary data are derived from timezone-boundary-builder and © OpenStreetMap contributors, licensed under the Open Database License (ODbL) 1.0. The software is MIT-licensed. The published roster contains the resulting zone identifiers. The time zone boundary polygons are available from their providers. Mainland rows use Asia/Shanghai.

[timezonefinder licences](https://github.com/jannikmi/timezonefinder#license) · [timezone-boundary-builder](https://github.com/evansiroky/timezone-boundary-builder) · [OpenStreetMap attribution and licence](https://www.openstreetmap.org/copyright)

## Local-language charts

The multilingual Pages site uses the same city IDs, rankings and exposure tables in all three languages. Country display names and matched time-zone city labels in the search index use Unicode CLDR through Babel with ISO country codes from pycountry. Additional local spellings are drawn from the chart register and the project's editorial city-name table. The index preserves the published spelling as a search term. [Unicode data licence](licenses/Unicode-3.0.txt) · [Editorial city names](site/locales/city-labels.tsv)

The v1.1.2 gallery uses Unicode CLDR territory display names exposed by Babel 2.19.0 and locale-specific number formatting in Chromium. The underlying city identifiers, geographic footprint and scores come from the versioned study data. Chart headings, publication-language selections and local city spellings are editorial. Mainland Chinese names are joined to the study's Chinese-language register by city ID. Original study spellings are provided as secondary labels where applicable.

[Unicode CLDR](https://cldr.unicode.org/) · [Unicode data licence](licenses/Unicode-3.0.txt) · [Local-language gallery](figures/local/README.md)

## Outdoor travel and relocation inputs

The outdoor travel and relocation editions add the following environmental inputs. The published tables contain resident-weighted exposure statistics and model scores.

- **Satellite-derived particulate matter.** SatPM V6.GL.03 from Washington University in St. Louis provides annual near-surface PM₂.₅ estimates. The project sampled resident cells, calculated the 2020–2024 mean, transformed the concentrations into air preference points and aggregated them by urban footprint. The provider notes that some inputs have coarser effective resolution than the 0.01° output grid. Credit Shen, S., Li, C., van Donkelaar, A., Jacobs, N., Wang, C. and Martin, R. V. (2024). [Data, documentation and CC BY 4.0 licence](https://www.satpm.org/v6-gl-03) · [Algorithm](https://doi.org/10.1021/acsestair.3c00054)
- **Terrain.** Elevations use the open Terrain Tiles collection in Terrarium encoding, assembled by Mapzen and contributors. Resident-weighted summary elevations and the derived correction factors use terrain sampled at 1 km population cells. The collection combines regional products with different licences. Required credits include the USGS (3DEP, GMTED2010 and SRTM), NOAA (ETOPO1), EU-funded Copernicus EU-DEM, the national mapping providers for Australia, Austria, Canada, Mexico, New Zealand, Norway and the United Kingdom, and the DigitalGlobe/NSF ArcticDEM contributors. [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) · [Provider credits, funding acknowledgements and licence terms](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)
- **Scoring evidence.** Scientific references for air pollution, altitude and the solar position calculation appear alongside the relevant assumptions in the [outdoor methods](OUTDOOR_METHODS.md).
- **Coastal elevation correction.** One occupied grid cell in Kitakyushu returned a terrain-tile elevation of −2,042 m. Japan's Geospatial Information Authority reports no land height at its centre. Of four points 300 m away in the cardinal directions, two have land heights (7.2 and 3.1 m). Their median, 5.15 m, is the elevation used for that cell. [Geospatial Information Authority of Japan, elevation service](https://maps.gsi.go.jp/development/elevation_s.html)

## Scientific references

- Bröde et al. (2012). Deriving the operational procedure for the Universal Thermal Climate Index (UTCI). [International Journal of Biometeorology](https://doi.org/10.1007/s00484-011-0454-1)
- ECMWF Forecast User Guide. Thermal parameters and the UTCI stress categories. [Guide](https://confluence.ecmwf.int/spaces/FUG/pages/673551030/Section+8.1.18+Thermal+parameters)
- Di Napoli, Hogan and Pappenberger (2020). Mean radiant temperature from global-scale numerical weather prediction models. [International Journal of Biometeorology](https://doi.org/10.1007/s00484-020-01900-5)
- ECMWF thermofeel. The project imports the published UTCI implementation and saturation vapour pressure functions. Software dependencies retain their own licences. [thermofeel](https://github.com/ecmwf/thermofeel)

## How to credit a reuse

For a chart based on this release, a suitable credit is: “Source: Global City Thermal Comfort contributors, v1.4.7 (2026), CC BY 4.0. Weather: Copernicus C3S/ECMWF via Open-Meteo and NASA POWER/CERES. Population and footprints: UN DESA, EC-JRC/GHSL and China's Seventh National Population Census.” Link to the repository and the licence and indicate your changes, for example, “Selected ten cities and rounded to one decimal.” Preserve the relevant provider notices when using third-party fields or their source datasets.

## Calendar and seasonal editions

The v1.2.0 calendar-month tables aggregate the released monthly exposures. The additional v1.3.0 seasonal table aggregates ERA5 2 m air-temperature intervals and UTCI values derived with the same CERES radiation, city footprints, population weights and time zones described above. The new Parquet contains city-level weighted sums and hours. The project chose the seasonal bands, weights and local-quarter comparison. The existing source-specific attribution and mainland administrative-input qualifications apply to these editions. Cite the comparison, profile and release tag when reusing a table or chart.

## Nighttime extension

The v1.4.0 night inputs were reconstructed from the hourly ERA5 and NASA POWER/CERES archives using the same population weights, city footprints and source terms listed above. The project selects the 20:00–02:00 civil-time window and assigns post-midnight exposure to the evening-start date using the city roster's IANA time zones. The released CSVs contain project-derived aggregates and rankings. Cite the version, local clock window, comparison period and any country or area filter when reusing a result.

## Geographic marks on ranking graphics

The small flags on the v1.4.2 ranking graphics come from [flag-icons 7.6.0](https://github.com/lipis/flag-icons/tree/v7.6.0), copyright Panayiotis Lipiridis, distributed under its [MIT license](site/flags/v7.6.0/LICENSE.txt). They identify the existing country or area grouping. The atlas and its checksum-pinned builder are included in the repository. Province names come from the city roster and its [display translations](site/locales/provinces.tsv).

## Website coverage map

The annual explorer places each urban area at the population-weighted centre of its released weather-grid cells. The markers show study coverage. Land outlines come from the [Natural Earth 1:110m land dataset](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/), which is [public domain](https://www.naturalearthdata.com/about/terms-of-use/). The [map build script](site/build_coverage_map.py) pins the outline revision and uses the Equal Earth projection.
