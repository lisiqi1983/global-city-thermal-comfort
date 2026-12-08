"use strict";
const locale = document.documentElement.lang;
const localeIndex = {en: 0, es: 1, "zh-Hans": 2}[locale];
const projectRoot = new URL("../", document.currentScript.src);
const asset = path => new URL(path, projectRoot).href;
const messages = {
  illustratedPoster: ["Illustrated top 20 (PNG)", "Los 20 primeros en un gráfico (PNG)", "全球前 20 名长图（PNG）"],
  annualCard: ["Annual top four", "Los cuatro primeros del año", "全年榜前四名"],
  loading: ["Loading rankings…", "Cargando la clasificación…", "正在加载排名…"],
  error: ["The ranking could not be loaded. Reload the page or use the CSV download.", "No se pudo cargar la clasificación. Recarga la página o descarga el CSV.", "排名加载失败。请刷新页面或下载 CSV。"],
  worldwide: ["Worldwide", "Todo el mundo", "全球"],
  match: ["{n} matching urban areas", "Áreas urbanas encontradas: {n}", "找到 {n} 个城市地区"],
  matchOne: ["1 matching urban area", "1 área urbana encontrada", "找到 1 个城市地区"],
  empty: ["No matching cities. Try another spelling or clear the filters.", "No hay coincidencias. Prueba otra grafía o borra los filtros.", "未找到匹配城市，可更换拼写或清除筛选。"],
  page: ["Page {n} of {total}", "Página {n} de {total}", "第 {n} 页，共 {total} 页"],
  range: ["{first}–{last} of {total} matching urban areas", "Resultados {first}–{last} de {total} áreas urbanas", "显示第 {first}–{last} 条，共 {total} 个城市地区"],
  seat: ["Seat: {name}", "Sede: {name}", "驻地：{name}"],
  bins: ["City counts by 10-point score interval.", "Número de áreas urbanas por tramo de 10 puntos.", "每 10 分一个区间，显示落入该区间的城市地区数。"],
  bin: ["{lo} to under {hi} points", "De {lo} a menos de {hi} puntos", "{lo} 分至低于 {hi} 分"],
  lastBin: ["90–100 points", "De 90 a 100 puntos", "90 至 100 分"],
  counts: ["{n} urban areas", "{n} áreas urbanas", "{n} 个城市地区"],
  englishChart: ["Full English chart (PNG)", "Gráfico completo en inglés (PNG)", "完整英文图（PNG）"],
  poster: ["Global poster (PNG)", "Cartel mundial (PNG)", "全球排名长图（PNG）"],
  local: ["Local edition", "Edición local", "当地语言版"],
  top: ["Global top ten", "Diez primeros del mundo", "全球前十"],
  entries: ["Qualifying entries: {n}", "Áreas incluidas: {n}", "入榜地区数：{n}"],
  chartAlt: ["Ranking chart · {name}", "Gráfico de clasificación · {name}", "排名图 · {name}"],
  full: ["Open full-size image", "Ver imagen completa", "查看原图"],
  first: ["First page", "Primera página", "首页"],
  chartRanges: ["Charts by rank range", "Gráficos por tramo de puestos", "按名次区间下载图表"],
  english: ["English", "Inglés", "英文"],
  profileTitle: ["{city} across the year", "{city} a lo largo del año", "{city}的全年表现"],
  climateArea: ["Climate area: {area}", "Zona evaluada: {area}", "体感评估区：{area}"],
  rank: ["Global rank {n}", "Puesto mundial {n}", "全球第 {n} 名"],
  points: ["{n} points", "{n} puntos", "{n} 分"],
  quarter: ["Local three-month season", "Trimestre local", "当地连续三个月"],
  formula: ["Comfort band for this comparison: {lo}–{hi} °C UTCI · Cold loss ×{cold} · Heat loss ×{heat}", "Intervalo de confort de esta comparación: {lo}–{hi} °C UTCI · Penalización por frío ×{cold} · Por calor ×{heat}", "本榜舒适区 {lo}–{hi} °C（UTCI 体感温度）· 偏冷扣分 ×{cold} · 偏热扣分 ×{heat}"]
};
function tr(key, values = {}) {
  return messages[key][localeIndex].replace(/\{(\w+)\}/g, (_, name) => values[name]);
}
const numberFormats = new Map();
function decimal(value, digits) {
  if (!numberFormats.has(digits)) {
    numberFormats.set(digits, new Intl.NumberFormat(locale, {minimumFractionDigits:digits, maximumFractionDigits:digits, useGrouping:false}));
  }
  return numberFormats.get(digits).format(Number(value));
}
const percent = n => decimal(Number(n) * 100, 1) + (locale === "es" ? " %" : "%");
const fold = value => value.normalize("NFKD").replace(/\p{Mark}/gu, "").toLowerCase();
let places;
async function loadPlaces() {
  const response = await fetch(asset("site/locales/places.json"));
  if (!response.ok) throw Error("Unable to load place names");
  places = await response.json();
}
function countryName(row) { return places.countries[row.iso3]?.[localeIndex] || row.country_or_area; }
function provinceName(row) { return places.provinces?.[row.province]?.[localeIndex] || row.province || ""; }
function cityName(row) { return places.cities[row.city_id]?.names[localeIndex] || row.city; }
function areaName(row) {
  if (row.climate_area === row.city) return cityName(row);
  return (locale === "zh-Hans" && places.cities[row.city_id]?.seat) || row.climate_area;
}
const searchById = new Map();
function searchablePlace(row) {
  if (!searchById.has(row.city_id)) {
    const place = places.cities[row.city_id];
    const names = [row.city, row.iso3, row.climate_area, row.province, row.country_or_area,
      ...(places.countries[row.iso3] || []), ...(places.provinces?.[row.province] || []), ...(place?.names || []), place?.local, place?.seat];
    searchById.set(row.city_id, fold(names.filter(Boolean).join(" ")));
  }
  return searchById.get(row.city_id);
}
function updateLanguageLinks() {
  for (const link of document.querySelectorAll("[data-language]")) {
    const target = new URL(link.href);
    target.search = location.search;
    target.hash = location.hash;
    link.href = target.href;
  }
}
function saveState(url) {
  history.replaceState(null, "", url);
  updateLanguageLinks();
}
updateLanguageLinks();
window.addEventListener("hashchange", updateLanguageLinks);
window.addEventListener("pageshow", updateLanguageLinks);
