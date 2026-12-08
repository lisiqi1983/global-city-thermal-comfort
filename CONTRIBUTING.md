# Contributing

Siqi Li started Global City Thermal Comfort. Residents, translators, journalists and researchers can help check the rankings.

* **Report a correction.** Open an [issue](https://github.com/lisiqi1983/global-city-thermal-comfort/issues) with the edition, city ID or display name, the affected file or chart, and a public source or worked example. A maintainer can record feedback received outside GitHub. A local-language place name is welcome alongside an English explanation.
* **Propose a change.** State the question, affected data, units and source terms. A pull request should include the smallest reproducible change and the checks you ran. Public documentation, code and data fields use English. Local-language charts use the same city IDs and results.
* **Change a method.** Discuss the sample, threshold, time window, weighting, missing data and tie rule before changing a published table. Compare the effect across the full sample. A separately named comparison can be useful even when the annual score stays the same.
* **Release a correction or extension.** Rebuild from a clean checkout and run the checks in the README. Verify the CSV against Pages and any affected figures. Use a new tag and explain the affected outputs in its release notes. Keep older citations working and credit accepted contributions by the contributor’s chosen public name or handle.

Include a source and reuse terms for new inputs. See [Sources](SOURCES.md), [software licence](LICENSE) and [data licence](LICENSE-DATA.md).

## Before publishing changes

Run `python rank.py --check`, `python calendar_rankings.py --check` and `python seasonal_rankings.py --check` in a clean checkout. The repository workflow runs these checks on pushes and pull requests. For a change to hourly physics or window selection, also rebuild the affected aggregates using the archive instructions in [METHODS.md](METHODS.md). Compare the local-quarter and fixed-month outputs separately, including a cross-year season and a city with little seasonal temperature change. Update the data dictionary, versioned citations and Pages references when changing a published method or table.
