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
function paginate(getRows, makeRow) {
  let page = Math.max(0, (parseInt(new URLSearchParams(location.search).get("page"), 10) || 1) - 1);
  function render(reset = true) {
    if (reset) page = 0;
    const rows = getRows();
    page = Math.min(page, Math.max(0, Math.ceil(rows.length/20)-1));
    const start = page * 20;
    field("rows").replaceChildren(...rows.slice(start,start+20).map(row => {
      const element = makeRow(row);
      element.dataset.cityId = row.city_id;
      return element;
    }));
    field("summary").textContent = rows.length ? tr("range", {first:start+1, last:Math.min(start+20,rows.length), total:rows.length}) : tr("empty");
    const url = new URL(location.href);
    if (page) url.searchParams.set("page", page+1); else url.searchParams.delete("page");
    saveState(url);
    field("prev").disabled = page === 0;
    field("next").disabled = start+20 >= rows.length;
  }
  field("prev").onclick = () => { page--; render(false); };
  field("next").onclick = () => { page++; render(false); };
  return render;
}
function showError() {
  field("summary").textContent = tr("error");
}
