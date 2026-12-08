# Website languages

Each language has a permanent URL. English uses the project root, Spanish uses `es/`, and Simplified Chinese uses `zh-hans/`. The language switch carries the query string and fragment, including the active comparison, country, month range and city ID. Search and ranking operate on the same city IDs and numeric scores in every language.

## Edit a translation

- Keep the message key when revising its wording. HTML templates under `site/templates/` use `{{msg:key}}` for visible text, titles, descriptions and accessible labels. Their translations live in [page-text.tsv](page-text.tsv). Each translation is plain text and is escaped when the page is built.
- [messages.tsv](messages.tsv) contains the strings used by the interactive rankings and the downloadable charts. Keep named placeholders such as `{city}` and `{rank}` in every translation. The translator can change their order. For counts, the browser chooses a form using `Intl.PluralRules`; each message family has an `.other` form.
- Keys starting with `city.` supply the city detail view. The build writes a separate file for each language. Opening the view loads its file alongside the selected city’s metrics.
- [city-labels.tsv](city-labels.tsv) and [provinces.tsv](provinces.tsv) hold editorial place names. The compact shared index also retains original names, government-seat names and aliases so a reader can search in another script. Display labels follow the current language and its configured fallbacks, then use the name in the published data. Changing a spelling preserves the city ID.

## Add a language

1. Add its BCP 47 tag to [languages.json](languages.json) with a unique URL path, its native name, writing direction, Open Graph locale and fallback. The URL path can differ from the tag, as `zh-hans/` does from `zh-Hans`.
2. Add a column named by the tag to both translation tables and translate their entries. Add any plural forms required by the language. Add editorial place-name columns where local usage differs from CLDR or the published name.
3. Run `python site/build_places.py` after language or place-name changes (Babel and pycountry). Run `python site/build_pages.py` to rebuild the HTML, bundles and single-language catalogs. Refer to the current graphics edition when rebuilding posters and social cards.
4. Run `python site/check_locales.py` to check translation placeholders, metadata, the native-name selector and reciprocal language links. Run `python site/check_locales.py --browser` with Playwright to exercise real language switches while keeping a filtered comparison. Check dates, decimals, long names, keyboard use and the layout at phone and desktop sizes in the new language.
