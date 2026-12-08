"use strict";
async function showMonthly() {
  const [rows] = await Promise.all([load("data/calendar_rankings.csv?v=1.2.0", ","), loadPlaces()]);
  const qs = new URLSearchParams(location.search);
  const groups = new Map(), profiles = new Map();
  for (const r of rows) {
    r.search = searchablePlace(r);
    if (!groups.has(r.calendar_month)) groups.set(r.calendar_month, []);
    if (!profiles.has(r.city_id)) profiles.set(r.city_id, []);
    groups.get(r.calendar_month).push(r);
    profiles.get(r.city_id).push(r);
  }
  for (const monthRows of groups.values()) rankWithinCountries(monthRows);
  const month = field("month"), country = field("country"), query = field("query");
  const rankHeader = field("country-rank");
  months.forEach((name,i) => month.add(new Option(name, String(i+1))));
  month.value = groups.has(qs.get("month")) ? qs.get("month") : "1";
  setCountryOptions(country, groups.get(month.value), qs.get("country"));
  query.value = qs.get("q") || "";
  let selected = profiles.has(qs.get("city")) ? qs.get("city") : null;
  function profile() {
    field("profile").hidden = !selected;
    if (!selected) return;
    const series = profiles.get(selected);
    field("profile-title").textContent = tr("profileTitle", {city:cityName(series[0])});
    field("profile-area").textContent = countryName(series[0]) + " · " + tr("climateArea", {area:areaName(series[0])});
    field("calendar").replaceChildren(...series.map(r => {
      const button = document.createElement("button");
      button.setAttribute("aria-pressed", String(month.value === r.calendar_month));
      button.append(node("span", months[Number(r.calendar_month)-1]), node("strong", tr("points", {n:points(r.comfort_score)})), node("small", tr("rank", {n:r.rank})));
      if (country.value) button.append(document.createElement("br"), node("small", rankHeader.getAttribute("aria-label") + " · " + r.countryRank));
      button.onclick = () => { month.value = r.calendar_month; update(); };
      return button;
    }));
  }
  function syncUrl() {
    const url = new URL(location.href);
    for (const [key,value] of [["month",month.value],["country",country.value],["q",query.value.trim()],["city",selected]]) {
      if (value) url.searchParams.set(key,value); else url.searchParams.delete(key);
    }
    saveState(url);
  }
  const render = paginate(() => {
    const search = fold(query.value.trim());
    return groups.get(month.value).filter(r => (!country.value || r.iso3 === country.value) && r.search.includes(search));
  }, r => {
    const ranks = country.value ? [r.rank, r.countryRank] : [r.rank];
    return fillTableRow([...ranks, cityLabel(r, () => { selected = r.city_id; profile(); syncUrl(); field("profile").scrollIntoView({block:"start"}); }), countryName(r),
      points(r.comfort_score), pct(r.neutral_fraction), pct(r.cold_fraction), pct(r.heat_fraction)]);
  });
  function update(reset = true) {
    if (selected && country.value && profiles.get(selected)[0].iso3 !== country.value) selected = null;
    rankHeader.hidden = !country.value;
    render(reset); profile(); syncUrl();
  }
  country.onchange = month.onchange = () => update();
  query.oninput = () => update();
  update(false);
  if (selected && location.hash === "#profile") field("profile").scrollIntoView({block:"start"});
}
showMonthly().catch(showError);
