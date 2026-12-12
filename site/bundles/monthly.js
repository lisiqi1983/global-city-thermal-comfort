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
