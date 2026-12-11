"use strict";

const byId = id => document.getElementById(id);
const pageSize = 20;
const state = { rows: [], countries: new Map(), page: 1 };

function add(parent, tag, text, cls) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  parent.append(node);
  return node;
}

function link(parent, text, path) {
  const node = add(parent, "a", text);
  node.href = asset(path);
  return node;
}

function folded(value) {
  return value.normalize("NFKD").replace(/\p{Mark}/gu, "").toLowerCase();
}

function loadLocation() {
  const qs = new URLSearchParams(location.search);
  const code = qs.get("country") || "";
  byId("country").value = state.countries.has(code) ? code : "";
  if (byId("chart-country")) byId("chart-country").value = byId("country").value;
  byId("search").value = qs.get("q") || "";
  state.page = Math.max(1, parseInt(qs.get("page"), 10) || 1);
}

function saveLocation() {
  const url = new URL(location.href);
  for (const [key, value] of [["country", byId("country").value], ["q", byId("search").value.trim()], ["page", state.page > 1 ? state.page : ""]]) {
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
  }
  saveState(url);
}

function drawHistogram() {
  const counts = Array(10).fill(0);
  for (const r of state.rows) counts[Math.min(9, Math.floor(r.score / 10))]++;
  const max = Math.max(...counts);
  const note = byId("bin-note");
  const reset = () => { note.textContent = tr("bins"); };
  for (let i = counts.length - 1; i >= 0; i--) {
    const count = counts[i];
    if (count === 0) continue;
    const low = i * 10;
    const high = low + 10;
    const label = i === 9 ? tr("lastBin") : tr("bin", {lo:low, hi:high});
    const message = label + " · " + trCount("counts", count);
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

function drawTable(anchorCity) {
  const code = byId("country").value;
  const terms = folded(byId("search").value).trim().split(/\s+/u).filter(Boolean);
  const matches = state.rows.filter(r => (!code || r.iso3 === code) && terms.every(t => r.searchText.includes(t)));
  const total = matches.length;
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (anchorCity) {
    const index = matches.findIndex(row => String(row.city_id) === anchorCity);
    if (index >= 0) state.page = Math.floor(index / pageSize) + 1;
  }
  state.page = Math.max(1, Math.min(pages, state.page));
  document.querySelector("th.localcol").hidden = !code;
  const body = byId("rows");
  body.replaceChildren();
  const offset = (state.page - 1) * pageSize;
  const visible = matches.slice(offset, offset + pageSize);
  for (const r of visible) {
    const row = add(body, "tr");
    row.dataset.cityId = r.city_id;
    add(row, "td", r.rank, "rank");
    if (code) add(row, "td", String(r.localRank), "rank");
    const name = add(row, "td");
    const display = cityName(r);
    add(name, "span", display, "city");
    const alternate = display !== r.city ? r.city : places.cities[r.city_id]?.local;
    if (alternate && alternate !== display) add(name, "small", alternate).dir = "auto";
    if (r.iso3 === "CHN") {
      add(name, "small", [provinceName(r), r.climate_area !== r.city ? tr("seat", {name:areaName(r)}) : ""].filter(Boolean).join(" · "));
    }
    const mobile = add(name, "small", countryName(r), "mobile-country");
    mobile.style.display = "none";
    add(row, "td", countryName(r), "place countryname");
    const score = add(add(row, "td", undefined, "number"), "span", undefined, "score");
    const track = add(score, "span", undefined, "track");
    track.setAttribute("aria-hidden", "true");
    add(track, "i").style.width = r.score + "%";
    add(score, "b", decimal(r.score, 2));
    add(row, "td", percent(r.neutral_fraction), "number");
  }
  byId("summary").textContent = total
    ? trCount("match", total) + " · " + (code ? state.countries.get(code).name : tr("worldwide"))
    : tr("empty");
  byId("page-label").textContent = total ? tr("page", {n:state.page,total:pages}) : "";
  rankingGraphic.refresh(visible, offset, total, state.countries.get(code)?.count);
  explorerUI.present(visible);
  byId("prev").disabled = state.page <= 1;
  byId("next").disabled = state.page >= pages;
  byId("reset").hidden = !code && !byId("search").value;
  saveLocation();
}

function drawCharts() {
  if (!byId("chart-country")) return;
  const code = byId("chart-country").value;
  const country = state.countries.get(code);
  const enPath = code ? "figures/rankings/countries/" + code.toLowerCase() + "/" : "figures/rankings/global/";
  const localPath = country ? "figures/local/" + code.toLowerCase() + "/" + country.lang : "";
  const englishFull = enPath + "complete.png";
  const base = byId("chart-links");
  base.replaceChildren();
  const edition=locale.toLowerCase()+"-annual.png";
  if (!country) link(base,tr("illustratedPoster"),"figures/editions/v1.4.4/"+edition);
  link(base, tr(code ? "englishChart" : "poster"), englishFull);
  if (country) link(base, tr("local") + " (" + country.lang + ")", localPath + ".png");
  else link(base, tr("top") + " (PNG)", "figures/top-10.png");
  const count = country ? country.count : state.rows.length;
  const displayName = country ? country.name : tr("worldwide");
  byId("chart-info").textContent = displayName + " · " + tr("entries", {n:count});
  const preview = country ? localPath + (count > 40 ? "-01.png" : ".png") : "site/share/v1.4.4/"+edition;
  byId("preview").src = asset(preview);
  byId("preview").alt = country ? tr("chartAlt", {name:displayName}) : tr("annualCard");
  byId("preview-link").href = asset(preview);
  byId("preview-label").textContent = (country ? tr("local") + (count > 40 ? " · " + tr("first") : "") : tr("annualCard")) + " · " + tr("full");
  const holder = byId("chart-pages");
  holder.replaceChildren();
  if (count > 40) {
    const pages = add(holder, "details");
    add(pages, "summary", tr("chartRanges"));
    for (const edition of (country ? ["English", "Local edition"] : ["English"])) {
      const nav = add(pages, "div", undefined, "page-links");
      add(nav, "span", tr(edition === "English" ? "english" : "local"));
      for (let first = 1, page = 1; first <= count; first += 40, page++) {
        const suffix = String(page).padStart(2, "0") + ".png";
        link(nav, first + "–" + Math.min(first+39, count), edition === "English" ? enPath + "page-" + suffix : localPath + "-" + suffix);
      }
    }
  }
}

async function start() {
  await loadPlaces();
  const ranking = records(annualCsv, ",");
  state.rows = ranking.sort((a,b) => Number(a.rank) - Number(b.rank));
  rankingGraphic.markTies(state.rows);
  for (const r of state.rows) {
    if (document.body.dataset.annualMethod === "li13") r.target_low_c = 13;
    r.score = Number(r.comfort_score);
    r.searchText = searchablePlace(r);
    if (!state.countries.has(r.iso3)) state.countries.set(r.iso3, { name:countryName(r), count:0, lang:editionLanguages[r.iso3] });
    const group = state.countries.get(r.iso3);
    group.count++;
    if (group.lastScore !== r.score) group.rank = group.count;
    r.localRank = group.rank; group.lastScore = r.score;
  }
  const pickers = [byId("country"), byId("chart-country")].filter(Boolean);
  for (const [code, g] of [...state.countries].sort((a,b) => a[1].name.localeCompare(b[1].name, locale))) {
    for (const picker of pickers) picker.add(new Option(g.name + " (" + g.count + ")", code));
  }
  for (const picker of pickers) picker.addEventListener("change", () => {
    for (const other of pickers) other.value = picker.value;
    state.page = 1; drawTable(); drawCharts();
  });
  byId("search").addEventListener("input", () => { state.page = 1; drawTable(); });
  byId("reset").addEventListener("click", () => {
    for (const picker of pickers) picker.value = "";
    byId("search").value = "";
    state.page = 1; drawTable(); drawCharts(); byId("search").focus();
  });
  byId("prev").addEventListener("click", () => { state.page--; drawTable(); });
  byId("next").addEventListener("click", () => { state.page++; drawTable(); });
  window.addEventListener("popstate", () => { loadLocation(); drawTable(); drawCharts(); });
  loadLocation(); drawTable(/^#city-(\d+)$/.exec(location.hash)?.[1]);
  delete document.documentElement.dataset.query;
  for (const control of document.querySelectorAll("[data-hydrate]")) control.disabled = false;
  drawHistogram(); drawCharts();
  const map = document.querySelector(".map-panel");
  const loadMap = () => {
    const image = map.querySelector("img[data-src]");
    if (map.open && image) { image.src=image.dataset.src; image.removeAttribute("data-src"); }
  };
  map.addEventListener("toggle", loadMap);
  requestAnimationFrame(() => requestAnimationFrame(loadMap));
}

start().catch(error => {
  byId("error").hidden = false;
  byId("summary").textContent = tr("error");
  console.error(error);
});
