"use strict";
const queryParams = new URLSearchParams(location.search);
for (const name of ["aim", "scope", "profile"]) {
  if (Array.from(field(name).options).some(o => o.value === queryParams.get(name))) field(name).value = queryParams.get(name);
}
field("query").value = queryParams.get("q") || "";
field("period").add(new Option(tr("quarter"), "local_quarter"));
months.forEach((name,i) => field("period").add(new Option(name, String(i+1).padStart(2,"0"))));
if (Array.from(field("period").options).some(o => o.value === queryParams.get("period"))) field("period").value = queryParams.get("period");
let activeRows = [], requestId = 0;
const profileCache = new Map();
function monthLabel(row) {
  const first = shortMonths[Number(row.start_month)-1];
  return row.period === "local_quarter" ? first + "–" + shortMonths[Number(row.end_month)-1] : first;
}
const renderSeason = paginate(() => {
  const local = field("scope").value === "mainland";
  const period = field("period").value, aim = field("aim").value, q = fold(field("query").value.trim());
  field("local-head").hidden = !local;
  return activeRows.filter(r => r.period === period && r.aim === aim && (!local || r.mainland_rank) && r.search.includes(q));
}, r => {
  const ranks = field("scope").value === "mainland" ? [r.rank, r.mainland_rank] : [r.rank];
  return fillTableRow([...ranks, cityLabel(r), monthLabel(r), points(r.comfort_score), countryName(r),
    decimal(r.mean_air_c,1) + " °C", points(r.cold_loss), points(r.heat_loss), pct(r.target_fraction),
    decimal(r.local_season_range_c,1) + " °C"]);
});
function renderSelection(reset = true) {
  const aim = field("aim").value;
  const example = activeRows.find(r => r.aim === aim);
  field("formula").textContent = example ? tr("formula", {lo:Number(example.target_low_c), hi:Number(example.target_high_c),
    cold:Number(example.cold_weight).toLocaleString(locale), heat:Number(example.heat_weight).toLocaleString(locale)}) : "";
  const url = new URL(location.href);
  for (const name of ["period","scope","aim","profile"]) url.searchParams.set(name,field(name).value);
  if (field("query").value.trim()) url.searchParams.set("q",field("query").value.trim()); else url.searchParams.delete("q");
  saveState(url);
  if (activeRows.length) renderSeason(reset);
}
async function selectProfile(reset = true) {
  const id = ++requestId, profile = field("profile").value;
  const path = "data/seasonal/" + profile + ".csv";
  field("download").href = asset(path);
  activeRows = [];
  field("rows").replaceChildren();
  field("prev").disabled = field("next").disabled = true;
  renderSelection(reset);
  field("summary").textContent = tr("loading");
  try {
    if (!profileCache.has(profile)) {
      profileCache.set(profile, load(path + "?v=1.3.0", ",").then(rows => {
        for (const r of rows) r.search = searchablePlace(r);
        return rows;
      }));
    }
    const rows = await profileCache.get(profile);
    if (id === requestId) { activeRows = rows; renderSelection(reset); }
  } catch {
    profileCache.delete(profile);
    if (id === requestId) showError();
  }
}
field("profile").onchange = () => selectProfile();
for (const name of ["period","aim","scope"]) field(name).onchange = renderSelection;
field("query").oninput = renderSelection;
loadPlaces().then(() => selectProfile(false)).catch(showError);
