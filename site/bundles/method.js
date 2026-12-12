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
;
"use strict";

const explorerUI = (() => {
  const body = document.body;
  const table = document.querySelector(".ranking-table");
  const narrow = window.matchMedia("(max-width: 760px)");
  const map = document.querySelector(".map-panel");
  if (map) {
    const fitMap = () => { map.open = !narrow.matches; };
    fitMap();
    narrow.addEventListener("change", fitMap);
  }
  document.addEventListener("click", event => {
    for (const menu of document.querySelectorAll(".resources[open],.language-menu[open]")) {
      if (!menu.contains(event.target)) menu.open = false;
    }
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    const menu = event.target.closest(".resources[open],.language-menu[open]");
    if (menu) { menu.open=false; menu.querySelector("summary").focus(); }
  });
  if (!table) return {};
  const toggles = document.querySelectorAll("[data-view]");
  if (body.dataset.page==="seasonal") {
    const filters=document.querySelector(".filters"), switcher=document.createElement("button");
    const advanced=["period","profile"].map(id=>document.getElementById(id).closest("label"));
    for (const label of advanced) label.classList.add("advanced-option");
    switcher.type="button";switcher.className="advanced-switch";
    switcher.textContent=tr("chart.scoringOptions");
    switcher.setAttribute("aria-controls","period profile");
    switcher.setAttribute("aria-expanded","false");
    switcher.onclick=()=>{
      const expanded=filters.classList.toggle("advanced-open");
      switcher.setAttribute("aria-expanded",String(expanded));
    };
    filters.append(switcher);
  }
  function setView(view) {
    body.dataset.layout=view;
    for (const toggle of toggles) toggle.setAttribute("aria-pressed",String(toggle.dataset.view===view));
  }
  const restoreView = () => setView(new URLSearchParams(location.search).get("layout")==="data"?"data":"visual");
  for (const toggle of toggles) toggle.onclick=()=>{
    const view=toggle.dataset.view, url=new URL(location.href);
    if (view==="data") url.searchParams.set("layout","data");
    else url.searchParams.delete("layout");
    setView(view);saveState(url);
  };
  restoreView();
  window.addEventListener("popstate",restoreView);
  const legend=document.querySelector(".exposure-key");
  const limits=legend.querySelector("small") || document.createElement("small");
  legend.append(limits);
  const categories=[...legend.querySelectorAll("span")].map(el=>el.textContent);
  const heading=table.querySelector('th[data-field="exposure"]');
  for (const [key,short] of [["world",tr("chart.global")],["local",tr("chart.local")]]) {
    const th=table.querySelector('th[data-field="'+key+'"]');
    const full=span("long-rank-label",th.textContent), brief=span("short-rank-label",short);
    th.setAttribute("aria-label",th.textContent);
    brief.setAttribute("aria-hidden","true");
    th.replaceChildren(full,brief);
  }
  const headingBand=document.createElement("small");
  const headingKeys=legend.cloneNode(true);
  headingKeys.className="column-key";
  headingKeys.querySelector("small").remove();
  heading.append(headingBand,headingKeys);

  function span(className, value) {
    const el=document.createElement("span");
    el.className=className;
    if (value!=null) el.textContent=value;
    return el;
  }
  function rawContents(cell) {
    const raw=span("raw-value");
    raw.append(...cell.childNodes);
    cell.append(raw);
  }
  function exposure(row) {
    const cell=document.createElement("td");
    cell.dataset.field="exposure";
    const bar=span("exposure-bar"), values=span("exposure-values");
    bar.setAttribute("aria-hidden","true");
    for (const [i,value] of rankingGraphic.fractions(row).entries()) {
      const color=["cold","band","hot"][i];
      const segment=span(color);
      segment.style.flexGrow=value;
      bar.append(segment);
      const unit=span(color);
      unit.append(span("value-name",categories[i]+" "),span("value-number",rankingGraphic.formatPercent(value)+"%"));
      values.append(unit);
    }
    cell.append(bar,values);
    return cell;
  }
  // A hash identifies the city inside this exact ranking, page and set of filters.
  // The details module and data are requested only when a reader opens a city.
  const cityDialog = document.createElement("dialog");
  cityDialog.className = "city-dialog";
  cityDialog.setAttribute("aria-labelledby", "city-dialog-title");
  document.body.append(cityDialog);
  let cityLinks = new Map(), currentCity = "", currentRow = null, returnFocus, cityGeneration = 0;
  function hideCity() {
    if (history.state?.cityDialog === location.hash) {
      history.back();
    } else {
      const url = new URL(location.href);
      url.hash = "";
      saveState(url);
      syncCity();
    }
  }
  cityDialog.addEventListener("cancel", event => { event.preventDefault(); hideCity(); });
  cityDialog.addEventListener("click", event => {
    if (event.target !== cityDialog) return;
    const rect = cityDialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) hideCity();
  });
  let cityTextRequest;
  // The month calendar and the dialog share this file. A failed request can be retried.
  const cityRequests = new Map();
  function cityData(id) {
    if (!cityRequests.has(id)) {
      const pending = fetch(asset("site/city-data/v1.4.4/"+encodeURIComponent(id)+".json"))
        .then(response => {
          if (!response.ok) throw Error("City data unavailable");
          return response.json();
        }).catch(error => { cityRequests.delete(id); throw error; });
      if (cityRequests.size >= 12) cityRequests.delete(cityRequests.keys().next().value);
      cityRequests.set(id, pending);
    }
    return cityRequests.get(id);
  }
  function cityText() {
    if (!cityTextRequest) {
      cityTextRequest = fetch(asset(document.documentElement.dataset.cityCatalog)).then(response => {
        if (!response.ok) throw Error("City text unavailable");
        return response.json();
      }).catch(error => { cityTextRequest = null; throw error; });
    }
    return cityTextRequest;
  }
  function syncCity() {
    const id = /^#city-(\d+)$/.exec(location.hash)?.[1];
    const match = cityLinks.get(id);
    if (!match) {
      const previousId = currentCity;
      currentCity = "";
      currentRow = null;
      cityGeneration++;
      if (cityDialog.open) {
        cityDialog.close();
        requestAnimationFrame(() => (cityLinks.get(previousId)?.link || returnFocus)?.focus({preventScroll:true}));
      }
      return;
    }
    const {row, link} = match;
    if (currentCity === id && currentRow === row && cityDialog.open) return;
    currentCity = id;
    currentRow = row;
    const generation = ++cityGeneration;
    returnFocus = link;
    const title = document.createElement("h2"), close = document.createElement("button");
    title.id = "city-dialog-title";
    title.textContent = cityName(row);
    close.type = "button";
    close.className = "city-close";
    close.textContent = tr("cityClose");
    close.onclick = hideCity;
    const body = document.createElement("div");
    body.setAttribute("aria-live","polite");
    body.setAttribute("aria-busy","true");
    body.textContent = tr("cityLoading");
    const heading = document.createElement("div");
    heading.className = "city-modal-head";
    heading.append(title, close);
    cityDialog.replaceChildren(heading, body);
    if (!cityDialog.open) cityDialog.showModal();
    close.focus({preventScroll:true});
    if (!document.querySelector("link[data-city-style]")) {
      const css = document.createElement("link");
      css.rel = "stylesheet"; css.href = asset("site/city-detail.css?v=rank3");
      css.dataset.cityStyle = ""; css.onerror = () => css.remove();
      document.head.append(css);
    }
    const modulePath = asset(document.documentElement.dataset.cityModule);
    Promise.all([import(modulePath), cityData(id), cityText()]).then(([detail, data, labels]) => {
      if (generation !== cityGeneration) return;
      body.setAttribute("aria-busy","false");
      detail.render(body, row, data, labels);
    }).catch(() => {
      if (generation !== cityGeneration) return;
      body.setAttribute("aria-busy","false");
      const retry = document.createElement("button");
      retry.textContent = tr("retry"); retry.type = "button";
      retry.onclick = () => { currentCity = ""; currentRow = null; syncCity(); };
      body.textContent = tr("cityLoadError")+" ";
      body.append(retry);
    });
  }
  window.addEventListener("hashchange", syncCity);
  function cityLink(cell, row) {
    const old = cell.querySelector(".city,.city-link,b");
    if (!old) return;
    const select = old.onclick;
    const link = document.createElement("a");
    link.className = "city-link";
    link.href = "#city-"+row.city_id;
    link.textContent = cityName(row);
    link.setAttribute("aria-haspopup","dialog");
    link.setAttribute("aria-label",tr("cityOpen",{city:link.textContent}));
    link.onclick = event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      // Retain the monthly calendar selection when enhancing the city button.
      if (select) select();
      history.pushState({cityDialog:link.hash},"",link.hash);
      updateLanguageLinks();
      syncCity();
    };
    old.replaceWith(link);
    cityLinks.set(String(row.city_id),{row,link});
  }

  function present(rows, composition = exposure) {
    cityLinks = new Map();
    const scoped=!!document.getElementById("country").value;
    body.classList.toggle("is-scoped",scoped);
    const sample=rows[0];
    limits.textContent=sample ? (sample.target_band_label || ((sample.target_low_c??9)+"–"+(sample.target_high_c??26)+" °C UTCI")) : "";
    headingBand.textContent=limits.textContent;
    const headers=[...table.tHead.rows[0].cells].filter(h=>!h.hidden && h.dataset.field!=="exposure");
    const rendered=table.tBodies[0].rows;
    for (const [i,row] of rows.entries()) {
      const line=rendered[i], fields={};
      headers.forEach((h,index)=>{
        const cell=line.cells[index], key=h.dataset.field;
        cell.dataset.field=key;
        fields[key]=cell;
      });
      for (const [key, tied, rank] of [["world",row.graphicWorldTie,row.rank],
               ["local",row.graphicLocalTie,row.country_rank??row.countryRank??row.localRank]]) {
        if (!fields[key]) continue;
        rawContents(fields[key]);
        fields[key].append(span("visual-value",(tied?"=":"")+rank));
      }
      cityLink(fields.city,row);
      const meta=span("place-meta");
      const labels=scoped?[]:[countryName(row)];
      const province=provinceName(row);
      if (province && row.province!==row.city) labels.push(province);
      if (row.climate_area && row.climate_area!==row.city) labels.push(areaName(row));
      if (fields.months) labels.push(fields.months.textContent);
      meta.textContent=labels.join(" · ");
      if (labels.length) fields.city.append(meta);
      if (!scoped) rankingGraphic.addPlaceFlag(meta,row);
      const num=Number(row.comfort_score);
      rawContents(fields.score);
      const score=span("visual-value",rankingGraphic.formatScore(num));
      let digits=6;
      if (num<100 && decimal(num,2)===decimal(100,2)) {
        while(digits<14 && decimal(num,digits)===decimal(100,digits)) digits++;
        score.append(span("precise-score",decimal(num,digits)));
      }
      fields.score.title = tr("scorePrecision", {score:decimal(num,digits)});
      fields.score.append(score);
      line.append(composition(row));
    }
    syncCity();
    if (scoped && sample) {
      const scope=span("scope-note",document.getElementById("country").selectedOptions[0].textContent+
        " · "+tr("chart.worldwide")+" "+(sample.worldCount ?? 689));
      document.getElementById("summary").append(scope);
      rankingGraphic.addPlaceFlag(scope,sample);
    }
  }
  return {present, cityData};
})();
;
/* Each column links to the selected city's six year-round rankings. */
(() => {
  const {initial, cities} = JSON.parse(document.getElementById("guide-data").textContent);
  const get = name => document.getElementById("guide-" + name);
  const controls = get("controls");
  const second = get("second");
  const table = get("table");
  const copy = get("copy");
  const fields = ["", "2"].map(suffix => ({
    picker: get("city" + suffix), query: get("query" + suffix), empty: get("empty" + suffix)
  }));
  const rows = [...get("results").rows];
  const routes = rows.map(row => row.querySelector(".guide-open").href.split("#")[0]);
  const headings = [...table.tHead.rows[0].cells].slice(-2);
  const [scoreLabel, rankLabel] = headings.map(cell => cell.textContent);
  const collate = new Intl.Collator(locale);
  const names = Object.entries(cities).map(([id, [name, aliases]]) => ({
    id, name, terms: fold([name, aliases, id].join(" "))
  })).sort((a,b) => collate.compare(a.name, b.name));
  const params = new URLSearchParams(location.search);
  const city = params.get("city") ?? (params.has("choose") ? "" : initial);
  const selected = [Object.hasOwn(cities, city) ? city : "", params.get("city2")];
  if (!selected[0] || !Object.hasOwn(cities, selected[1]) || selected[1] === city) selected[1] = "";
  second.hidden = !selected[1];
  let copiedTimer;

  function save() {
    const target = new URL(location.href);
    for (const key of ["city", "city2", "choose"]) target.searchParams.delete(key);
    if (selected[0]) {
      target.searchParams.set("city", selected[0]);
      if (selected[1]) target.searchParams.set("city2", selected[1]);
    } else {
      target.searchParams.set("choose", "1");
    }
    target.hash = "ranking-guide";
    saveState(target);
  }

  function comparison(id, index, title) {
    const [name, , values] = cities[id];
    const [rank, score] = values[index];
    const link = document.createElement("a");
    link.href = routes[index] + "#city-" + id;
    link.className = "guide-comparison";
    link.dataset.city = id;
    link.setAttribute("aria-label", [title, name, rankLabel, rank, scoreLabel, decimal(score, 2)].join(" · "));
    const label = document.createElement("span");
    label.className = "guide-place";
    label.textContent = name;
    const rankText = document.createElement("strong");
    rankText.textContent = decimal(rank, 0);
    rankText.dataset.label = rankLabel;
    const scoreText = document.createElement("span");
    scoreText.textContent = decimal(score, 2);
    scoreText.dataset.label = scoreLabel;
    link.append(label, rankText, scoreText);
    return link;
  }

  function display() {
    const [first, other] = selected;
    table.hidden = !first;
    copy.disabled = get("add").disabled = !first;
    get("add").hidden = !second.hidden;
    get("remove").hidden = second.hidden;
    get("url").hidden = true;
    clearTimeout(copiedTimer);
    copy.textContent = tr("custom.shareLink");
    if (!first) return;
    table.classList.toggle("guide-pair", !!other);
    get("current").textContent = other ? controls.dataset.hint : cities[first][0];
    headings[0].textContent = other ? cities[first][0] : scoreLabel;
    headings[1].textContent = other ? cities[other][0] : rankLabel;
    rows.forEach((row, index) => {
      const board = row.querySelector(".guide-open");
      const left = row.cells[3], right = row.cells[4];
      if (other) {
        board.removeAttribute("href");
        left.replaceChildren(comparison(first, index, board.textContent));
        right.replaceChildren(comparison(other, index, board.textContent));
      } else {
        board.href = routes[index] + "#city-" + first;
        const [rank, score] = cities[first][2][index];
        left.textContent = decimal(score, 2);
        right.textContent = decimal(rank, 0);
      }
    });
  }

  function filter(index) {
    const {query, picker, empty} = fields[index];
    const matches = names.filter(item => item.id !== selected[1 - index] && matchesSearch(item.terms, query.value));
    if (!matches.some(item => item.id === selected[index])) {
      // Never substitute the first alphabetic result for an ambiguous search.
      selected[index] = matches.length === 1 ? matches[0].id : "";
    }
    const options = matches.map(item => new Option(item.name, item.id));
    if (!selected[index]) options.unshift(new Option(controls.dataset.select, ""));
    picker.replaceChildren(...options);
    picker.value = selected[index];
    picker.disabled = !matches.length;
    empty.hidden = !!matches.length;
  }

  function change(index) {
    if (!second.hidden) filter(1 - index);
    display();
    save();
  }

  fields.forEach(({query, picker}, index) => {
    query.value = "";
    query.addEventListener("input", () => { filter(index); change(index); });
    picker.addEventListener("change", () => { selected[index] = picker.value; change(index); });
  });
  get("add").onclick = () => {
    second.hidden = false;
    filter(1);
    display();
    fields[1].query.focus();
  };
  get("remove").onclick = () => {
    second.hidden = true;
    selected[1] = fields[1].query.value = "";
    fields[1].empty.hidden = true;
    filter(0);
    display();
    save();
    get("add").focus();
  };
  copy.onclick = async () => {
    save();
    const url = location.href;
    try {
      await navigator.clipboard.writeText(url);
      if (url !== location.href) return;
      clearTimeout(copiedTimer);
      copy.textContent = tr("custom.copied");
      copiedTimer = setTimeout(() => { copy.textContent = tr("custom.shareLink"); }, 1800);
    } catch {
      if (url !== location.href) return;
      const field = get("url");
      field.value = url;
      field.setAttribute("aria-label", tr("custom.shareLink"));
      field.hidden = false;
      field.select();
    }
  };

  filter(0);
  if (!second.hidden) filter(1);
  display();
  controls.hidden = false;
})();
;
const analyticsConfig={"goatcounter_code":"lisiqi00","allowed_hosts":["lisiqi1983.github.io"]}
;
(() => {
  "use strict";
  const cfg = typeof analyticsConfig !== "undefined" ? analyticsConfig : null;
  const meta = document.querySelector('meta[name="goatcounter-endpoint"]');
  const code = (cfg && typeof cfg.goatcounter_code === "string" ? cfg.goatcounter_code : "").trim();
  const hosts = cfg && Array.isArray(cfg.allowed_hosts) && cfg.allowed_hosts.length
    ? cfg.allowed_hosts : ["lisiqi1983.github.io"];
  const endpoint = code ? "https://" + code + ".goatcounter.com/count" : (meta ? meta.content.trim() : "");
  if (!endpoint || location.protocol !== "https:" || !hosts.includes(location.hostname)) return;

  const sent = new Set();
  function track(path, title) {
    if (sent.has(path) || !window.goatcounter || typeof window.goatcounter.count !== "function") return;
    sent.add(path);
    window.goatcounter.count({ path, title: title || path, event: true });
  }

  function inject() {
    if (document.querySelector("script[data-goatcounter]")) return;
    const s = document.createElement("script");
    s.async = true;
    s.src = "https://gc.zgo.at/count.js";
    s.setAttribute("data-goatcounter", endpoint);
    document.head.append(s);
  }

  function schedule() {
    const go = () => {
      if (typeof requestIdleCallback === "function") requestIdleCallback(inject, { timeout: 2500 });
      else setTimeout(inject, 0);
    };
    if (document.readyState === "complete") go();
    else window.addEventListener("load", go, { once: true });
  }

  document.addEventListener("click", event => {
    const cityLink = event.target.closest("a.city-link");
    if (cityLink) {
      const m = (cityLink.getAttribute("href") || "").match(/^#city-(\d+)$/);
      if (m) track("event/city-open/" + m[1], "Open city " + m[1]);
      return;
    }
    if (event.target.closest("#ranking-graphic button")) {
      const page = document.body.dataset.page || "story";
      track("event/export-png/" + page, "Export PNG " + page);
      return;
    }
    const dl = event.target.closest("a[download]:not([data-custom-csv])");
    if (dl) {
      const href = (dl.getAttribute("href") || "").split("?")[0].split("#")[0];
      const base = href.split("/").pop();
      if (base) track("event/download/" + base, "Download " + base);
    }
  });

  document.addEventListener("change", event => {
    const sel = event.target.closest("select#country");
    if (sel && sel.value) track("event/filter-country/" + sel.value, "Filter country " + sel.value);
  });

  window.addEventListener("custom:years", event => {
    if (event.detail) track("event/custom-years/" + event.detail, "Custom years " + event.detail);
  });
  window.addEventListener("custom:preset", event => {
    if (event.detail) track("event/custom-preset/" + event.detail, "Custom preset " + event.detail);
  });
  window.addEventListener("custom:share", () => track("event/custom-share", "Custom share link"));
  window.addEventListener("custom:csv", () => track("event/custom-csv", "Custom CSV download"));

  schedule();
})();
