"use strict";

const byId = id => document.getElementById(id);
const pageSize = 20;
const state = { rows: [], countries: new Map(), page: 1 };

// The source CSV includes quoted names containing commas and doubled quotes.
function records(text, separator) {
  const rows = [];
  let row = [], field = "", quoted = false;
  text = text.replace(/^\uFEFF/, "");
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (char === '"') {
      if (quoted && text[i + 1] === '"') { field += '"'; i++; }
      else quoted = !quoted;
    } else if (!quoted && char === separator) {
      row.push(field); field = "";
    } else if (!quoted && (char === "\r" || char === "\n")) {
      if (char === "\r" && text[i + 1] === "\n") i++;
      row.push(field); rows.push(row); row = []; field = "";
    } else field += char;
  }
  if (quoted) throw Error("Unclosed quoted field");
  if (row.length || field) { row.push(field); rows.push(row); }
  const keys = rows.shift();
  return rows.filter(cells => cells.some(Boolean)).map(cells => {
    if (cells.length !== keys.length) throw Error("Invalid data row");
    return Object.fromEntries(keys.map((key, i) => [key, cells[i]]));
  });
}

async function load(path, separator) {
  const response = await fetch(path);
  if (!response.ok) throw Error("Unable to read " + path);
  return records(await response.text(), separator);
}

function add(parent, tag, text, cls) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  parent.append(node);
  return node;
}

function link(parent, text, path) {
  const node = add(parent, "a", text);
  node.href = path;
  return node;
}

function folded(value) {
  return value.normalize("NFKD").replace(/\p{Mark}/gu, "").toLowerCase();
}

function loadLocation() {
  const qs = new URLSearchParams(location.search);
  const code = qs.get("country") || "";
  byId("country").value = state.countries.has(code) ? code : "";
  byId("chart-country").value = byId("country").value;
  byId("search").value = qs.get("q") || "";
  state.page = Math.max(1, parseInt(qs.get("page"), 10) || 1);
}

function saveLocation() {
  const url = new URL(location.href);
  for (const [key, value] of [["country", byId("country").value], ["q", byId("search").value.trim()], ["page", state.page > 1 ? state.page : ""]]) {
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
  }
  history.replaceState(null, "", url);
}

function drawHistogram() {
  const counts = Array(10).fill(0);
  for (const r of state.rows) counts[Math.min(9, Math.floor(r.score / 10))]++;
  const max = Math.max(...counts);
  const note = byId("bin-note");
  const reset = () => { note.textContent = "City counts by 10-point score interval."; };
  for (let i = counts.length - 1; i >= 0; i--) {
    const count = counts[i];
    if (count === 0) continue;
    const low = i * 10;
    const high = low + 10;
    const label = i === 9 ? "90–100 points" : low + " to under " + high + " points";
    const message = label + " · " + count + " urban areas";
    const bar = add(byId("bins"), "button", undefined, "bin");
    bar.type = "button";
    bar.setAttribute("aria-label", message);
    bar.style.setProperty("--height", Math.max(3, Math.round(78 * count / max)) + "%");
    add(bar, "span", undefined, "bar");
    add(bar, "span", low + (i === 9 ? "–" : "–<") + high, "bound");
    for (const event of ["mouseenter", "focus", "click"]) bar.addEventListener(event, () => { note.textContent = message; });
    for (const event of ["mouseleave", "blur"]) bar.addEventListener(event, reset);
  }
  reset();
}

function drawTable() {
  const code = byId("country").value;
  const terms = folded(byId("search").value).trim().split(/\s+/u).filter(Boolean);
  const matches = state.rows.filter(r => (!code || r.iso3 === code) && terms.every(t => r.searchText.includes(t)));
  const total = matches.length;
  const pages = Math.max(1, Math.ceil(total / pageSize));
  state.page = Math.max(1, Math.min(pages, state.page));
  document.querySelector("th.localcol").hidden = !code;
  const body = byId("rows");
  body.replaceChildren();
  for (const r of matches.slice((state.page - 1) * pageSize, state.page * pageSize)) {
    const tr = add(body, "tr");
    tr.dataset.cityId = r.city_id;
    add(tr, "td", r.rank, "rank");
    if (code) add(tr, "td", String(r.localRank), "rank");
    const name = add(tr, "td");
    add(name, "span", r.city, "city");
    if (r.localName && r.localName !== r.city) add(name, "small", r.localName).dir = "auto";
    if (r.iso3 === "CHN") {
      add(name, "small", [r.province, r.climate_area !== r.city ? "Seat: " + r.climate_area : ""].filter(Boolean).join(" · "));
    }
    const mobile = add(name, "small", r.country_or_area, "mobile-country");
    mobile.style.display = "none";
    add(tr, "td", r.country_or_area, "place countryname");
    const score = add(add(tr, "td", undefined, "number"), "span", undefined, "score");
    const track = add(score, "span", undefined, "track");
    track.setAttribute("aria-hidden", "true");
    add(track, "i").style.width = r.score + "%";
    add(score, "b", r.score.toFixed(2));
    add(tr, "td", (Number(r.neutral_fraction) * 100).toFixed(1) + "%", "number");
  }
  byId("summary").textContent = total
    ? total + (total === 1 ? " matching urban area" : " matching urban areas") + (code ? " · " + state.countries.get(code).name : " · Worldwide")
    : "No matching cities. Try another spelling or clear the filters.";
  byId("page-label").textContent = total ? "Page " + state.page + " of " + pages : "";
  byId("prev").disabled = state.page <= 1;
  byId("next").disabled = state.page >= pages;
  byId("reset").hidden = !code && !byId("search").value;
  saveLocation();
}

function drawCharts() {
  const code = byId("chart-country").value;
  const country = state.countries.get(code);
  const enPath = code ? "figures/rankings/countries/" + code.toLowerCase() + "/" : "figures/rankings/global/";
  const localPath = country ? "figures/local/" + code.toLowerCase() + "/" + country.lang : "";
  const englishFull = enPath + "complete.png";
  const base = byId("chart-links");
  base.replaceChildren();
  link(base, code ? "Full English chart (PNG)" : "Global poster (PNG)", englishFull);
  if (country) link(base, "Local edition (" + country.lang + ")", localPath + ".png");
  else link(base, "Global top ten (PNG)", "figures/top-10.png");
  const count = country ? country.count : state.rows.length;
  const displayName = country ? country.name : "Worldwide";
  byId("chart-info").textContent = displayName + " · " + count + (count === 1 ? " qualifying entry" : " qualifying entries");
  const preview = country ? localPath + (count > 40 ? "-01.png" : ".png") : "figures/top-10.png";
  byId("preview").src = preview;
  byId("preview").alt = country ? displayName + " local-language ranking chart" : "Global top ten outdoor thermal comfort scores";
  byId("preview-link").href = preview;
  byId("preview-label").textContent = (country ? "Local edition" + (count > 40 ? " · First page" : "") : "Global top ten") + " · Open full-size image";
  const holder = byId("chart-pages");
  holder.replaceChildren();
  if (count > 40) {
    const pages = add(holder, "details");
    add(pages, "summary", "Charts by rank range");
    for (const edition of (country ? ["English", "Local edition"] : ["English"])) {
      const nav = add(pages, "div", undefined, "page-links");
      add(nav, "span", edition);
      for (let first = 1, page = 1; first <= count; first += 40, page++) {
        const suffix = String(page).padStart(2, "0") + ".png";
        link(nav, first + "–" + Math.min(first+39, count), edition === "English" ? enPath + "page-" + suffix : localPath + "-" + suffix);
      }
    }
  }
}

async function start() {
  const [ranking, editions, names] = await Promise.all([
    load("data/ranking.csv", ","), load("figures/localization/editions.tsv", "\t"), load("figures/localization/city-names.tsv", "\t")
  ]);
  const langs = new Map(editions.map(r => [r.iso3, r.language]));
  const alt = new Map(names.map(r => [r.city_id, r]));
  state.rows = ranking.sort((a,b) => Number(a.rank) - Number(b.rank));
  for (const r of state.rows) {
    r.score = Number(r.comfort_score);
    const local = alt.get(r.city_id);
    r.localName = local?.local_name || "";
    r.searchText = folded([r.city, r.localName, local?.seat_note || "", r.climate_area, r.province, r.iso3, r.country_or_area].join(" "));
    if (!state.countries.has(r.iso3)) state.countries.set(r.iso3, { name:r.country_or_area, count:0, lang:langs.get(r.iso3) });
    const group = state.countries.get(r.iso3);
    group.count++;
    if (group.lastScore !== r.score) group.rank = group.count;
    r.localRank = group.rank; group.lastScore = r.score;
  }
  for (const [code, g] of [...state.countries].sort((a,b) => a[1].name.localeCompare(b[1].name, "en"))) {
    for (const id of ["country", "chart-country"]) byId(id).add(new Option(g.name + " (" + g.count + ")", code));
  }
  for (const id of ["country", "chart-country"]) byId(id).addEventListener("change", () => {
    byId("country").value = byId("chart-country").value = byId(id).value;
    state.page = 1; drawTable(); drawCharts();
  });
  byId("search").addEventListener("input", () => { state.page = 1; drawTable(); });
  byId("reset").addEventListener("click", () => {
    byId("country").value = byId("chart-country").value = byId("search").value = "";
    state.page = 1; drawTable(); drawCharts(); byId("search").focus();
  });
  byId("prev").addEventListener("click", () => { state.page--; drawTable(); });
  byId("next").addEventListener("click", () => { state.page++; drawTable(); });
  window.addEventListener("popstate", () => { loadLocation(); drawTable(); drawCharts(); });
  loadLocation(); drawHistogram(); drawTable(); drawCharts();
}

start().catch(error => {
  byId("error").hidden = false;
  byId("summary").textContent = "Rankings unavailable.";
  console.error(error);
});
