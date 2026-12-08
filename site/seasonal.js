"use strict";
const queryParams = new URLSearchParams(location.search);
for (const name of ["aim", "scope", "profile"]) {
  if (Array.from(field(name).options).some(o => o.value === queryParams.get(name))) field(name).value = queryParams.get(name);
}
field("query").value = queryParams.get("q") || "";
field("period").add(new Option("Local three-month season", "local_quarter"));
months.forEach((name,i) => field("period").add(new Option(name, String(i+1).padStart(2,"0"))));
if (Array.from(field("period").options).some(o => o.value === queryParams.get("period"))) field("period").value = queryParams.get("period");
let activeRows = [], requestId = 0;
const profileCache = new Map();
function monthLabel(row) {
  const first = months[Number(row.start_month)-1].slice(0,3);
  return row.period === "local_quarter" ? first + "–" + months[Number(row.end_month)-1].slice(0,3) : first;
}
const renderSeason = paginate(() => {
  const local = field("scope").value === "mainland";
  const period = field("period").value, aim = field("aim").value, q = searchKey(field("query").value.trim());
  field("local-head").hidden = !local;
  return activeRows.filter(r => r.period === period && r.aim === aim && (!local || r.mainland_rank) && r.search.includes(q));
}, r => {
  const ranks = field("scope").value === "mainland" ? [r.rank, r.mainland_rank] : [r.rank];
  return fillTableRow([...ranks, cityLabel(r), monthLabel(r), points(r.comfort_score), r.country_or_area,
    Number(r.mean_air_c).toFixed(1) + "°C", points(r.cold_loss), points(r.heat_loss), pct(r.target_fraction),
    Number(r.local_season_range_c).toFixed(1) + "°C"]);
});
function renderSelection() {
  const aim = field("aim").value;
  const example = activeRows.find(r => r.aim === aim);
  field("formula").textContent = example ? "Target " + example.target_low_c + "–" + example.target_high_c + "°C UTCI · Cold loss ×" + Number(example.cold_weight) + " · Heat loss ×" + Number(example.heat_weight) : "";
  const url = new URL(location.href);
  for (const name of ["period","scope","aim","profile"]) url.searchParams.set(name,field(name).value);
  if (field("query").value.trim()) url.searchParams.set("q",field("query").value.trim()); else url.searchParams.delete("q");
  history.replaceState(null,"",url);
  renderSeason();
}
async function selectProfile() {
  const id = ++requestId, profile = field("profile").value;
  const path = "data/seasonal/" + profile + ".csv";
  field("download").href = path;
  activeRows = [];
  renderSelection();
  field("summary").textContent = "Loading rankings…";
  try {
    if (!profileCache.has(profile)) {
      profileCache.set(profile, load(path + "?v=1.3.0", ",").then(rows => {
        for (const r of rows) r.search = locationKey(r);
        return rows;
      }));
    }
    const rows = await profileCache.get(profile);
    if (id === requestId) { activeRows = rows; renderSelection(); }
  } catch {
    profileCache.delete(profile);
    if (id === requestId) showError();
  }
}
field("profile").onchange = selectProfile;
for (const name of ["period","aim","scope"]) field(name).onchange = renderSelection;
field("query").oninput = renderSelection;
selectProfile();
