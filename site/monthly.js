"use strict";
async function showMonthly() {
  const rows = await load("data/calendar_rankings.csv?v=1.2.0", ",");
  const qs = new URLSearchParams(location.search);
  const groups = new Map(), profiles = new Map();
  for (const r of rows) {
    r.search = locationKey(r);
    if (!groups.has(r.calendar_month)) groups.set(r.calendar_month, []);
    if (!profiles.has(r.city_id)) profiles.set(r.city_id, []);
    groups.get(r.calendar_month).push(r);
    profiles.get(r.city_id).push(r);
  }
  const month = field("month"), query = field("query");
  months.forEach((name,i) => month.add(new Option(name, String(i+1))));
  month.value = groups.has(qs.get("month")) ? qs.get("month") : "1";
  query.value = qs.get("q") || "";
  let selected = profiles.has(qs.get("city")) ? qs.get("city") : null;
  function profile() {
    field("profile").hidden = !selected;
    if (!selected) return;
    const series = profiles.get(selected);
    field("profile-title").textContent = series[0].city + " across the year";
    field("profile-area").textContent = series[0].country_or_area + " · Climate area: " + series[0].climate_area;
    field("calendar").replaceChildren(...series.map(r => {
      const button = document.createElement("button");
      button.setAttribute("aria-pressed", String(month.value === r.calendar_month));
      button.append(node("span", months[Number(r.calendar_month)-1]), node("strong", points(r.comfort_score) + " points"), node("small", "Global rank " + r.rank));
      button.onclick = () => { month.value = r.calendar_month; update(); };
      return button;
    }));
  }
  function syncUrl() {
    const url = new URL(location.href);
    for (const [key,value] of [["month",month.value],["q",query.value.trim()],["city",selected]]) {
      if (value) url.searchParams.set(key,value); else url.searchParams.delete(key);
    }
    history.replaceState(null,"",url);
  }
  const render = paginate(() => groups.get(month.value).filter(r => r.search.includes(searchKey(query.value.trim()))), r =>
    fillTableRow([r.rank, cityLabel(r, () => { selected = r.city_id; profile(); syncUrl(); field("profile").scrollIntoView({block:"start"}); }), r.country_or_area,
      points(r.comfort_score), pct(r.neutral_fraction), pct(r.cold_fraction), pct(r.heat_fraction)]));
  function update() { render(); profile(); syncUrl(); }
  month.onchange = update; query.oninput = update; update();
}
showMonthly().catch(showError);
