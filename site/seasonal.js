"use strict";

function showSeasons() {
  const qs = new URLSearchParams(location.search);
  const aim = field("aim"), period = field("period"), profile = field("profile");
  const country = field("country"), query = field("query");
  period.add(new Option(tr("quarter"), "local_quarter"));
  months.forEach((name, i) => period.add(new Option(name, String(i + 1).padStart(2, "0"))));
  for (const control of [aim, period, profile]) {
    if ([...control.options].some(o => o.value === qs.get(control.id))) control.value = qs.get(control.id);
  }
  const requestedCountry = qs.get("country") ?? (qs.get("scope") === "mainland" ? "CHN" : "");
  query.value = qs.get("q") || "";
  let rows;
  function monthLabel(row) {
    const first = shortMonths[Number(row.start_month) - 1];
    return row.period === "local_quarter" ? first + "–" + shortMonths[Number(row.end_month) - 1] : first;
  }
  const render = paginate(() => {
    const q = fold(query.value.trim());
    return rows.filter(r => (!country.value || r.iso3 === country.value) && r.search.includes(q));
  }, r => {
    const ranks = country.value ? [r.rank, r.countryRank] : [r.rank];
    return fillTableRow([...ranks, cityLabel(r), monthLabel(r), points(r.comfort_score), countryName(r),
      decimal(r.mean_air_c,1) + " °C", points(r.cold_loss), points(r.heat_loss), pct(r.target_fraction),
      decimal(r.local_season_range_c,1) + " °C"]);
  });
  const select = switchRanking((table, reset) => {
    rows = table;
    if (country.disabled) {
      setCountryOptions(country, rows, requestedCountry);
      country.disabled = false;
    }
    field("local-head").hidden = !country.value;
    const example = rows[0];
    field("formula").textContent = tr("formula", {lo:Number(example.target_low_c), hi:Number(example.target_high_c),
      cold:Number(example.cold_weight).toLocaleString(locale), heat:Number(example.heat_weight).toLocaleString(locale)});
    render(reset);
    const url = new URL(location.href);
    for (const control of [period, aim, profile]) url.searchParams.set(control.id, control.value);
    url.searchParams.delete("scope");
    for (const [key, value] of [["country", country.value], ["q", query.value.trim()]]) {
      if (value) url.searchParams.set(key, value); else url.searchParams.delete(key);
    }
    saveState(url);
  });
  function update(reset = true) {
    const key = ["seasonal", profile.value, aim.value, period.value].join("/");
    field("download").href = asset("data/seasonal/" + profile.value + ".csv");
    return select(key, () => { field("formula").textContent = ""; return readRankSlice(key); }, reset);
  }
  for (const control of [period, aim, country, profile]) control.onchange = () => update();
  query.oninput = () => update();
  return update(false);
}
showSeasons().catch(showError);
