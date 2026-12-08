"use strict";
const queryParams = new URLSearchParams(location.search);
for (const name of ["aim", "profile"]) {
  if (Array.from(field(name).options).some(o => o.value === queryParams.get(name))) field(name).value = queryParams.get(name);
}
field("query").value = queryParams.get("q") || "";
field("period").add(new Option(tr("quarter"), "local_quarter"));
months.forEach((name,i) => field("period").add(new Option(name, String(i+1).padStart(2,"0"))));
if (Array.from(field("period").options).some(o => o.value === queryParams.get("period"))) field("period").value = queryParams.get("period");
const country = field("country");
const requestedCountry = queryParams.get("country") ?? (queryParams.get("scope") === "mainland" ? "CHN" : "");
let activeTables = new Map(), requestId = 0;
const profileCache = new Map();
function selectedTable() {
  return activeTables.get(field("aim").value + ":" + field("period").value) || [];
}
function prepareTables(rows) {
  const tables = new Map();
  for (const r of rows) {
    const key = r.aim + ":" + r.period;
    if (!tables.has(key)) tables.set(key, []);
    r.search = searchablePlace(r);
    tables.get(key).push(r);
  }
  for (const table of tables.values()) rankWithinCountries(table);
  return tables;
}
function monthLabel(row) {
  const first = shortMonths[Number(row.start_month)-1];
  return row.period === "local_quarter" ? first + "–" + shortMonths[Number(row.end_month)-1] : first;
}
const renderSeason = paginate(() => {
  const q = fold(field("query").value.trim());
  return selectedTable().filter(r => (!country.value || r.iso3 === country.value) && r.search.includes(q));
}, r => {
  const ranks = country.value ? [r.rank, r.countryRank] : [r.rank];
  return fillTableRow([...ranks, cityLabel(r), monthLabel(r), points(r.comfort_score), countryName(r),
    decimal(r.mean_air_c,1) + " °C", points(r.cold_loss), points(r.heat_loss), pct(r.target_fraction),
    decimal(r.local_season_range_c,1) + " °C"]);
});
function renderSelection(reset = true) {
  field("local-head").hidden = !country.value;
  const example = selectedTable()[0];
  field("formula").textContent = example ? tr("formula", {lo:Number(example.target_low_c), hi:Number(example.target_high_c),
    cold:Number(example.cold_weight).toLocaleString(locale), heat:Number(example.heat_weight).toLocaleString(locale)}) : "";
  const url = new URL(location.href);
  for (const name of ["period","aim","profile"]) url.searchParams.set(name,field(name).value);
  if (!country.disabled) {
    url.searchParams.delete("scope");
    if (country.value) url.searchParams.set("country",country.value); else url.searchParams.delete("country");
  }
  if (field("query").value.trim()) url.searchParams.set("q",field("query").value.trim()); else url.searchParams.delete("q");
  saveState(url);
  if (activeTables.size) renderSeason(reset);
}
async function selectProfile(reset = true) {
  const id = ++requestId, profile = field("profile").value;
  const path = "data/seasonal/" + profile + ".csv";
  field("download").href = asset(path);
  activeTables = new Map();
  field("rows").replaceChildren();
  explorerUI.present([]);
  rankingGraphic.refresh([], 0, 0);
  field("prev").disabled = field("next").disabled = true;
  renderSelection(reset);
  field("summary").textContent = tr("loading");
  try {
    if (!profileCache.has(profile)) {
      profileCache.set(profile, load(path + "?v=1.3.0", ",").then(prepareTables));
    }
    const tables = await profileCache.get(profile);
    if (id !== requestId) return;
    activeTables = tables;
    if (country.disabled) {
      setCountryOptions(country, selectedTable(), requestedCountry);
      country.disabled = false;
    }
    renderSelection(reset);
  } catch {
    profileCache.delete(profile);
    if (id === requestId) showError();
  }
}
for (const name of ["period","aim","country"]) field(name).onchange = () => renderSelection();
field("query").oninput = () => renderSelection();
loadPlaces().then(() => {
  field("profile").onchange = () => selectProfile();
  return selectProfile(false);
}).catch(showError);
