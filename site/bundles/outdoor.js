const outdoorDataVersion="c17a10473b86"
;
/* The three languages read the same lossless CSV slices and rank unrounded scores. */
(() => {
  "use strict";
  loadPlaces();
  const $ = id => document.getElementById(id);
  const labels = JSON.parse($("outdoor-labels").textContent);
  const l = (key, values = {}) => labels[key].replace(/\{(\w+)\}/g, (_, name) => values[name]);
  const size = 20;
  const pageMonths = new Intl.DateTimeFormat(locale, {month:"long", timeZone:"UTC"});
  const month = $("month"), rain = $("rain"), time = $("time");
  const purposes = document.querySelectorAll('a[data-annual-switch="outdoor"], a[data-annual-switch="relocation"]');
  const profileOf = link => link.dataset.annualSwitch === "relocation" ? "relocation" : "travel";
  const country = $("country"), query = $("query");
  const timing = $("timing"), modeButtons = [...$("out-mode").querySelectorAll("button")];
  const controls = [month,time,rain,timing,country,query];
  const files = new Map(), windowMethods = $("out-method-file").href;
  const shortMonth = new Intl.DateTimeFormat(locale, {month:"short", timeZone:"UTC"});
  let meta, page = 1, version = 0, shown = [], expanded = "", comfort = false, profile = "travel";
  const missing = "—";
  const percentFields = new Set(["above_2000_pct", "air_coverage_pct", "weather_coverage_pct", "altitude_coverage_pct", "fine_air_coverage_pct"]);
  for (let number = 1; number <= 12; number++) {
    month.add(new Option(pageMonths.format(Date.UTC(2000, number - 1, 15)), String(number)));
  }

  function element(tag, text, css) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (css) node.className = css;
    return node;
  }
  function number(row, key) {
    const val = row?.[key];
    if (val == null || String(val).trim() === "") return null;
    const n = Number(val);
    return Number.isFinite(n) ? n : null;
  }
  function display(value, places = 1) {
    return value === null ? missing : decimal(value, places);
  }
  function printRow(row, key, digits = 1) {
    const value = number(row, key);
    return percentFields.has(key) && value !== null ? percent(value / 100) : display(value, digits);
  }
  function restore() {
    const qs = new URLSearchParams(location.search);
    comfort = ["comfort-travel","comfort-relocation"].includes(qs.get("profile"));
    profile = ["relocation","comfort-relocation"].includes(qs.get("profile")) ? "relocation" : "travel";
    timing.value = comfort && qs.get("time") === "flex" ? "flex" : "free";
    for (const [name, control, fallback] of [["month",month,"0"],
             ["rain",rain,"shower"],["time",time,"activity"],["country",country,""]]) {
      const value = qs.get(name);
      control.value = [...control.options].some(o => o.value === value) ? value : fallback;
    }
    query.value = qs.get("q") || "";
    page = Math.max(1, parseInt(qs.get("page"), 10) || 1);
    expanded = /^#city-(\d+)$/.exec(location.hash)?.[1] || "";
  }
  function writeUrl() {
    const url = new URL(location.href), move = profile === "relocation";
    const mode = comfort ? "comfort-" + profile : move ? "relocation":"";
    const clock = comfort ? (timing.value === "flex" ? "flex":"") : (time.value !== "activity" ? time.value:"");
    for (const [key, val] of [["profile",mode],["month",!move && month.value !== "0" ? month.value:""],
      ["rain",!comfort && !move && rain.value !== "shower" ? rain.value:""],["time",move ? "" : clock],
      ["country",country.value],["q",query.value.trim()],["page",page > 1 ? String(page):""]]) {
      if (val) url.searchParams.set(key, val); else url.searchParams.delete(key);
    }
    if (expanded) url.hash = "city-" + expanded;
    else if (url.hash.startsWith("#city-")) url.hash = "";
    saveState(url);
  }
  function setCountryOptions() {
    const countries = new Map([...meta.values()].map(row => [row.iso3, countryName(row)]));
    [...countries.entries()].sort((a, b) => a[1].localeCompare(b[1], locale)).forEach(
      ([code, name]) => country.add(new Option(name, code)));
  }
  function changes(entry) {
    const moving = profile === "relocation";
    const clock = moving ? "activity" : time.value, wet = moving ? "shower" : rain.value;
    const t = number(entry.period, comfort ? "thermal" : "outdoor_thermal_" + clock);
    const out = number(entry.period, comfort ? entry.scoreKey + "_outdoor" : "outdoor_" + clock + "_" + wet);
    const air = number(entry.annual, "air_score");
    if (entry.score === null || out === null || t === null || (moving && air === null)) return null;
    // Attribute each signed change once. Keep the published grid-weighted
    // score intact rather than applying altitude to an average city score.
    const blend = moving ? 0.8*out + 0.2*air : out;
    const steps = {[comfort ? "thermalBase" : "windowBase"]: t, rain:out-t};
    if (moving) steps.pollution = blend-out;
    steps.height = entry.score-blend;
    return steps;
  }
  function breakdown(entry) {
    const steps = changes(entry);
    if (!steps) return element("span", missing);
    const wrapper = element("dl", null, "out-changes");
    for (const [key, raw] of Object.entries(steps)) {
      const base = key === "windowBase" || key === "thermalBase";
      const value = Math.abs(raw) < .005 ? 0 : raw;
      const sign = base ? "base" : value < 0 ? "loss" : value > 0 ? "gain" : "flat";
      const item = element("div", null, "out-" + sign);
      item.dataset.change = key;
      item.append(element("dt", l(key)), element("dd", (sign === "gain" ? "+" : "") + decimal(value, 2)));
      wrapper.append(item);
    }
    return wrapper;
  }
  function rankRows(entries) {
    entries.sort((a, b) => (b.score ?? -1) - (a.score ?? -1) || Number(a.id) - Number(b.id));
    let prev = null, rank = 0;
    entries.forEach((entry, i) => {
      if (entry.score === null) {entry.rank = null; return;}
      if (entry.score !== prev) rank = i + 1;
      prev = entry.score;
      entry.rank = rank;
    });
  }
  function addValue(list, name, value) {
    const wrapper = element("div");
    wrapper.append(element("dt", name), element("dd", value));
    list.append(wrapper);
  }
  function bounds(row) {
    const low = number(row, "relocation_low"), high = number(row, "relocation_high");
    return low === null || high === null ? missing : display(low) + " – " + display(high);
  }
  function linkCity(target, path, id) {
    const url = new URL(path, location.href);
    for (const key of ["country","q","layout"]) {
      const value = new URL(location.href).searchParams.get(key);
      if (value) url.searchParams.set(key, value);
    }
    url.hash = "city-" + id;
    target.href = url.href;
  }
  function share(row, key) {
    const value = number(row, key);
    return value === null ? missing : percent(value);
  }
  function comfortDetails(area, entry) {
    const p = entry.period, moving = profile === "relocation";
    const report = element("div", null, moving ? "out-resident" : "out-trip");
    const metrics = element("dl", null, "out-metrics");
    const add = (key, value) => addValue(metrics, l(key), value);
    if (moving) {
      const first = number(p, "tough_start");
      const name = offset => shortMonth.format(Date.UTC(2000, first - 1 + offset, 15));
      add("season", first === null ? missing : name(0) + " – " + name(2));
      add("quarter", printRow(p, "tough_outdoor"));
      add("nights", printRow(p, "hot_nights"));
    } else {
      const days = element("dl", null, "out-metrics out-distribution");
      for (let i = 0; i <= 3; i++) addValue(days, l("days" + i), share(p, "trip_" + i));
      report.append(element("h4", l("distribution")), days, element("p", l("fixedTrip")));
      for (const [label,key] of [["threeHours","3h"],["lightRain","light"],["sun","sun"],["snow","precip"]]) {
        add(label, share(p,"trip_2plus_" + key));
      }
      add("starts", p.trip_starts + " / " + p.trip_target);
    }
    report.append(element("h4", l(moving ? "seasonTitle":"alternatives")), metrics);
    if (number(p, moving ? "tough_start":"trip_2plus") === null || entry.score === null) {
      report.append(element("p", l("insufficient"), "out-notice"));
    }
    const selected = element("dl", null, "out-metrics");
    addValue(selected, l("thermalScore"), printRow(p,"thermal",2));
    addValue(selected, l("outdoor"), printRow(p,entry.scoreKey + "_outdoor",2));
    for (const [label, key] of [["humidity","rh_below30"],["hot","hot_hours"],["cold","cold_hours"]]) {
      addValue(selected, l(label), share(p,key));
    }
    addValue(selected, l("dates"), p.valid_days + " / " + p.target_days);
    report.append(element("h4", l("conditions")), selected);
    area.append(report);
  }
  function cityDetails(entry, span) {
    const row = element("tr", null, "out-details"), cell = element("td");
    row.id = "out-details-" + entry.id; cell.colSpan = span;
    const area = element("div", null, "out-detail-content");
    area.append(element("h3", l("details") + " · " + cityName(entry.meta)));
    const metrics = element("dl", null, "out-metrics");
    const old = entry.annual;
    const outlook = entry.outlook;
    if (outlook) comfortDetails(area, entry);
    else addValue(metrics, l("outdoor"), printRow(old, "outdoor",2));
    for (const [label, field, digits] of [["air","air_score",2],["pm","pm25",1],
      ["elevation","elevation_m",0],["above","above_2000_pct",1],["airCoverage","air_coverage_pct",1],
      ["fineCoverage","fine_air_coverage_pct",1],["altCoverage","altitude_coverage_pct",1]]) {
      addValue(metrics, l(label), printRow(old, field, digits));
    }
    if (!outlook && number(old, "relocation") === null) addValue(metrics, l("bounds"), bounds(old));
    area.append(element("h4", l("annual")), metrics);
    const comparison = element("div");
    area.append(element("h4", l("compare")), comparison);
    const guide = document.querySelector(".guide-link")?.cloneNode(true);
    if (guide) {
      const target = new URL(guide.href);
      target.searchParams.delete("choose");
      target.searchParams.set("city", entry.id);
      guide.href = target.href;
      const links = element("p",null,"links");
      links.append(guide);
      area.append(links);
    }
    if (old.original_score != null && old.li13_score != null) {
      const three = element("div", null, "out-three");
      for (const [name, key, path] of [["original","original","./"],["li13","li13","li-13/"]]) {
        const group = element("div"), link = element("a", l(name));
        linkCity(link, path, entry.id);
        group.append(link, element("strong", printRow(old, key + "_score",2)));
        three.append(group);
      }
      const combined = element("div");
      const travel = printRow(old, outlook ? "comfort_travel":"travel_activity_shower",2);
      combined.append(element("span", l(outlook ? "freePair":"composite")),
        element("strong", travel + " / " + printRow(old, outlook ? "comfort_relocation":"relocation",2)));
      three.append(combined); comparison.replaceChildren(three);
    } else comparison.textContent = l("methodUnavailable");
    if (outlook) {cell.append(area); row.append(cell); return row;}
    if (profile === "travel") {
      const alternatives = element("dl", null, "out-metrics");
      for (const choice of rain.options) {
        addValue(alternatives, choice.text, printRow(entry.period, "travel_" + time.value + "_" + choice.value, 2));
      }
      area.append(element("h4", l("variants")), alternatives);
    }
    const weather = element("dl", null, "out-metrics");
    for (const [label, field] of [["weatherCoverage","weather_coverage_pct"],["blocked","rain_blocked_days"],
                                   ["coldRain","cold_rain_hours"],["spell","wet_spell_days"]]) {
      addValue(weather, l(label), printRow(entry.period, field));
    }
    area.append(element("h4", l("rainReadings")), weather);
    cell.append(area); row.append(cell); return row;
  }
  function showPage(scroll = false) {
    const moving = profile === "relocation", scoped = Boolean(country.value);
    const insight = comfort ? (moving ? "nights":"twoPlus") : (moving ? "pm":"days");
    const columns = ["global", ...(scoped ? ["localRank"]:[]), "city", moving ? "relocation":"travel", "losses", insight];
    const header = $("out-head");
    header.replaceChildren(...columns.map(key => {
      const th = element("th", l(key)); th.scope = "col"; th.dataset.field = key; return th;
    }));
    const body = $("rows"); body.replaceChildren();
    const count = Math.max(1, Math.ceil(shown.length / size));
    const selected = expanded ? shown.findIndex(x => x.id === expanded) : -1;
    updateGuideCity(selected >= 0 ? expanded : shown.length === 1 ? shown[0].id : "");
    if (selected >= 0) page = Math.floor(selected / size) + 1;
    page = Math.min(page, count);
    for (const entry of shown.slice((page-1)*size,page*size)) {
      const row = body.insertRow(); row.dataset.cityId = entry.id;
      row.insertCell().textContent = display(entry.rank, 0);
      if (scoped) row.insertCell().textContent = display(entry.localRank, 0);
      const place = row.insertCell(), city = element("button", cityName(entry.meta), "city-link");
      const info = [countryName(entry.meta)];
      if (entry.meta.climate_area !== entry.meta.city) info.push(l("seat", {area:areaName(entry.meta)}));
      place.append(city, element("small", info.join(" · ")));
      city.type = "button";
      city.setAttribute("aria-expanded", String(expanded === entry.id));
      city.onclick = () => {
        expanded = expanded === entry.id ? "" : entry.id;
        writeUrl(); showPage(); $("rows").querySelector('[data-city-id="'+entry.id+'"] .city-link').focus({preventScroll:true});
      };
      const score = row.insertCell(); score.className = "out-score";
      score.textContent = display(entry.score, 2);
      if (entry.score !== null) score.title = tr("scorePrecision", {score:decimal(entry.score, 6)});
      if (!comfort && moving && entry.score === null && bounds(entry.annual) !== missing) {
        score.append(element("small", l("ranges") + " " + bounds(entry.annual)));
      }
      row.insertCell().append(breakdown(entry));
      const last = row.insertCell();
      last.className = "out-insight";
      if (comfort) {
        last.textContent = moving ? printRow(entry.period,"hot_nights") : share(entry.period, "trip_2plus");
        if (last.textContent === missing) last.title = l("insufficient");
      } else {
        last.textContent = moving ? printRow(entry.annual, "pm25") : printRow(entry.period, "days2_" + time.value + "_" + rain.value);
      }
      for (const [index, key] of columns.entries()) {
        row.cells[index].dataset.field = key;
        row.cells[index].dataset.label = l(key);
      }
      if (expanded === entry.id) {
        city.setAttribute("aria-controls","out-details-"+entry.id);
        body.append(cityDetails(entry,columns.length));
        if (scroll) row.scrollIntoView({block:"center"});
      }
    }
    $("prev").disabled = page <= 1; $("next").disabled = page >= count;
    $("out-page").textContent = shown.length ? tr("page",{n:page,total:count}) : tr("empty");
  }
  function cached(key, read) {
    if (!files.has(key)) files.set(key, read().catch(error => {files.delete(key); throw error;}));
    return files.get(key);
  }
  // Retain the public CSV format as a fallback for older browsers and stale caches.
  function csvTable(path, monthKey = "0") {
    return cached(path, async () => {
      const grouped = new Map();
      for (const row of await load(path, ",")) {
        const key = row.month || "0";
        if (!grouped.has(key)) grouped.set(key, new Map());
        grouped.get(key).set(row.city_id, row);
      }
      return grouped;
    }).then(groups => groups.get(monthKey));
  }
  async function csvCommon() {
    const [cities, annual, outlook, pairs] = await Promise.all([
      csvTable("data/cities.csv"), csvTable("data/outdoor/annual.csv"),
      csvTable("data/outdoor/comfort/annual.csv").catch(() => null),
      csvTable("data/li13/v1/comparison.csv").catch(() => null)
    ]);
    for (const [id, city] of cities) {
      const pair = pairs?.get(id), scores = outlook?.get(id);
      Object.assign(city, annual.get(id), {
        original_score:pair?.original_score, li13_score:pair?.li13_score,
        comfort_travel:scores?.travel, comfort_relocation:scores?.relocation
      });
    }
    return cities;
  }
  async function unpack(key) {
    const path = "site/outdoor-data/" + key + ".zbin?v=" + outdoorDataVersion;
    const response = await fetch(asset(path));
    if (!response.ok) throw Error("Missing outdoor data");
    const stream = response.body.pipeThrough(new DecompressionStream("gzip"));
    const [name, fields] = await new Response(stream).json();
    const ids = fields.city_id, columns = Object.entries(fields);
    if (name !== key || !ids.length || columns.some(([, values]) => values.length !== ids.length)) {
      throw Error("Invalid outdoor data");
    }
    const table = new Map();
    ids.forEach((id,i) => {
      const row = {};
      for (const [field, values] of columns) row[field] = values[i];
      table.set(id, row);
    });
    return table;
  }
  function readTable(key, fallback) {
    return cached(key, async () => {
      if (typeof DecompressionStream === "function" && typeof outdoorDataVersion === "string" &&
          location.protocol !== "file:") {
        try {return await unpack(key);} catch { /* A CSV download can still succeed. */ }
      }
      return fallback();
    });
  }
  async function update({sync = false, scroll = false} = {}) {
    const seq = ++version, moving = profile === "relocation";
    const monthly = !moving && month.value !== "0";
    const folder = comfort ? "data/outdoor/comfort/" : "data/outdoor/";
    const mode = comfort ? "comfort" : "windows";
    for (const link of purposes) {
      if (profileOf(link) === profile) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
    if (!sync) updateLanguageLinks();
    for (const button of modeButtons) button.setAttribute("aria-pressed", String(button.dataset.mode === mode));
    for (const label of document.querySelectorAll("[data-tour]")) label.hidden = moving || (comfort && !label.contains(month));
    timing.closest("label").hidden = moving || !comfort;
    $("results").classList.toggle("comfort-mode", comfort);
    $("results").classList.toggle("out-local", Boolean(country.value));
    $("out-comfort-info").hidden = !comfort;
    $("out-window-info").hidden = $("out-window-limits").hidden = comfort;
    $("out-method-file").href = comfort ? windowMethods + "#whole-day-comfort" : windowMethods;
    const resources = document.querySelectorAll("#results .resources a[download]");
    resources[0].href = asset(folder + "annual.csv");
    resources[1].href = asset(folder + "monthly.csv");
    const choice = comfort ? (moving ? "routineChoice" : timing.value === "flex" ? "flexChoice" : "freeChoice")
      : (moving ? "moveChoice" : monthly ? "monthChoice" : "annualChoice");
    $("out-scenario").textContent = [l(choice), comfort && l(moving ? "readings":"tripNote"),
      l("lossNote"), l("tie")].filter(Boolean).join(" ");
    const monthKey = monthly ? month.value : "0";
    const key = mode + "/" + (monthly ? monthKey.padStart(2,"0") : "annual");
    try {
      if (!files.has(key) || !meta) {
        updateGuideCity("");
        $("summary").setAttribute("aria-busy","true");
        $("summary").textContent = tr("loading"); $("rows").replaceChildren();
        $("prev").disabled = $("next").disabled = true; $("out-page").textContent = "";
      }
      // Load the selected view immediately, even for a direct link to a single month.
      const [cities, period] = await Promise.all([
        readTable("common", csvCommon),
        readTable(key, () => csvTable(folder + (monthly ? "monthly.csv" : "annual.csv"), monthKey))
      ]);
      if (version !== seq) return;
      if (!meta) {
        meta = cities;
        setCountryOptions();
        const region = new URLSearchParams(location.search).get("country");
        if (region) country.value = region;
        country.disabled = false;
        $("results").classList.toggle("out-local", Boolean(country.value));
      }
      if (!period || period.size !== meta.size) throw Error("Missing outdoor rows");
      const travelKey = comfort ? (timing.value === "flex" ? "travel_flex" : "travel") : "travel_" + time.value + "_" + rain.value;
      const scoreKey = moving ? "relocation" : travelKey;
      const entries = [...meta.values()].map(city => {
        const row = period.get(city.city_id);
        if (!row) throw Error("Missing city");
        return {id:city.city_id, meta:city, annual:city, outlook:comfort,
                period:row, scoreKey, score:number(row,scoreKey)};
      });
      rankRows(entries);
      const scoped = country.value ? entries.filter(x=>x.meta.iso3 === country.value) : entries;
      let previous = null, localRank = 0;
      scoped.forEach((x,i)=>{
        if (x.score !== previous) localRank=i+1;
        previous=x.score; x.localRank=x.score===null?null:localRank;
      });
      const term = query.value.trim();
      shown = term ? scoped.filter(x=>matchesSearch(searchablePlace(x.meta), query.value)) : scoped;
      const message = [l("scope",{total:entries.length,ranked:entries.filter(x=>x.rank!==null).length})];
      if (country.value) message.push(l("countryCount",{region:country.selectedOptions[0].text,total:scoped.length,ranked:scoped.filter(x=>x.rank!==null).length}));
      if (term) message.push(l("matched",{count:shown.length}));
      $("summary").textContent = message.join(" ");
      showPage(scroll); if (sync) writeUrl();
    } catch (error) {
      if (seq === version) {
        files.delete(key);
        fail();
      }
    } finally {
      if (seq === version) $("summary").setAttribute("aria-busy","false");
    }
  }
  function fail() {
    updateGuideCity("");
    const retry = element("button", tr("retry"));
    retry.type = "button";
    retry.onclick = () => update({sync:true, scroll:true});
    $("summary").replaceChildren(document.createTextNode(tr("error") + " "),retry);
    $("rows").replaceChildren();
    $("out-page").textContent=""; $("prev").disabled = $("next").disabled = true;
  }
  for (const link of purposes) {
    link.addEventListener("click", event => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const next = profileOf(link);
      if (profile === next) return;
      profile = next; page = 1; expanded = "";
      update({sync:true});
    });
  }
  for (const button of modeButtons) {
    button.onclick = () => {
      const next = button.dataset.mode === "comfort";
      if (comfort === next) return;
      comfort = next; page = 1;
      update({sync:true});
    };
  }
  for (const input of controls) {
    input.addEventListener(input === query ? "input" : "change", () => {
      page = 1; expanded = ""; update({sync:true});
    });
  }
  for (const [id, delta] of [["prev",-1],["next",1]]) $(id).onclick = () => {
    expanded=""; page+=delta; showPage(); writeUrl(); focusResults();
  };
  window.addEventListener("popstate",()=>{restore(); update({scroll:true});});
  country.disabled = true;
  restore(); update({scroll:true});
})();
