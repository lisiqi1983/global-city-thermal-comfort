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
const nightFields = ["target_hours", "valid_hours", "cold_sum", "heat_sum", "cool_hours",
  "warm_hours", "comfortable_hours", "air_degree_hours", "air_hours"];
const twoDigits = n => String(n).padStart(2,"0");

function tripRanking(inputs, roster, first, last) {
  const totals = new Map();
  for (const row of inputs) {
    if ((Number(row.calendar_month)-first+12)%12 > (last-first+12)%12) continue;
    if (!totals.has(row.city_id)) totals.set(row.city_id, Object.fromEntries(nightFields.map(k => [k,0])));
    const sum = totals.get(row.city_id);
    for (const k of nightFields) sum[k] += Number(row[k]);
  }
  const rows = roster.map(city => {
    const s = totals.get(city.city_id), valid = s.valid_hours;
    return {...city, period:"range-"+twoDigits(first)+"-"+twoDigits(last), start_month:first, end_month:last,
      comfort_score:Math.max(0,100*(1-(s.cold_sum+s.heat_sum)/(3*valid))),
      cold_loss:100*s.cold_sum/(3*valid), heat_loss:100*s.heat_sum/(3*valid),
      cold_fraction:s.cool_hours/valid, heat_fraction:s.warm_hours/valid, neutral_fraction:s.comfortable_hours/valid,
      valid_hours:valid, target_hours:s.target_hours, coverage:valid/s.target_hours, mean_air_c:s.air_degree_hours/s.air_hours};
  }).sort((a,b) => b.comfort_score-a.comfort_score || Number(a.city_id)-Number(b.city_id));
  rows.forEach((row,i) => {
    row.rank = i && row.comfort_score === rows[i-1].comfort_score ? rows[i-1].rank : i+1;
  });
  rankWithinCountries(rows);
  for (const row of rows) row.country_rank = row.countryRank;
  return rows;
}


function showNights() {
  const qs = new URLSearchParams(location.search);
  const view = field("view"), country = field("country"), query = field("query");
  for (const [name, fallback] of [["month",1],["start",1],["end",2]]) {
    const select = field(name);
    months.forEach((label,i) => select.add(new Option(label,String(i+1))));
    const n = Number(qs.get(name));
    select.value = String(Number.isInteger(n) && n>=1 && n<=12 ? n : fallback);
  }
  if ([...view.options].some(o => o.value === qs.get("view"))) view.value = qs.get("view");
  query.value = qs.get("q") || "";
  let roster, inputs, active, filtered = [], columns;
  const render = paginate(() => {
    filtered = active.filter(r => (!country.value || r.iso3 === country.value) && matchesSearch(r.search, query.value));
    field("download").disabled = !filtered.length;
    return filtered;
  }, r => {
    const period = Number(r.start_month) === Number(r.end_month) ? months[r.start_month-1] :
      shortMonths[r.start_month-1]+"–"+shortMonths[r.end_month-1];
    const rounded = points(r.comfort_score);
    const score = node("span", Number(r.comfort_score) < 100 && rounded === points(100) ? "<"+rounded : rounded);
    score.title = String(r.comfort_score);
    const ranks = [r.rank+" / "+roster.length];
    if (country.value) ranks.push(r.country_rank+" / "+r.country_count);
    return fillTableRow([...ranks, cityLabel(r), period, score, countryName(r), pct(r.neutral_fraction),
      pct(r.cold_fraction), pct(r.heat_fraction), points(r.cold_loss), points(r.heat_loss), decimal(r.mean_air_c,1)+" °C"]);
  });

  async function standard(key) {
    const table = await readRankSlice("night/" + key);
    if (!roster) {
      roster = table;
      columns = table.columns;
      setCountryOptions(country, roster, qs.get("country"));
    }
    return table;
  }
  async function rangeTable(first, last) {
    if (!inputs) {
      inputs = load("data/night_inputs.csv?v=1.4.0", ",").catch(error => { inputs = null; throw error; });
    }
    const [rows, cities] = await Promise.all([inputs, roster || standard("annual")]);
    return tripRanking(rows, cities, first, last);
  }
  const select = switchRanking((table, reset) => {
    active = table;
    field("local-head").hidden = !country.value;
    const single = view.value === "month", range = view.value === "range";
    const url = new URL(location.href);
    for (const [k,v] of [["view",view.value],["month",single && field("month").value],
      ["start",range && field("start").value],["end",range && field("end").value],["country",country.value],["q",query.value.trim()]]) {
      if (v) url.searchParams.set(k,v); else url.searchParams.delete(k);
    }
    saveState(url);
    render(reset);
  });
  function update(reset = true) {
    const range = view.value === "range", single = view.value === "month";
    field("single-label").hidden = !single;
    for (const name of ["start-label","end-label","range-note"]) field(name).hidden = !range;
    if (range) {
      const first = Number(field("start").value), last = Number(field("end").value);
      return select("range-" + first + "-" + last, () => rangeTable(first, last), reset);
    }
    const key = single ? "month-" + twoDigits(field("month").value) : view.value;
    return select(key, () => standard(key), reset);
  }
  field("download").onclick = () => {
    const quote = value => '"'+String(value).replaceAll('"','""')+'"';
    const csv = [columns, ...filtered.map(r => columns.map(k => r[k]))].map(row => row.map(quote).join(",")).join("\r\n");
    const url = URL.createObjectURL(new Blob([csv+"\r\n"], {type:"text/csv;charset=utf-8"}));
    const a = document.createElement("a");
    a.href = url; a.download = "night-"+active[0].period+"-"+(country.value || "world")+".csv"; a.click();
    setTimeout(() => URL.revokeObjectURL(url),1000);
  };
  for (const id of ["view","month","start","end","country"]) field(id).onchange = () => update();
  query.oninput = () => update();
  return update(false);
}
showNights().catch(showError);
