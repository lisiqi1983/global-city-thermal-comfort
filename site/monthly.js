"use strict";

function showMonthly() {
  const qs = new URLSearchParams(location.search);
  const month = field("month"), country = field("country"), query = field("query");
  const rankHeader = field("country-rank");
  months.forEach((name, i) => month.add(new Option(name, String(i + 1))));
  month.value = [...month.options].some(o => o.value === qs.get("month")) ? qs.get("month") : "1";
  query.value = qs.get("q") || "";
  let selected = qs.get("city"), scrollToProfile = location.hash === "#profile";
  let rows, roster, profileRequest = 0;
  const calendars = new Map();

  function syncUrl() {
    const url = new URL(location.href);
    for (const [key, value] of [["month",month.value],["country",country.value],["q",query.value.trim()],["city",selected]]) {
      if (value) url.searchParams.set(key, value); else url.searchParams.delete(key);
    }
    saveState(url);
  }
  async function profile() {
    const request = ++profileRequest;
    field("profile").hidden = !selected;
    if (!selected) return;
    const city = roster.get(selected);
    field("profile-title").textContent = tr("profileTitle", {city:cityName(city)});
    field("profile-area").textContent = countryName(city) + " · " + tr("climateArea", {area:areaName(city)});
    if (scrollToProfile) {
      field("profile").scrollIntoView({block:"start"});
      scrollToProfile = false;
    }
    const id = selected;
    if (!calendars.has(id)) {
      field("calendar").textContent = tr("loading");
      const pending = fetch(asset("site/city-data/v1.4.4/" + encodeURIComponent(id) + ".json"))
        .then(response => {
          if (!response.ok) throw Error("Unable to load monthly profile");
          return response.json();
        }).then(data => data.day).catch(error => {
          calendars.delete(id);
          throw error;
        });
      calendars.set(id, pending);
    }
    try {
      const series = await calendars.get(id);
      if (request !== profileRequest) return;
      field("calendar").replaceChildren(...series.map(([rank, localRank, score], i) => {
        const value = String(i + 1);
        const button = document.createElement("button");
        button.setAttribute("aria-pressed", String(month.value === value));
        button.append(node("span", months[i]), node("strong", tr("points", {n:points(score)})), node("small", tr("rank", {n:rank})));
        if (country.value) button.append(document.createElement("br"), node("small", rankHeader.getAttribute("aria-label") + " · " + localRank));
        button.onclick = () => { month.value = value; update(); };
        return button;
      }));
    } catch {
      if (request === profileRequest) field("calendar").textContent = tr("error");
    }
  }
  const render = paginate(() => {
    const search = fold(query.value.trim());
    return rows.filter(r => (!country.value || r.iso3 === country.value) && r.search.includes(search));
  }, r => {
    const ranks = country.value ? [r.rank, r.countryRank] : [r.rank];
    return fillTableRow([...ranks, cityLabel(r, () => {
      selected = r.city_id; scrollToProfile = true; profile(); syncUrl();
    }), countryName(r), points(r.comfort_score), pct(r.neutral_fraction), pct(r.cold_fraction), pct(r.heat_fraction)]);
  });
  const select = switchRanking((table, reset) => {
    rows = table;
    if (!roster) {
      roster = new Map(rows.map(r => [r.city_id, r]));
      setCountryOptions(country, rows, qs.get("country"));
    }
    if (selected && (!roster.has(selected) || country.value && roster.get(selected).iso3 !== country.value)) selected = null;
    rankHeader.hidden = !country.value;
    render(reset); syncUrl(); profile();
  });
  function update(reset = true) {
    const key = "monthly/" + month.value.padStart(2, "0");
    return select(key, () => readRankSlice(key), reset);
  }
  country.onchange = month.onchange = () => update();
  query.oninput = () => update();
  return update(false);
}
showMonthly().catch(showError);
