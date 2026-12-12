/* The fixed 13–26°C opportunity method feeds the same table as thermal comfort.
   Mask bits: passing showers, PM2.5 and elevation. Zero is still an opportunity score. */
const outdoorFields = ["base", "rain", "air", "altitude"];
const outdoorBits = {rain:1, air:2, altitude:4};

function outdoorLabel(mask) {
  const factors = Object.keys(outdoorBits).filter(key => mask & outdoorBits[key]);
  return factors.length ? factors.map(key => tr("custom." + key)).join(" · ") : tr("custom.baseOnly");
}

function outdoorValue(env, key) {
  if (key !== "base" && !(env.mask & outdoorBits[key])) return "—";
  const v = env[key];
  return (key !== "base" && v >= 0.005 ? "+" : "") + decimal(Math.abs(v) < 0.005 ? 0 : v, 2);
}

const loadOutdoorRows = (() => {
  const cache = new Map();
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

  return async function load(cities, p, mask) {
    const rain = mask & 1, air = mask & 2, elevation = mask & 4;
    const byCity = new Map(cities.map(city => [Number(city.city_id), city]));
    const [first, last] = p.years.split("-").map(Number);
    const starts = [2006, 2011, 2016, 2021].filter(year => year >= first && year + 4 <= last);
    const requests = starts.length === 4 ? [readBlock(first,last)] : starts.map(year => readBlock(year));
    const [meta, ...blocks] = await Promise.all([file("cells.json", r => r.json()), ...requests]);
    if (meta.version !== 1 || meta.columns.join(",") !== "city_id,weight,w_f,w_f2_lo,w_air,w_air_f2_lo,missing_pm,missing_f" ||
        blocks.some(block => block.getUint32(8,true) !== meta.cells.length)) throw new Error("Invalid outdoor metadata");
    const months = Array.from({length: 12}, (_, i) => i).filter(i =>
      (i + 1 - p.start + 12) % 12 <= (p.end - p.start + 12) % 12);
    const totals = new Map();
    meta.cells.forEach(([id, w, wF, wF2, wA, wAF2, noPM, noF], i) => {
      let days = 0, complete = 0, hits = 0, thermalHits = 0;
      for (const block of blocks) {
        for (const month of months) {
          const off = 16 + (i * 12 + month) * 8;
          days += block.getUint16(off, true);
          complete += block.getUint16(off + 2, true);
          thermalHits += block.getUint16(off + 4, true);
          if (rain) hits += block.getUint16(off + 6, true);
        }
      }
      if (!rain) hits = thermalHits;
      if (!totals.has(id)) {
        const fields = {base:0, wet:0, blended:0, score:0, coverage:0, weight:0};
        totals.set(id, {...fields, valid:true, perfect:true, error:{...fields}});
      }
      const city = totals.get(id);
      accumulate(city, "weight", w);
      city.valid &&= complete > 0 && (!air || noPM === 0) && (!elevation || noF === 0);
      city.perfect &&= hits === 3 * complete && (!elevation || wF === w) && !air;
      accumulate(city, "coverage", 100 * w * complete / days);
      if (!complete) return;
      const outdoor = 100 * hits / (3 * complete);
      const points = air ? 0.8 * outdoor * (elevation ? wF2 : w) + 0.2 * (elevation ? wAF2 : wA)
                         : outdoor * (elevation ? wF : w);
      // Attribute each change once, preserving the original grid-level score.
      accumulate(city, "base", w * (100 * thermalHits / (3 * complete)));
      accumulate(city, "wet", w * outdoor);
      accumulate(city, "blended", air ? 0.8 * outdoor * w + 0.2 * wA : outdoor * w);
      accumulate(city, "score", points);
    });
    const rows = [];
    for (const [id, result] of totals) {
      if (!result.valid || result.coverage / result.weight < 90) continue;
      const {weight, wet, blended} = result;
      const score = result.perfect ? 100 : result.score / weight;
      const environment = {
        mask, base:result.base / weight,
        rain:rain ? (wet - result.base) / weight : 0,
        air:air ? (blended - wet) / weight : 0,
        altitude:elevation ? score - blended / weight : 0,
      };
      rows.push({...byCity.get(id), score, comfort_score:score, environment,
        start_month:p.start, end_month:p.end, years:p.years,
        target_low_c:13, target_high_c:26, target_band_label:"13–26 °C UTCI",
        band_slug:"opportunities-" + mask + "-" + p.years});
    }
    return rows;
  };
})();

function outdoorComposition(row) {
  const cell = document.createElement("td");
  cell.dataset.field = "exposure";
  const parts = add(cell, "div", undefined, "env-impacts");
  for (const key of outdoorFields) {
    const env = row.environment;
    const value = outdoorValue(env, key);
    const sign = value === "—" ? "off" : key === "base" ? "base"
      : env[key] >= 0.005 ? "gain" : env[key] <= -0.005 ? "loss" : "flat";
    const entry = add(parts, "div", undefined, "env-" + sign);
    add(entry, "small", tr("custom." + key));
    add(entry, "span", value);
  }
  return cell;
}
