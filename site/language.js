"use strict";
const locale = document.documentElement.lang;
const messages = JSON.parse(document.getElementById("locale-messages").textContent);
const projectRoot = new URL(document.documentElement.dataset.root, document.baseURI);
const asset = path => new URL(path, projectRoot).href;
const fallbackLocales = [locale, ...(document.documentElement.dataset.localeFallback || "").split(" "), "en"].filter(Boolean);
function localized(labels, fallback = "") {
  for (const code of fallbackLocales) {
    if (labels?.[code]) return labels[code];
  }
  return fallback;
}
function tr(key, values = {}) {
  return messages[key].replace(/\{(\w+)\}/g, (_, name) => values[name]);
}
const plural = new Intl.PluralRules(locale);
function trCount(key, count) {
  const form = key + "." + plural.select(count);
  return tr(Object.hasOwn(messages, form) ? form : key + ".other", {n:count});
}
const numberFormats = new Map();
function decimal(value, digits) {
  if (!numberFormats.has(digits)) {
    numberFormats.set(digits, new Intl.NumberFormat(locale, {minimumFractionDigits:digits, maximumFractionDigits:digits, useGrouping:false}));
  }
  return numberFormats.get(digits).format(Number(value));
}
const percentFormat = new Intl.NumberFormat(locale, {style:"percent", minimumFractionDigits:1, maximumFractionDigits:1, useGrouping:false});
const percent = value => percentFormat.format(Number(value));
const fold = value => value.normalize("NFKD").replace(/\p{Mark}/gu, "").toLowerCase();
let places;
function loadPlaces() {
  places = webPlaces;
  return places;
}
function countryName(row) { return localized(places.countries[row.iso3], row.country_or_area); }
function provinceName(row) { return localized(places.provinces[row.province], row.province || ""); }
function cityName(row) { return localized(places.cities[row.city_id]?.names, row.city); }
function areaName(row) {
  if (row.climate_area === row.city) return cityName(row);
  return localized(places.cities[row.city_id]?.seats, row.climate_area);
}
const searchById = new Map();
function searchablePlace(row) {
  if (!searchById.has(row.city_id)) {
    const place = places.cities[row.city_id];
    const names = [row.city, row.iso3, row.climate_area, row.province, row.country_or_area,
      ...Object.values(places.countries[row.iso3] || {}), ...Object.values(places.provinces[row.province] || {}), ...Object.values(place?.names || {}), place?.local, ...Object.values(place?.seats || {})];
    searchById.set(row.city_id, fold(names.filter(Boolean).join(" ")));
  }
  return searchById.get(row.city_id);
}
// Every ranking uses the same case- and accent-insensitive, all-terms search.
let lastQuery, searchTerms;
function matchesSearch(index, query) {
  if (lastQuery !== query) {
    lastQuery = query;
    searchTerms = fold(query.trim()).split(/\s+/u).filter(Boolean);
  }
  return searchTerms.every(term => index.includes(term));
}
function updateGuideCity(cityId) {
  // Update only the page entry point. Each city dialog supplies its own ID.
  const link = document.querySelector(".intro .guide-link, .hero .guide-link");
  if (!link) return;
  const target = new URL(link.href);
  target.search = "";
  if (cityId) target.searchParams.set("city", cityId);
  else target.searchParams.set("choose", "1");
  target.hash = "ranking-guide";
  link.href = target.href;
  if (cityId && places?.cities[cityId]) {
    const city = localized(places.cities[cityId].names);
    link.title = tr("guideFor", {city});
    link.setAttribute("aria-label", link.title);
  } else {
    link.removeAttribute("title");
    link.removeAttribute("aria-label");
  }
}
function focusResults() {
  const table = document.getElementById("rows")?.closest("table");
  if (!table) return;
  table.tabIndex = -1;
  table.focus({preventScroll:true});
  table.scrollIntoView({block:"start", inline:"nearest", behavior:"instant"});
}
function updateLanguageLinks() {
  for (const link of document.querySelectorAll("[data-language],[data-annual-switch],[data-preserve-filter]")) {
    const target = new URL(link.href);
    if (link.hasAttribute("data-preserve-filter")) {
      const current = new URLSearchParams(location.search);
      target.search = "";
      for (const k of ["country", "q", "layout"]) {
        const val = current.get(k);
        if (val) target.searchParams.set(k, val);
      }
      target.hash = "";
      link.href = target.href;
      continue;
    }
    target.search = location.search;
    if (link.dataset.annualSwitch === "thermal") {
      target.hash = "rankings";
      link.href = target.href;
      continue;
    }
    if (link.hasAttribute("data-annual-switch") && !link.hasAttribute("aria-current")) {
      target.searchParams.delete("page");
      const mode = target.searchParams.get("profile");
      const wholeDay = mode === "comfort-travel" || mode === "comfort-relocation";
      if (link.dataset.annualSwitch !== "outdoor" || !wholeDay) {
        for (const k of ["profile", "month", "time", "rain"]) target.searchParams.delete(k);
      }
      if (link.dataset.annualSwitch === "relocation") {
        target.searchParams.set("profile", wholeDay ? "comfort-relocation" : "relocation");
      } else if (link.dataset.annualSwitch === "outdoor" && wholeDay) {
        target.searchParams.set("profile", "comfort-travel");
      }
      if (link.dataset.annualSwitch !== "custom") {
        for (const k of ["unit", "display", "low", "high", "start", "end", "slope", "cw", "hw", "years", "environment"]) target.searchParams.delete(k);
      }
    }
    target.hash = location.hash;
    link.href = target.href;
  }
}
function saveState(url) {
  history.replaceState(null, "", url);
  updateLanguageLinks();
}
updateGuideCity(null);
updateLanguageLinks();
window.addEventListener("hashchange", updateLanguageLinks);
window.addEventListener("pageshow", updateLanguageLinks);
