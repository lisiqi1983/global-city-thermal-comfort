/* Optional 13–26°C outdoor opportunity comparison on the Custom page. */
function mountOutdoorComparison(panel, {matchBand, cities, selection}) {
  const cache = new Map();
  const byCity = new Map(cities.map(city => [Number(city.city_id), city]));
  const number = new Intl.NumberFormat(locale, {maximumFractionDigits: 1, minimumFractionDigits: 1});
  const size = 10;
  let generation = 0;
  let signature = "";
  let page = 0;
  let ranked = [];
  const el = (parent, tag, text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    parent.append(node);
    return node;
  };
  const note = el(panel, "p");
  note.setAttribute("role", "status");
  note.setAttribute("aria-live", "polite");
  const align = el(panel, "button", tr("custom.envAlign"));
  align.type = "button";
  align.className = "env-align";
  align.onclick = () => { matchBand(); boxes[0].focus({preventScroll:true}); };
  const options = el(panel, "fieldset");
  options.setAttribute("aria-label", tr("custom.envTitle"));
  const flags = new URL(location.href).searchParams.get("environment");
  const initial = flags !== null && /^[0-7]$/.test(flags) ? Number(flags) : 5;
  const boxes = ["envRain", "envAir", "envAltitude"].map((key, index) => {
    const label = el(options, "label");
    const input = el(label, "input");
    input.type = "checkbox";
    input.checked = Boolean(initial & (1 << index));
    label.append(" " + tr("custom." + key));
    input.onchange = () => refresh(true);
    return input;
  });
  el(panel, "p", tr("custom.envBasis")).className = "env-basis";
  const table = el(panel, "table");
  const head = el(el(table, "thead"), "tr");
  for (const key of ["custom.envRank", "chart.cityArea", "chart.scoreOutOf100"]) el(head, "th", tr(key)).scope = "col";
  const body = el(table, "tbody");
  const controls = el(panel, "div");
  controls.className = "env-pager";
  const prev = el(controls, "button", "←");
  const label = el(controls, "span");
  const next = el(controls, "button", "→");
  prev.type = next.type = "button";
  prev.setAttribute("aria-label", tr("custom.envPrev"));
  next.setAttribute("aria-label", tr("custom.envNext"));
  prev.onclick = () => { page--; display(); };
  next.onclick = () => { page++; display(); };

  function display() {
    const {country, query} = selection();
    const terms = fold(query).trim().split(/\s+/u).filter(Boolean);
    const matches = ranked.filter(({city}) => (!country || city.iso3 === country) &&
      terms.every(term => city.searchText.includes(term)));
    const pages = Math.max(1, Math.ceil(matches.length / size));
    page = Math.max(0, Math.min(page, pages - 1));
    prev.disabled = page === 0;
    next.disabled = page + 1 === pages;
    label.textContent = tr("page", {n: page + 1, total: pages});
    body.replaceChildren();
    if (!matches.length) {
      el(el(body, "tr"), "td", tr("empty")).colSpan = 3;
      return;
    }
    for (const row of matches.slice(page * size, page * size + size)) {
      const line = el(body, "tr");
      line.dataset.cityId = String(row.city.city_id);
      el(line, "td", row.rank);
      el(line, "td", cityName(row.city) + " · " + countryName(row.city));
      el(line, "td", number.format(row.score));
    }
  }

  function file(name, decode) {
    if (!cache.has(name)) {
      cache.set(name, fetch(asset("site/custom-data/outdoor-v1/" + name)).then(response => {
        if (!response.ok) throw new Error(String(response.status));
        return decode(response);
      }).catch(error => { cache.delete(name); throw error; }));
    }
    return cache.get(name);
  }
  async function readBlock(start, end = start+4) {
    return file(`opportunities-${start}-${end}.zbin`, async response => {
      const raw = await new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
      const view = new DataView(raw);
      const count = view.getUint32(8, true);
      if (view.getUint32(0) !== 0x4f555431 || view.getUint16(4, true) !== 1 ||
          view.getUint16(6, true) !== start || !count ||
          view.getUint32(12, true) !== 4 || raw.byteLength !== 16 + count * 12 * 8) throw new Error("Invalid outdoor data");
      return view;
    });
  }
  // Match the compensated group sums used for the downloadable rankings, including exact ties.
  function accumulate(city, key, value) {
    const corrected = value - city.error[key];
    const next = city[key] + corrected;
    city.error[key] = (next - city[key]) - corrected;
    city[key] = next;
  }
  async function refresh(force = false) {
    if (!panel.open) {
      generation++;
      signature = "";
      panel.querySelector(".env-period").textContent = "";
      note.setAttribute("aria-busy", "false");
      return;
    }
    const p = selection();
    panel.querySelector(".env-period").textContent = p.years.replace("-", "–") + " · " + periodText(p.start,p.end);
    const [rain, air, elevation] = boxes.map(input => input.checked);
    const mask = Number(rain) + 2 * Number(air) + 4 * Number(elevation);
    const url = new URL(location.href);
    if (url.searchParams.get("environment") !== String(mask)) {
      url.searchParams.set("environment", String(mask));
      saveState(url);
    }
    const compatible = p.unit === "C" && p.low === 13 && p.high === 26;
    options.disabled = !compatible;
    align.hidden = compatible;
    if (!compatible) {
      generation++;
      signature = "";
      note.setAttribute("aria-busy", "false");
      table.hidden = controls.hidden = true;
      body.replaceChildren();
      note.textContent = tr("custom.envMismatch", {band: bandDisplayLabel(p)});
      return;
    }
    const key = [p.years, p.start, p.end, mask].join("/");
    if (key === signature && !force) {
      if (!table.hidden) display();
      return;
    }
    signature = key;
    const current = ++generation;
    page = 0;
    ranked = [];
    body.replaceChildren();
    table.hidden = controls.hidden = true;
    note.setAttribute("aria-busy", "true");
    note.textContent = tr("custom.envLoading");
    try {
      const [first, last] = p.years.split("-").map(Number);
      const starts = [2006, 2011, 2016, 2021].filter(year => year >= first && year + 4 <= last);
      const requests = starts.length === 4 ? [readBlock(first,last)] : starts.map(year => readBlock(year));
      const [meta, ...blocks] = await Promise.all([file("cells.json", r => r.json()), ...requests]);
      if (current !== generation || !panel.open) return;
      if (meta.version !== 1 || meta.columns.join(",") !== "city_id,weight,w_f,w_f2_lo,w_air,w_air_f2_lo,missing_pm,missing_f" ||
          blocks.some(block => block.getUint32(8,true) !== meta.cells.length)) throw new Error("Invalid outdoor metadata");
      const months = Array.from({length: 12}, (_, i) => i).filter(i =>
        (i + 1 - p.start + 12) % 12 <= (p.end - p.start + 12) % 12);
      const totals = new Map();
      meta.cells.forEach(([id, w, wF, wF2, wA, wAF2, noPM, noF], i) => {
        let days = 0, complete = 0, hits = 0;
        for (const block of blocks) {
          for (const month of months) {
            const off = 16 + (i * 12 + month) * 8;
            days += block.getUint16(off, true);
            complete += block.getUint16(off + 2, true);
            hits += block.getUint16(off + (rain ? 6 : 4), true);
          }
        }
        if (!totals.has(id)) totals.set(id, {score: 0, coverage: 0, weight: 0, valid: true, perfect: true,
          error: {score: 0, coverage: 0, weight: 0}});
        const city = totals.get(id);
        accumulate(city, "weight", w);
        city.valid &&= complete > 0 && (!air || noPM === 0) && (!elevation || noF === 0);
        city.perfect &&= hits === 3 * complete && (!elevation || wF === w) && !air;
        accumulate(city, "coverage", 100 * w * complete / days);
        if (!complete) return;
        const outdoor = 100 * hits / (3 * complete);
        const points = air ? 0.8 * outdoor * (elevation ? wF2 : w) + 0.2 * (elevation ? wAF2 : wA)
                           : outdoor * (elevation ? wF : w);
        accumulate(city, "score", points);
      });
      ranked = [...totals].filter(([,r]) => r.valid && r.coverage / r.weight >= 90)
        .map(([id,r]) => ({city: byCity.get(id), score: r.perfect ? 100 : r.score / r.weight}))
        .sort((a,b) => b.score - a.score || Number(a.city.city_id) - Number(b.city.city_id));
      ranked.forEach((row,i) => { row.rank = i && row.score === ranked[i-1].score ? ranked[i-1].rank : i+1; });
      note.textContent = tr("custom.envCount", {n: ranked.length, total: totals.size});
      table.hidden = controls.hidden = false;
      display();
    } catch (error) {
      if (current !== generation || !panel.open) return;
      signature = "";
      note.replaceChildren(document.createTextNode(tr("custom.dataError") + " "));
      const retry = el(note, "button", tr("retry"));
      retry.type = "button";
      retry.onclick = () => refresh(true);
    } finally {
      if (current === generation) note.setAttribute("aria-busy", "false");
    }
  }
  window.addEventListener("popstate", () => {
    const value = new URL(location.href).searchParams.get("environment") ?? "";
    if (!/^[0-7]$/.test(value)) return;
    boxes.forEach((input, i) => { input.checked = Boolean(Number(value) & (1 << i)); });
  });
  return refresh;
}
