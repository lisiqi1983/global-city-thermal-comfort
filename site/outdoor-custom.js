/* The reference and personal opportunity methods share one table and scoring rule.
   Mask bits: passing showers, PM2.5 and elevation. Zero is still an opportunity score. */
const outdoorFields = ["base", "rain", "air", "altitude"];
const outdoorBits = {rain:1, air:2, altitude:4};

function outdoorBandLabel(p, duration) {
  return bandDisplayLabel(p) + " · " + (duration ? tr("custom.hours", {n:duration}) : tr("custom.meanHours"));
}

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
  const tiles = new Set();
  function file(name, decode) {
    if (!cache.has(name)) {
      const request = fetch(asset("site/custom-data/outdoor-v1/" + name)).then(response => {
        if (!response.ok) throw new Error(String(response.status));
        return decode(response);
      }).catch(error => {
        if (cache.get(name) === request) cache.delete(name);
        throw error;
      });
      cache.set(name, request);
    }
    return cache.get(name);
  }
  // Small annual bands and larger month tiles share a bounded, recency-ordered cache.
  const annualFiles = new Set();
  function remember(keys, name, limit) {
    keys.delete(name);
    keys.add(name);
    if (keys.size > limit) {
      const oldest = keys.values().next().value;
      keys.delete(oldest);
      cache.delete(oldest);
    }
  }
  async function unpack(response) {
    return new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  }
  function yearFile(name, magic, a, b, columns, Type) {
    return file(name, async response => {
      const raw = await unpack(response);
      const view = new DataView(raw);
      const count = view.getUint32(8, true);
      if (String.fromCharCode(...new Uint8Array(raw, 0, 4)) !== magic ||
          view.getUint16(4, true) !== a || view.getUint16(6, true) !== b ||
          !count || view.getUint32(12, true) !== columns ||
          raw.byteLength !== 16 + count * columns * Type.BYTES_PER_ELEMENT) {
        throw new Error("Invalid annual outing data");
      }
      return {count, values:new Type(raw, 16)};
    });
  }
  // Whole-period links need only six exact counts per grid. Retain all three
  // durations and both rain rules so subsequent changes cost no extra fetch.
  async function fullYear(lo, hi, duration) {
    const name = `annual/${2*lo}-${2*hi}.zbin`;
    remember(annualFiles, name, 12);
    const [grid, band] = await Promise.all([
      yearFile("annual/grid.zbin", "GRD1", 1, 7305, 9, Float64Array),
      yearFile(name, "ANN1", 2*lo, 2*hi, 6, Uint16Array),
    ]);
    const {count, values} = band;
    if (grid.count !== count) throw new Error("Mismatched outing grids");
    grid.cells ??= Array.from({length:count}, (_, i) =>
      Array.from({length:8}, (_, col) => grid.values[col*count+i]));
    const result = new Uint16Array(count * 4);
    const first = duration ? duration-2 : 0;
    const last = duration ? first : 2;
    for (let i=0, j=0; i<count; i++, j+=4) {
      result[j] = 7305;
      result[j+1] = grid.values[8*count+i];
      for (let d=first; d<=last; d++) {
        result[j+2] += values[d*count+i];
        result[j+3] += values[(d+3)*count+i];
      }
    }
    return {cells:grid.cells, blocks:[{values:result}], stride:1, months:[0]};
  }
  // Lower and upper thresholds come in pairs (whole and half degrees).
  // A tile contains the four five-year blocks, all durations and both rain rules.
  function windows(lo, hi) {
    const calendar = !lo;
    const name = "windows/" + (calendar ? "calendar" : lo + "-" + hi) + ".zbin";
    if (!calendar) remember(tiles, name, 4);
    return file(name, async response => {
      const raw = await unpack(response);
      const view = new DataView(raw);
      const count = view.getUint32(8, true), size = count * 48;
      const width = hi === 30 ? 1 : 2;
      const length = calendar ? size + 48 : size * 6 * width * (lo === 22 ? 1 : 2);
      if (view.getUint32(0) !== 0x57494e31 || view.getUint16(4,true) !== lo || view.getUint16(6,true) !== hi ||
          !count || view.getUint32(12,true) !== 48 || raw.byteLength !== 16 + length) throw new Error("Invalid outing tile");
      const data = new Uint8Array(raw, 16);
      if (!calendar) {
        // Invert byte differences in-place once. Keep at most four decoded tiles.
        for (const [steps, stride] of [[3, size], [2, 3*size], [width, 6*size], [lo === 22 ? 1 : 2, width*6*size]]) {
          for (let start = 0; start < length; start += steps * stride) {
            for (let k = start + stride; k < start + steps * stride; k++) data[k] += data[k-stride];
          }
        }
      }
      return {count, data, width};
    });
  }

  async function personalBlock(loC, hiC, duration, starts) {
    const lo = Math.floor(loC), hi = Math.floor(hiC);
    const [calendar, tile] = await Promise.all([windows(0,0), windows(lo,hi)]);
    const {count, data, width} = tile;
    if (calendar.count !== count) throw new Error("Mismatched outing calendar");
    const size = count * 48;
    const offset = ((loC-lo)*2*width + (hiC-hi)*2) * 6 * size;
    const base = offset + (duration ? duration-2 : 0) * size;
    const wet = base + 3 * size;
    const result = new Uint16Array(count * 12 * 4);
    for (const start of starts) {
      const period = (start - 2006) / 5 * 12;
      for (let i=0, j=0; i<count; i++) {
        for (let m=0; m<12; m++, j+=4) {
          const k = i*48 + period + m;
          result[j] += calendar.data[period+m];
          result[j+1] += calendar.data[48+k];
          result[j+2] += duration ? data[base+k] : data[base+k] + data[base+k+size] + data[base+k+2*size];
          result[j+3] += duration ? data[wet+k] : data[wet+k] + data[wet+k+size] + data[wet+k+2*size];
        }
      }
    }
    return {count, values:result};
  }
  async function readBlock(start, end = start+4) {
    return file(`opportunities-${start}-${end}.zbin`, async response => {
      const raw = await unpack(response);
      const view = new DataView(raw);
      const count = view.getUint32(8, true);
      if (view.getUint32(0) !== 0x4f555431 || view.getUint16(4, true) !== 1 ||
          view.getUint16(6, true) !== start || !count ||
          view.getUint32(12, true) !== 4 || raw.byteLength !== 16 + count * 12 * 8) throw new Error("Invalid outdoor data");
      return {count, values:new Uint16Array(raw, 16)};
    });
  }
  // Match the compensated group sums used for the downloadable rankings, including exact ties.
  function accumulate(city, key, value) {
    const corrected = value - city.error[key];
    const next = city[key] + corrected;
    city.error[key] = (next - city[key]) - corrected;
    city[key] = next;
  }

  async function periodData(p, loC, hiC, duration) {
    if (p.years === "2006-2025" && p.start === 1 && p.end === 12) {
      return fullYear(loC, hiC, duration);
    }
    const [first, last] = p.years.split("-").map(Number);
    const starts = [2006, 2011, 2016, 2021].filter(year => year >= first && year + 4 <= last);
    const reference = loC === 13 && hiC === 26 && !duration;
    const requests = !reference ? [personalBlock(loC, hiC, duration, starts)] :
      starts.length === 4 ? [readBlock(first,last)] : starts.map(year => readBlock(year));
    const [meta, ...blocks] = await Promise.all([file("cells.json", r => r.json()), ...requests]);
    if (meta.version !== 1 || meta.columns.join(",") !== "city_id,weight,w_f,w_f2_lo,w_air,w_air_f2_lo,missing_pm,missing_f" ||
        blocks.some(block => block.count !== meta.cells.length)) throw new Error("Invalid outdoor metadata");
    const months = Array.from({length: 12}, (_, i) => i).filter(i =>
      (i + 1 - p.start + 12) % 12 <= (p.end - p.start + 12) % 12);
    return {cells:meta.cells, blocks, stride:12, months};
  }

  return async function load(cities, p, mask, duration) {
    const rain = mask & 1, air = mask & 2, elevation = mask & 4;
    const {loC, hiC} = bandBoundsC(p);
    const {cells, blocks, stride, months} = await periodData(p, loC, hiC, duration);
    const byCity = new Map(cities.map(city => [Number(city.city_id), city]));
    const totals = new Map();
    cells.forEach(([id, w, wF, wF2, wA, wAF2, noPM, noF], i) => {
      let days = 0, complete = 0, hits = 0, thermalHits = 0;
      for (const {values} of blocks) {
        for (const month of months) {
          const off = (i * stride + month) * 4;
          days += values[off];
          complete += values[off+1];
          thermalHits += values[off+2];
          if (rain) hits += values[off+3];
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
      const total = (duration ? 1 : 3) * complete;
      if (hits > thermalHits || thermalHits > total || complete > days) throw new Error("Invalid outing counts");
      city.perfect &&= hits === total && (!elevation || wF === w) && !air;
      accumulate(city, "coverage", 100 * w * complete / days);
      if (!complete) return;
      const outdoor = 100 * hits / total;
      const points = air ? 0.8 * outdoor * (elevation ? wF2 : w) + 0.2 * (elevation ? wAF2 : wA)
                         : outdoor * (elevation ? wF : w);
      // Attribute each change once, preserving the original grid-level score.
      accumulate(city, "base", w * (100 * thermalHits / total));
      accumulate(city, "wet", w * outdoor);
      accumulate(city, "blended", air ? 0.8 * outdoor * w + 0.2 * wA : outdoor * w);
      accumulate(city, "score", points);
    });
    const rows = [];
    const band = outdoorBandLabel(p, duration);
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
        target_low_c:loC, target_high_c:hiC, target_band_label:band,
        band_slug:`opportunities-${loC}-${hiC}C-${duration || "mean"}-${mask}-${p.years}`});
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
