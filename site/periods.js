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
