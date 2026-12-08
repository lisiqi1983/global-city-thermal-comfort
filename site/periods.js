"use strict";
const field = id => document.getElementById(id);
const months = Array.from({length: 12}, (_, i) => new Intl.DateTimeFormat("en", {month: "long", timeZone: "UTC"}).format(new Date(Date.UTC(2000, i, 1))));
const pct = n => (Number(n) * 100).toFixed(1) + "%";
const points = n => Number(n).toFixed(2);
const searchKey = s => s.normalize("NFKD").replace(/\p{Mark}/gu, "").toLowerCase();
const locationKey = r => searchKey([r.city, r.country_or_area, r.province, r.climate_area].join(" "));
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
  const name = node(select ? "button" : "b", row.city);
  if (select) { name.className = "city-link"; name.onclick = select; }
  box.append(name);
  if (row.climate_area && row.climate_area !== row.city) box.append(node("small", row.climate_area));
  return box;
}
function paginate(getRows, makeRow) {
  let page = 0;
  function render(reset = true) {
    if (reset) page = 0;
    const rows = getRows();
    const start = page * 20;
    field("rows").replaceChildren(...rows.slice(start,start+20).map(makeRow));
    field("summary").textContent = rows.length ? (start+1) + "–" + Math.min(start+20, rows.length) + " of " + rows.length + " matching urban areas" : "No matching urban areas.";
    field("prev").disabled = page === 0;
    field("next").disabled = start+20 >= rows.length;
  }
  field("prev").onclick = () => { page--; render(false); };
  field("next").onclick = () => { page++; render(false); };
  return render;
}
function showError() {
  field("summary").textContent = "The ranking could not be loaded. Reload the page or use the CSV download above.";
}
