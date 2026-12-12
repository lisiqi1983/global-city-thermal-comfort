"use strict";

function showMonthly() {
  const qs = new URLSearchParams(location.search);
  const month = field("month"), country = field("country"), query = field("query");
  const rankHeader = field("country-rank");
  months.forEach((name, i) => month.add(new Option(name, String(i + 1))));
  month.value = [...month.options].some(o => o.value === qs.get("month")) ? qs.get("month") : "1";
  query.value = qs.get("q") || "";
  let selected = /^#city-(\d+)$/.exec(location.hash)?.[1] || qs.get("city");
  let scrollToProfile = location.hash === "#profile";
  let rows, roster, profileRequest = 0;

  function syncUrl() {
    const url = new URL(location.href);
    for (const [key, value] of [["month",month.value],["country",country.value],["q",query.value.trim()],["city",selected]]) {
      if (value) url.searchParams.set(key, value); else url.searchParams.delete(key);
    }
    if (!selected && url.hash === "#profile") url.hash = "";
    saveState(url);
  }
  async function profile() {
    const request = ++profileRequest;
    field("profile").hidden = !selected;
    if (!selected) {
      scrollToProfile = false;
      field("profile-title").textContent = field("profile-area").textContent = "";
      field("calendar").replaceChildren();
      return;
    }
    const city = roster.get(selected);
    field("profile-title").textContent = tr("profileTitle", {city:cityName(city)});
    field("profile-area").textContent = countryName(city) + " · " + tr("climateArea", {area:areaName(city)});
    if (scrollToProfile) {
      field("profile").scrollIntoView({block:"start"});
      scrollToProfile = false;
    }
    field("calendar").textContent = tr("loading");
    try {
      const series = (await explorerUI.cityData(selected)).day;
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
    const matches = rows.filter(r => (!country.value || r.iso3 === country.value) && matchesSearch(r.search, query.value));
    if (matches.length === 1) selected = matches[0].city_id;
    else if (selected && !matches.some(row => row.city_id === selected)) selected = null;
    return matches;
  }, r => {
    const ranks = country.value ? [r.rank, r.countryRank] : [r.rank];
    return fillTableRow([...ranks, cityLabel(r, () => {
      if (selected === r.city_id) return;
      selected = r.city_id;
      updateGuideCity(selected);
      profile();
      syncUrl();
    }), countryName(r), points(r.comfort_score), pct(r.neutral_fraction), pct(r.cold_fraction), pct(r.heat_fraction)]);
  }, () => selected);
  const select = switchRanking((table, reset) => {
    rows = table;
    if (!roster) {
      roster = new Map(rows.map(r => [r.city_id, r]));
      setCountryOptions(country, rows, qs.get("country"));
    }
    rankHeader.hidden = !country.value;
    render(reset); syncUrl(); profile();
  });
  function update(reset = true) {
    const key = "monthly/" + month.value.padStart(2, "0");
    return select(key, () => readRankSlice(key), reset);
  }
  country.onchange = month.onchange = () => update();
  query.oninput = () => { selected = null; update(); };
  return update(false);
}
showMonthly().catch(showError);
