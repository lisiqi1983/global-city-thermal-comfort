# Contributing

Siqi Li started Global City Thermal Comfort. Residents, translators, journalists and researchers can help check the rankings.

## Choose a first contribution

| Open task | A contribution we can verify |
| --- | --- |
| [Verify a local city name or government seat (#1)](https://github.com/lisiqi1983/global-city-thermal-comfort/issues/1) | Comment with the city ID, the wording used locally, a public source and the affected chart. For mainland China, distinguish the qualifying jurisdiction from its government seat. |
| [Reproduce Lima's February and June results (#2)](https://github.com/lisiqi1983/global-city-thermal-comfort/issues/2) | Sum the valid hours and the hours without thermal stress for each calendar month across twenty years. Show how you obtain 52.1% for February and 94.4% for June. |
| [Compare the score with the share of hours without thermal stress (#3)](https://github.com/lisiqi1983/global-city-thermal-comfort/issues/3) | Compare all 689 positions. Lisbon ranks 9th by the published score and 17th by hours in the band. Share a reproducible comparison and illustrate what the two measures tell readers. |

A comment on an issue is enough to get started. For a code, data or chart change, fork the repository and open a pull request. Maintainers review proposed changes before merging them. A different activity window or new stress thresholds require recalculation from the [hourly weather archives](METHODS.md#rebuild-from-hourly-archives).

## How changes enter a release

### Website, localization and city details

Edit `site/templates/` and the keyed text in `site/locales/page-text.tsv` (HTML) or `site/locales/messages.tsv` (interactive labels). The published HTML and files in `site/bundles/` are build outputs. A new translation uses a BCP 47 tag, stable URL directory, native language name, writing direction and fallback in `site/locales/languages.json`. Keep the existing public language routes and stable city IDs. Follow the [localization guide](site/locales/README.md) and add a labeled column to each catalog and preserve all named placeholders. A city name may fall back to its published name. Aliases remain searchable across languages.

Install `python -m pip install -r site/requirements.txt`, then rebuild with `python site/build_pages.py`. For place-name changes first run `python site/build_places.py`. After data changes run `python site/build_rank_slices.py` and `python site/build_city_details.py`, then the Pages build. Both data generators accept `--check` to compare the checked-in artifacts with their source tables. Run `python site/check_locales.py` to validate the catalogs and language routes. Review the first twenty annual rows before and after enabling JavaScript, filters and city links in each published language. With Playwright installed run `python site/check_home.py`, `python site/check_explorer_ui.py`, `python site/check_city_details.py` and `python site/check_rank_graphics.py`.

Follow the [graphic build instructions](figures/editions/v1.4.4/README.md#rebuild) for posters and social cards. Give each graphic edition its own asset directory and tag to keep earlier citations working.

* **Report a correction.** Open an [issue](https://github.com/lisiqi1983/global-city-thermal-comfort/issues) with the edition, city ID or display name, the affected file or chart, and a public source or worked example. A maintainer can record feedback received outside GitHub. A local-language place name is welcome alongside an English explanation.
* **Propose a change.** State the question, affected data, units and source terms. A pull request should include the smallest reproducible change and the checks you ran. Public documentation, code and data fields use English. Local-language charts use the same city IDs and results.
* **Change a method.** Discuss the sample, threshold, time window, weighting, missing data and tie rule before changing a published table. Compare the effect across the full sample. A separately named comparison can be useful even when the annual score stays the same.
* **Release a correction or extension.** Rebuild from a clean checkout and run the checks in the README. Verify the CSV against Pages and any affected figures. Use a new tag and explain the affected outputs in its release notes. Keep older citations working and credit accepted contributions by the contributor’s chosen public name or handle.

Include a source and reuse terms for new inputs. See [Sources](SOURCES.md), [software licence](LICENSE) and [data licence](LICENSE-DATA.md).

## Before publishing changes

Run `python rank.py --check`, `python calendar_rankings.py --check`, `python seasonal_rankings.py --check` and `python night_rankings.py --check` in a clean checkout. The repository workflow runs these checks on pushes and pull requests. For a change to hourly physics or window selection, also rebuild the affected aggregates using the archive instructions in [METHODS.md](METHODS.md). Compare the local-quarter and fixed-month outputs separately, including a cross-year season and a city with little seasonal temperature change. Update the data dictionary, versioned citations and Pages references when changing a published method or table.

For a night-window change, compare the evening-start month across midnight, both study edges, fractional UTC offsets and clock changes. Test one-month, all-year and December–February travel ranges against the CLI export. Confirm exact ties share the same worldwide and within-country ranks before rounding.

For an exhaustive check of the interactive travel range, install Playwright for Python, run `python -m playwright install chromium`, then run `python site/check_night_ranges.py`. It compares all 144 browser month ranges to the Python exporter, including full-precision ranks and all exposure metrics.

The responsive ranking rows and downloads share the published exposure fractions, place flags and score display rules. Run `python site/check_explorer_ui.py` with Playwright to check the two views, scoped results, phones and wide screens. The coverage map can be rebuilt with `python site/build_coverage_map.py` (Pillow and access to the pinned Natural Earth land outline). The map uses the released weather-grid weights.
