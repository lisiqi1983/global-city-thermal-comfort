let words;
function label(key, args={}) {
  return words[key].replace(/\{(\w+)\}/g, (_, name) => args[name]);
}
function el(name, value, cls) {
  const item = document.createElement(name);
  if (value != null) item.textContent = value;
  if (cls) item.className = cls;
  return item;
}
const monthFormatter = new Intl.DateTimeFormat(locale,{month:"short",timeZone:"UTC"});
const monthName = n => monthFormatter.format(Date.UTC(2000,n-1,15));
function monthRange(first,last) {
  if (Number(first) === Number(last)) return monthName(first);
  return monthName(first)+"–"+(Number(last) < Number(first) ? label("nextYear")+" " : "")+monthName(last);
}
function selected(id) { return document.getElementById(id)?.selectedOptions?.[0]?.textContent || ""; }
function metric(name, value) {
  const box = el("div");
  box.append(el("dt",name),el("dd",value));
  return box;
}
function context(row) {
  const kind = document.body.dataset.page;
  const night = kind === "night";
  let selection = [];
  if (kind === "monthly") selection = [selected("month")];
  if (kind === "seasonal") selection = [selected("aim"), monthRange(row.start_month,row.end_month), selected("profile")];
  if (night) selection = [selected("view"),monthRange(row.start_month,row.end_month)];
  if (kind === "index" && document.body.dataset.annualMethod === "custom" && row.start_month) {
    const parts = [];
    if (row.years && (row.environment || row.years !== "2006-2025")) parts.push(row.years.replace("-", "–"));
    parts.push(Number(row.start_month) === 1 && Number(row.end_month) === 12
      ? tr("custom.allMonths")
      : monthRange(row.start_month, row.end_month));
    selection = parts;
  }
  const method = document.body.dataset.annualMethod;
  const title = row.environment ? tr("custom.outdoorTitle") : method === "li13" ? tr("li.title") :
    method === "custom" ? tr("custom.title") : label(kind === "index" ? "annual" : kind);
  return [title, ...selection,
    night ? label("dark") : label("day")].filter(Boolean).join(" · ");
}
function current(row, data) {
  const block = el("section",null,"city-context");
  block.append(el("h3",context(row)));
  const stats = el("dl",null,"city-stats");
  const rank = (value,tied) => (tied?label("tied")+" ":"")+value;
  const local = row.country_rank ?? row.countryRank ?? row.localRank;
  const localCount = row.localCount ?? data.count;
  stats.append(metric(label("score"),rankingGraphic.formatScore(Number(row.comfort_score))),
    metric(label("global"),rank(row.rank,row.graphicWorldTie)+" / "+(row.worldCount ?? 689)));
  const country = countryName(row);
  if (localCount === 1) stats.append(metric(label("country"),label("only",{country})));
  else stats.append(metric(label("local",{country}),rank(local,row.graphicLocalTie)+" / "+localCount));
  block.append(stats);
  const precision = el("details",null,"city-score-precision");
  const num = Number(row.comfort_score);
  let digits = 6;
  while (num < 100 && digits < 14 && decimal(num,digits) === decimal(100,digits)) digits++;
  precision.append(el("summary",tr("scoreHow")), el("p",tr("scorePrecision",{score:decimal(num,digits)})));
  block.append(precision);
  const info = el("p",null,"city-band-label");
  if (row.environment) {
    const env = row.environment;
    info.textContent = row.target_band_label + " · " + outdoorLabel(env.mask);
    const effects = el("dl", null, "city-environment");
    for (const key of outdoorFields) {
      const item = metric(tr("custom." + key), outdoorValue(env, key));
      if (key !== "base" && Math.abs(env[key]) >= .005) {
        item.className = env[key] > 0 ? "is-up" : "is-down";
      }
      effects.append(item);
    }
    block.append(info, effects, el("p", tr("custom.envFactors"), "city-note"));
    return block;
  }
  info.textContent = label("periods")+" · "+label("band")+" "+(row.target_band_label || ((row.target_low_c ?? 9)+"–"+(row.target_high_c ?? 26)+" °C UTCI"));
  const bar = el("div",null,"exposure-bar"), values = el("div",null,"exposure-key city-key");
  bar.setAttribute("aria-hidden","true");
  ["cold","band","hot"].forEach((key,index) => {
    const fraction = rankingGraphic.fractions(row)[index];
    const portion = el("span",null,key);
    portion.style.flexGrow=fraction;
    bar.append(portion);
    values.append(el("span",label(key)+" "+rankingGraphic.formatPercent(fraction)+"%",key));
  });
  block.append(info,bar,values);
  // Annual CSV penalties use 5,475 normalized activity hours and 3 penalty points per hour.
  const coldLoss = row.cold_loss ?? (Number(row.cold_penalty) * 100 / 16425);
  const heatLoss = row.heat_loss ?? (Number(row.heat_penalty) * 100 / 16425);
  if (Number.isFinite(Number(coldLoss)) && Number.isFinite(Number(heatLoss))) {
    const lossParts = [
      label("coldLoss")+" −"+decimal(coldLoss,2),
      label("hotLoss")+" −"+decimal(heatLoss,2),
    ];
    if (document.body.dataset.annualMethod === "custom" && (row.cold_slope === "steep" || Number(row.cold_weight) !== 1 || Number(row.heat_weight) !== 1)) {
      if (row.cold_slope === "steep") lossParts.push(tr("custom.slopeSteep"));
      if (Number(row.cold_weight) !== 1 || Number(row.heat_weight) !== 1) {
        lossParts.push(`×${Number(row.cold_weight).toLocaleString(locale)} / ×${Number(row.heat_weight).toLocaleString(locale)}`);
      }
    }
    const loss = el("p", lossParts.join(" · "), "city-note");
    block.append(loss);
  }
  return block;
}
function highest(series) {
  const maximum = Math.max(...series.map(row => row[2]));
  const months = series.flatMap((row,i) => row[2] === maximum ? [monthName(i+1)] : []);
  const list = months.length===12 ? label("all") : new Intl.ListFormat(locale,{style:"short",type:"conjunction"}).format(months);
  return list+" · "+rankingGraphic.formatScore(maximum);
}
function selectedMonth(row) {
  return Number(row.calendar_month ?? (row.start_month && Number(row.start_month) === Number(row.end_month) ? row.start_month : 0));
}
function withFilters(path) {
  const url = new URL((document.body.dataset.localeRoot || "./") + path, location.href);
  const filters = new URLSearchParams(location.search);
  for (const key of ["country", "q", "layout"]) {
    if (filters.get(key)) url.searchParams.set(key, filters.get(key));
  }
  return url;
}
function calendar(row,data) {
  const block = el("section",null,"city-calendar");
  block.append(el("h3",label("comparison")),el("p",label("note"),"city-note"));
  const peaks = el("dl",null,"city-peaks");
  peaks.append(metric(label("peakDay"),highest(data.day)),metric(label("peakNight"),highest(data.night)));
  block.append(peaks);
  const table = el("table"), head = table.createTHead().insertRow(), body = table.createTBody();
  for (const key of ["month","day","dark"]) {
    const header = el("th",label(key)); header.scope="col"; head.append(header);
  }
  const selMonth = selectedMonth(row);
  for (let i=0;i<12;i++) {
    const line=body.insertRow(), head=el("th"), month=monthName(i+1);
    head.scope="row";
    if (selMonth===i+1) line.className="city-selected";
    const dest = withFilters("monthly.html");
    dest.searchParams.set("month",i+1); dest.searchParams.set("city",row.city_id);
    dest.hash="profile";
    const link=el("a",month); link.href=dest.href; link.setAttribute("aria-label",label("see",{month}));
    head.append(link);line.append(head);
    for (const entry of [data.day[i],data.night[i]]) {
      const cell=line.insertCell(), score=rankingGraphic.formatScore(entry[2]), track=el("span",null,"city-meter");
      cell.title=label("scoreRank",{score,rank:entry[0]});
      track.style.setProperty("--score",entry[2]+"%");
      track.setAttribute("aria-hidden","true");
      cell.append(el("b",score),track);
    }
  }
  block.append(table);
  return block;
}
function seasons(data) {
  const block=el("section",null,"city-seasons");
  block.append(el("h3",label("dataTitle")),el("p",label("standard"),"city-note"));
  const list=el("dl");
  for (const key of ["winter_warmth","summer_coolness"]) {
    const [rank,,score,first,last]=data.seasons[key];
    list.append(metric(label(key)+" · "+monthRange(first,last),label("scoreRank",{score:rankingGraphic.formatScore(score),rank})));
  }
  block.append(list);
  return block;
}
function languages() {
  const picker = el("label",null,"city-languages"), select = el("select");
  const menu = document.querySelector(".language-menu .languages");
  picker.append(el("span",menu.getAttribute("aria-label")),select);
  for (const link of menu.querySelectorAll("[data-language]")) {
    const option = new Option(link.textContent,link.dataset.language);
    option.lang = link.lang; option.selected = link.dataset.language === locale;
    select.add(option);
  }
  select.onchange = () => {
    const link = [...menu.querySelectorAll("[data-language]")].find(link => link.dataset.language === select.value);
    if (!link) return;
    const destination = new URL(link.href);
    destination.search = location.search;
    destination.hash = location.hash;
    location.assign(destination);
  };
  return picker;
}
function pairedAnnual(row, data, pair) {
  const block = el("section", null, "annual-pair");
  block.append(el("h3", tr("li.cityCompare")));
  const methods = el("div", null, "city-methods");
  block.append(methods);
  for (const [key, name] of [["original","li.original"], ["li13","li.short"]]) {
    const section = el("div");
    const stats = el("dl", null, "city-stats");
    stats.append(metric(label("score"), rankingGraphic.formatScore(Number(pair[key+"_score"]))),
      metric(label("global"), pair[key+"_rank"]+" / 689"),
      metric(label("local",{country:countryName(row)}), pair[key+"_country_rank"]+" / "+data.count));
    section.append(el("h4", tr(name)), stats);
    methods.append(section);
  }
  const outdoor = el("div"), scores = el("dl", null, "city-stats");
  outdoor.append(el("h4", tr("nav.outdoor")), scores);
  methods.append(outdoor);
  for (const [key, score, rank] of [["out.travel","travel_activity_shower","rank_travel"],
                                    ["out.relocation","relocation","rank_relocation"]]) {
    const hasScore = pair[score] != null && String(pair[score]).trim() !== "";
    scores.append(metric(tr(key), hasScore ? decimal(Number(pair[score]), 2) : "—"));
    if (hasScore && pair[rank]) {
      scores.lastChild.append(el("small", label("global") + " " + pair[rank] + " / " + cityComparison.totals[rank]));
    }
  }
  const targetMethod = document.body.dataset.annualMethod === "li13" ? "index" : "li13";
  const existing = document.querySelector(`[data-annual-switch="${targetMethod}"]`);
  let other;
  if (existing) {
    other = existing.cloneNode(true);
  } else {
    other = el("a", tr(targetMethod === "li13" ? "li.short" : "li.original"));
    const url = withFilters(targetMethod === "li13" ? "li-13/" : "");
    url.hash = location.hash;
    other.href = url.href;
  }
  const env = el("a",tr("cityTravelAnnual"));
  const url = withFilters("outdoor.html");
  url.hash = "city-"+row.city_id; env.href=url.href;
  const links = el("div", null, "links");
  other.dataset.compareThermal = ""; env.dataset.compareOutdoor = "";
  links.append(other,env);
  const month = selectedMonth(row);
  if (month) {
    const trip = el("a", tr("cityTravelMonth", {month:monthName(month)}));
    trip.dataset.compareMonth = "";
    url.searchParams.set("month", month);
    trip.href = url.href;
    links.append(trip);
  }
  const guide = document.querySelector(".guide-link")?.cloneNode(true);
  if (guide) {
    const comparison = new URL(guide.href);
    comparison.searchParams.delete("choose");
    comparison.searchParams.set("city",row.city_id);
    guide.href = comparison.href;
    guide.title = tr("guideFor", {city:cityName(row)});
    guide.setAttribute("aria-label",guide.title);
    links.append(guide);
  }
  block.append(links, el("p",tr("li.originalMonths"),"city-note"));
  return block;
}
export function render(container,row,data,labels) {
  const pair = cityComparison.rows[row.city_id];
  words = labels;
  const meta=[countryName(row),provinceName(row),row.climate_area && row.climate_area!==row.city ? label("area")+" · "+areaName(row) : ""].filter(Boolean);
  const area=el("p",Array.from(new Set(meta)).join(" · "),"city-area");
  container.removeAttribute("aria-live");
  container.replaceChildren(area,current(row,data),...(pair ? [pairedAnnual(row,data,pair)] : []),
    calendar(row,data),seasons(data),languages());
  rankingGraphic.addPlaceFlag(area,row);
}
