/* The three languages read the same CSVs and rank unrounded scores. */
(() => {
  "use strict";
  loadPlaces();
  const $ = id => document.getElementById(id);
  const labels = JSON.parse($("outdoor-labels").textContent);
  const l = (key, values = {}) => labels[key].replace(/\{(\w+)\}/g, (_, name) => values[name]);
  const size = 20;
  const pageMonths = new Intl.DateTimeFormat(locale, {month:"long", timeZone:"UTC"});
  const month = $("month"), profile = $("profile"), rain = $("rain"), time = $("time");
  const country = $("country"), query = $("query");
  let meta, annual, months, pairs, page = 1, version = 0, shown = [], expanded = "";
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
    for (const [name, control, fallback] of [["profile",profile,"travel"],["month",month,"0"],
             ["rain",rain,"shower"],["time",time,"activity"],["country",country,""]]) {
      const value = qs.get(name);
      control.value = [...control.options].some(o => o.value === value) ? value : fallback;
    }
    query.value = qs.get("q") || "";
    page = Math.max(1, parseInt(qs.get("page"), 10) || 1);
    expanded = /^#city-(\d+)$/.exec(location.hash)?.[1] || "";
  }
  function writeUrl() {
    const url = new URL(location.href), move = profile.value === "relocation";
    for (const [key, val] of [["profile",move ? "relocation":""],["month",!move && month.value !== "0" ? month.value:""],
      ["rain",!move && rain.value !== "shower" ? rain.value:""],["time",!move && time.value !== "activity" ? time.value:""],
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
  function losses(entry) {
    const moving = profile.value === "relocation", w = moving ? 0.8 : 1;
    const clock = moving ? "activity" : time.value, wet = moving ? "shower" : rain.value;
    const t = number(entry.period, "outdoor_thermal_" + clock);
    const out = number(entry.period, "outdoor_" + clock + "_" + wet);
    const air = number(entry.annual, "air_score");
    if (entry.score === null || out === null || t === null || (moving && air === null)) return null;
    const loss = {thermal:w*(100-t), rain:w*(t-out)};
    if (moving) loss.pollution = 0.2*(100-air);
    loss.height = w*out + (moving ? 0.2*air : 0) - entry.score;
    return loss;
  }
  function breakdown(entry) {
    const wrapper = element("div", null, "out-loss");
    const loss = losses(entry);
    if (!loss) {wrapper.textContent = missing; return wrapper;}
    const strip = element("div", null, "out-strip"), key = element("div", null, "out-key");
    strip.setAttribute("aria-hidden", "true");
    for (const [name, raw] of Object.entries(loss)) {
      const value = Math.max(0, raw), part = element("i", null, "part-" + name);
      part.style.width = value + "%";
      strip.append(part);
      const legend = element("span", null, "part-" + name);
      legend.append(element("i"), document.createTextNode(l(name) + " " + decimal(value, 1)));
      key.append(legend);
    }
    wrapper.append(strip, key);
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
  function loadPair() {
    if (!pairs) {
      pairs = load("data/li13/v1/comparison.csv", ",")
        .then(rows => new Map(rows.map(row => [row.city_id, row])))
        .catch(error => {pairs = undefined; throw error;});
    }
    return pairs;
  }
  function cityDetails(entry, span) {
    const row = element("tr", null, "out-details"), cell = element("td");
    row.id = "out-details-" + entry.id; cell.colSpan = span;
    const area = element("div", null, "out-detail-content");
    area.append(element("h3", l("details") + " · " + cityName(entry.meta)));
    const metrics = element("dl", null, "out-metrics");
    const old = entry.annual;
    for (const [label, field, digits] of [["outdoor","outdoor",1],["air","air_score",1],["pm","pm25",1],
      ["elevation","elevation_m",0],["above","above_2000_pct",1],["airCoverage","air_coverage_pct",1],
      ["fineCoverage","fine_air_coverage_pct",1],["altCoverage","altitude_coverage_pct",1]]) {
      addValue(metrics, l(label), printRow(old, field, digits));
    }
    if (number(old, "relocation") === null) addValue(metrics, l("bounds"), bounds(old));
    area.append(element("h4", l("annual")), metrics);
    const comparison = element("div");
    area.append(element("h4", l("compare")), comparison);
    loadPair().then(data => {
      const pair = data.get(entry.id), three = element("div", null, "out-three");
      for (const [name, key, path] of [["original","original","./"],["li13","li13","li-13/"]]) {
        const group = element("div"), link = element("a", l(name));
        linkCity(link, path, entry.id);
        group.append(link, element("strong", printRow(pair, key + "_score")));
        three.append(group);
      }
      const combined = element("div");
      combined.append(element("span", l("composite")),
        element("strong", printRow(old, "travel_activity_shower") + " / " + printRow(old, "relocation")));
      three.append(combined); comparison.replaceChildren(three);
    }).catch(() => {comparison.textContent = l("methodUnavailable");});
    if (profile.value === "travel") {
      const alternatives = element("dl", null, "out-metrics");
      for (const choice of rain.options) {
        addValue(alternatives, choice.text, printRow(entry.period, "travel_" + time.value + "_" + choice.value));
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
    const moving = profile.value === "relocation", scoped = Boolean(country.value);
    const columns = ["global", ...(scoped ? ["localRank"]:[]), "city", moving ? "relocation":"travel", "losses", moving ? "pm":"days"];
    const header = $("out-head");
    header.replaceChildren(...columns.map(key => {
      const th = element("th", l(key)); th.scope = "col"; return th;
    }));
    const body = $("rows"); body.replaceChildren();
    const count = Math.max(1, Math.ceil(shown.length / size));
    const selected = expanded ? shown.findIndex(x => x.id === expanded) : -1;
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
      score.textContent = display(entry.score);
      if (moving && entry.score === null && bounds(entry.annual) !== missing) {
        score.append(element("small", l("ranges") + " " + bounds(entry.annual)));
      }
      row.insertCell().append(breakdown(entry));
      const raw = moving ? printRow(entry.annual, "pm25") : printRow(entry.period, "days2_" + time.value + "_" + rain.value);
      row.insertCell().textContent = raw;
      if (expanded === entry.id) {
        city.setAttribute("aria-controls","out-details-"+entry.id);
        body.append(cityDetails(entry,columns.length));
        if (scroll) row.scrollIntoView({block:"center"});
      }
    }
    $("prev").disabled = page <= 1; $("next").disabled = page >= count;
    $("out-page").textContent = shown.length ? tr("page",{n:page,total:count}) : tr("empty");
  }
  async function update({sync = false, scroll = false} = {}) {
    const seq = ++version, moving = profile.value === "relocation";
    for (const label of document.querySelectorAll("[data-tour]")) label.hidden = moving;
    const monthly = !moving && month.value !== "0";
    $("out-scenario").textContent = l(moving ? "moveChoice" : monthly ? "monthChoice" : "annualChoice") + " " + l("lossNote");
    if (!annual) return;
    let period = annual;
    try {
      if (monthly) {
        if (!months) months = load("data/outdoor/monthly.csv", ",").then(rows => {
          const grouped = new Map();
          for (const row of rows) {
            if (!grouped.has(row.month)) grouped.set(row.month, new Map());
            grouped.get(row.month).set(row.city_id, row);
          }
          return grouped;
        }).catch(error => {months = undefined; throw error;});
        $("summary").textContent = tr("loading"); $("rows").replaceChildren();
        const byMonth = await months;
        if (version !== seq) return;
        period = byMonth.get(month.value);
        if (!period) throw Error("Missing month");
      }
      const scoreKey = moving ? "relocation" : "travel_" + time.value + "_" + rain.value;
      const entries = [...meta.values()].map(city => {
        const row = period.get(city.city_id);
        return {id:city.city_id, meta:city, annual:annual.get(city.city_id), period:row, score:number(row,scoreKey)};
      });
      rankRows(entries);
      const scoped = country.value ? entries.filter(x=>x.meta.iso3 === country.value) : entries;
      let previous = null, localRank = 0;
      scoped.forEach((x,i)=>{
        if (x.score !== previous) localRank=i+1;
        previous=x.score; x.localRank=x.score===null?null:localRank;
      });
      const term = fold(query.value.trim());
      shown = term ? scoped.filter(x=>searchablePlace(x.meta).includes(term)) : scoped;
      const message = [l("scope",{total:entries.length,ranked:entries.filter(x=>x.rank!==null).length})];
      if (country.value) message.push(l("countryCount",{region:country.selectedOptions[0].text,total:scoped.length,ranked:scoped.filter(x=>x.rank!==null).length}));
      if (term) message.push(l("matched",{count:shown.length}));
      message.push(l("tie"));
      $("summary").textContent = message.join(" ");
      showPage(scroll); if (sync) writeUrl();
    } catch (error) {
      if (seq === version) fail();
    }
  }
  function fail() {
    $("summary").textContent = tr("error"); $("rows").replaceChildren();
    $("out-page").textContent=""; $("prev").disabled = $("next").disabled = true;
  }
  for (const input of [profile,month,time,rain,country,query]) {
    input.disabled = true;
    input.addEventListener(input === query ? "input" : "change", () => {
      page = 1; expanded = ""; update({sync:true});
    });
  }
  for (const [id, delta] of [["prev",-1],["next",1]]) $(id).onclick = () => {
    expanded=""; page+=delta; showPage(); writeUrl();
  };
  window.addEventListener("popstate",()=>{restore(); update({scroll:true});});
  Promise.all([load("data/cities.csv",","),load("data/outdoor/annual.csv",",")]).then(([cities, data]) => {
    meta = new Map(cities.map(row => [row.city_id,row])); annual = new Map(data.map(row => [row.city_id,row]));
    for (const control of [profile,month,time,rain,country,query]) control.disabled = false;
    setCountryOptions(); restore(); update({scroll:true});
  }).catch(fail);
})();
