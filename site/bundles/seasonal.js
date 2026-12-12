"use strict";
const field = id => document.getElementById(id);
function monthNames(style) {
  const format = new Intl.DateTimeFormat(locale, {month:style, timeZone:"UTC"});
  return Array.from({length:12}, (_, i) => format.format(new Date(Date.UTC(2000, i, 1))));
}
const months = monthNames("long"), shortMonths = monthNames("short");
const pct = percent;
const points = n => decimal(n, 2);
function node(tag, text) {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
}
function fillTableRow(cells) {
  const tr = document.createElement("tr");
  for (const value of cells) {
    const td = document.createElement("td");
    if (value instanceof Node) td.append(value);
    else td.textContent = value;
    tr.append(td);
  }
  return tr;
}
function cityLabel(row, select) {
  const box = document.createElement("div");
  const name = node(select ? "button" : "b", cityName(row));
  if (select) { name.className = "city-link"; name.onclick = select; }
  box.append(name);
  if (row.climate_area && row.climate_area !== row.city) box.append(node("small", areaName(row)));
  return box;
}
function setCountryOptions(select, roster, requested) {
  const countries = new Map();
  for (const row of roster) {
    if (!countries.has(row.iso3)) countries.set(row.iso3, {name:countryName(row), count:0});
    countries.get(row.iso3).count++;
  }
  for (const [iso3, group] of [...countries].sort((a,b) => a[1].name.localeCompare(b[1].name, locale))) {
    const option = new Option(group.name + " (" + group.count + ")", iso3);
    option.dataset.count = group.count;
    select.add(option);
  }
  const iso3 = (requested || "").toUpperCase();
  select.value = countries.has(iso3) ? iso3 : "";
}
function rankWithinCountries(orderedRows) {
  rankingGraphic.markTies(orderedRows);
  const standings = new Map();
  // Each table is in published global rank order. Full-precision ties keep their shared place.
  for (const row of orderedRows) {
    if (!standings.has(row.iso3)) standings.set(row.iso3, {count:0, previousRank:null, rank:0});
    const group = standings.get(row.iso3);
    group.count++;
    if (row.rank !== group.previousRank) group.rank = group.count;
    group.previousRank = row.rank;
    row.countryRank = group.rank;
  }
}
function paginate(getRows, makeRow, selectedCity = () => null) {
  let page = Math.max(0, (parseInt(new URLSearchParams(location.search).get("page"), 10) || 1) - 1);
  let anchor = /^#city-(\d+)$/.exec(location.hash)?.[1];
  function render(reset = true) {
    if (reset) page = 0;
    const rows = getRows();
    if (anchor) {
      const index = rows.findIndex(row => row.city_id === anchor);
      if (index >= 0) page = Math.floor(index / 20);
      anchor = null;
    }
    updateGuideCity(rows.length === 1 ? rows[0].city_id : selectedCity());
    page = Math.min(page, Math.max(0, Math.ceil(rows.length/20)-1));
    const start = page * 20;
    const visible = rows.slice(start,start+20);
    field("rows").replaceChildren(...visible.map(row => {
      const element = makeRow(row);
      element.dataset.cityId = row.city_id;
      return element;
    }));
    rankingGraphic.refresh(visible, start, rows.length, Number(field("country").selectedOptions[0]?.dataset.count));
    field("summary").textContent = rows.length ? tr("range", {first:start+1, last:Math.min(start+20,rows.length), total:rows.length}) : tr("empty");
    explorerUI.present(visible);
    const url = new URL(location.href);
    if (page) url.searchParams.set("page", page+1); else url.searchParams.delete("page");
    saveState(url);
    field("prev").disabled = page === 0;
    field("next").disabled = start+20 >= rows.length;
  }
  field("prev").onclick = () => { page--; render(false); focusResults(); };
  field("next").onclick = () => { page++; render(false); focusResults(); };
  return render;
}
function showError() {
  field("summary").setAttribute("aria-busy", "false");
  field("summary").textContent = tr("error");
}
;
"use strict";

const sliceRoot = "site/rank-data/v1.4.4/";
const sliceCache = new Map();
let sliceNamesReady;

function readRankSlice(key) {
  if (!sliceCache.has(key)) {
    sliceNamesReady ??= Promise.resolve().then(loadPlaces).catch(error => {
      sliceNamesReady = null;
      throw error;
    });
    const pending = Promise.all([load(sliceRoot + key + ".csv", ","), sliceNamesReady])
      .then(([rows]) => {
        rows.columns = Object.keys(rows[0]);
        rankWithinCountries(rows);
        for (const row of rows) row.search = searchablePlace(row);
        return rows;
      }).catch(error => {
        if (sliceCache.get(key) === pending) sliceCache.delete(key);
        throw error;
      });
    if (sliceCache.size >= 8) sliceCache.delete(sliceCache.keys().next().value);
    sliceCache.set(key, pending);
  }
  return sliceCache.get(key);
}

// Controls can change again while an earlier comparison is still in flight.
function switchRanking(applyRows) {
  let current, wanted, rows, pending, resetPage;
  const body = field("rows");
  return async function select(key, read, reset) {
    resetPage = reset;
    if (key === wanted && key === current) {
      applyRows(rows, reset);
      return;
    }
    if (key !== wanted) {
      body.setAttribute("aria-busy", "true");
      field("summary").setAttribute("aria-busy", "true");
      body.inert = true;
      if (wanted !== undefined || !body.children.length) field("summary").textContent = tr("loading");
      rankingGraphic.refresh([], 0, 0);
      field("prev").disabled = field("next").disabled = true;
      if (field("download")?.tagName === "BUTTON") field("download").disabled = true;
      wanted = key;
      current = undefined;
      pending = read();
    }
    const request = pending;
    try {
      const result = await request;
      if (pending !== request || wanted !== key || current === key) return;
      rows = result;
      current = key;
      applyRows(rows, resetPage);
      field("summary").setAttribute("aria-busy", "false");
      body.setAttribute("aria-busy", "false");
      body.inert = false;
    } catch (error) {
      if (pending !== request || wanted !== key) return;
      current = wanted = undefined;
      pending = null;
      body.replaceChildren();
      body.setAttribute("aria-busy", "false");
      body.inert = false;
      showError();
      const retry = node("button", tr("retry"));
      retry.type = "button";
      retry.onclick = () => select(key, read, resetPage);
      field("summary").append(" ", retry);
      console.error(error);
    }
  };
}
;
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
    return rows.filter(r => (!country.value || r.iso3 === country.value) && matchesSearch(r.search, query.value));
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
