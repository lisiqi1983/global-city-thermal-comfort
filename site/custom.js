"use strict";

const byId = id => document.getElementById(id);
const pageSize = 20;
const DEFAULTS = {
  unit: "C",
  displayUnit: "C",
  low: 9,
  high: 26,
  start: 1,
  end: 12,
  slope: "standard",
  cw: 1,
  hw: 1,
  years: "2006-2025",
};
const YEAR_FILES = {
  "2006-2025": ["utci-monthly-1c.zbin"],
  "2021-2025": ["utci-2021-2025.zbin"],
  "2016-2025": ["utci-2016-2020.zbin", "utci-2021-2025.zbin"],
  "2016-2020": ["utci-2016-2020.zbin"],
  "2011-2015": ["utci-2011-2015.zbin"],
  "2006-2010": ["utci-2006-2010.zbin"],
  "2006-2015": ["utci-2006-2010.zbin", "utci-2011-2015.zbin"],
};
// Presets describe a physical band. Display units never select a different one.
const PRESETS = {
  standard: DEFAULTS,
  li13: { ...DEFAULTS, low: 13, slope: "steep" },
  warm: { ...DEFAULTS, low: 13, high: 29.5 },
  cool: { ...DEFAULTS, low: 7, high: 23 },
  winter: { ...DEFAULTS, low: 15, high: 28, slope: "steep", cw: 1.5, start: 12, end: 2 },
};
const YEAR_OPTIONS = [
  ["2006-2025", "custom.yearsAll"],
  ["2021-2025", "custom.yearsRecent5"],
  ["2016-2025", "custom.yearsRecent10"],
  ["2016-2020", "custom.years2016"],
  ["2011-2015", "custom.years2011"],
  ["2006-2010", "custom.years2006"],
  ["2006-2015", "custom.yearsEarly10"],
];
const C_BOUNDS = { minL: 6, maxL: 22, minH: 18, maxH: 30, gap: 3, step: 0.5 };
const F_BOUNDS = { minL: 43, maxL: 72, minH: 64, maxH: 86, gap: 5, step: 1 };
const cToF = c => c * 9 / 5 + 32;
// Convert decimal Fahrenheit tenths exactly at the published preset boundaries.
const fToC = f => (f * 10 - 320) / 18;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const monthFmt = new Intl.DateTimeFormat(locale, { month: "short", timeZone: "UTC" });
const longMonthFmt = new Intl.DateTimeFormat(locale, { month: "long", timeZone: "UTC" });
const monthShort = m => monthFmt.format(Date.UTC(2000, m - 1, 15));
const monthLong = m => longMonthFmt.format(Date.UTC(2000, m - 1, 15));

const state = {
  rows: [],
  filteredRows: [],
  baseCities: [],
  countries: new Map(),
  page: 1,
  histFiles: new Map(),
  activeHists: null,
  activeYears: null,
  ready: false,
  outdoor: false,
  envMask: 5,
  duration: 0,
  thermalBand: null,
  outingBand: null,
  rounded: false,
  dragTimer: 0,
  loadSeq: 0,
  poolCache: new Map(),
  params: { ...DEFAULTS },
  activeThumb: "high",
  shareTimer: 0,
  rafId: 0,
  urlTimer: 0,
  graphicTimer: 0,
  mobileExpanded: false,
};

function add(parent, tag, text, cls) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  parent.append(node);
  return node;
}

function coldPenalty(utci, lower, slope) {
  const d = lower - utci;
  if (d <= 0) return 0;
  if (slope === "steep") {
    const span = lower + 27;
    if (span <= 0) return 0;
    const s1 = span * 13 / 40;
    const s2 = s1;
    const s3 = span * 14 / 40;
    if (d <= s1) return d / s1;
    if (d <= s1 + s2) return 1 + (d - s1) / s2;
    if (d <= span) return 2 + (d - s1 - s2) / s3;
    return 3 + (-27 - utci) / 13;
  }
  const span = lower + 40;
  if (span <= 0) return 0;
  const s1 = span * 22 / 49;
  const s2 = span * 14 / 49;
  const s3 = span * 13 / 49;
  if (d <= s1) return d / s1;
  if (d <= s1 + s2) return 1 + (d - s1) / s2;
  if (d <= span) return 2 + (d - s1 - s2) / s3;
  return 3 + (-40 - utci) / 13;
}

function heatPenalty(utci, upper) {
  const d = utci - upper;
  if (d <= 0) return 0;
  const span = 46 - upper;
  if (span <= 0) return 0;
  const s1 = span * 0.3;
  const s2 = span * 0.3;
  const s3 = span * 0.4;
  if (d <= s1) return d / s1;
  if (d <= s1 + s2) return 1 + (d - s1) / s2;
  if (d <= span) return 2 + (d - s1 - s2) / s3;
  return 3 + (utci - 46) / 8;
}

async function loadBinaryFile(filename) {
  if (typeof DecompressionStream !== "function") {
    throw new Error(tr("custom.unsupportedBrowser"));
  }
  const response = await fetch(asset("site/custom-data/v1.5.1/" + filename));
  if (!response.ok) throw new Error("Failed to fetch UTCI histogram binary");
  const stream = response.body.pipeThrough(new DecompressionStream("gzip"));
  const buffer = await new Response(stream).arrayBuffer();
  const view = new DataView(buffer);
  const magic = String.fromCharCode(view.getUint8(0), view.getUint8(1), view.getUint8(2), view.getUint8(3));
  if (magic !== "UTCH") throw new Error("Invalid UTCH header");
  const version = view.getUint16(4, true);
  if (version !== 1) throw new Error("Unsupported UTCH version " + version);
  const nCities = view.getUint16(6, true);
  const minBinC = view.getInt16(8, true);
  const nBins = view.getUint16(10, true);
  const nMonths = view.getUint16(12, true);
  const flags = view.getUint16(14, true);
  if (nMonths !== 12 || flags !== 0) throw new Error("Unexpected binary layout");

  let off = 16;
  const cityIds = new Uint32Array(nCities);
  for (let i = 0; i < nCities; i++) {
    cityIds[i] = view.getUint32(off, true);
    off += 4;
  }

  const totalCells = nCities * nMonths;
  const binScale = new Float32Array(totalCells);
  const startBin = new Uint8Array(totalCells);
  const binCount = new Uint8Array(totalCells);
  const dataPtr = new Uint32Array(totalCells);

  let totalBins = 0;
  for (let i = 0; i < totalCells; i++) {
    binScale[i] = view.getFloat32(off + 4, true);
    startBin[i] = view.getUint8(off + 8);
    binCount[i] = view.getUint8(off + 9);
    dataPtr[i] = totalBins;
    totalBins += binCount[i];
    off += 12;
  }

  const weightsU16 = new Uint16Array(totalBins);
  for (let i = 0; i < totalBins; i++) {
    weightsU16[i] = view.getUint16(off, true);
    off += 2;
  }
  if (buffer.byteLength !== off + totalBins) throw new Error("Corrupt UTCH payload size");
  const offsetsU8 = new Uint8Array(buffer, off, totalBins);

  const cityById = new Map(state.baseCities.map(c => [Number(c.city_id), c]));
  const cityOrder = new Array(nCities);
  for (let i = 0; i < nCities; i++) {
    const entry = cityById.get(cityIds[i]);
    if (!entry) throw new Error("Missing city metadata for ID " + cityIds[i]);
    cityOrder[i] = entry;
  }

  return {
    nCities,
    minBinC,
    nBins,
    nMonths,
    cityIds,
    cityOrder,
    binScale,
    startBin,
    binCount,
    dataPtr,
    weightsU16,
    offsetsU8,
  };
}

async function ensureYearsLoaded(yearsKey, seq) {
  const files = YEAR_FILES[yearsKey] || YEAR_FILES["2006-2025"];
  const promises = files.map(f => {
    if (!state.histFiles.has(f)) {
      state.histFiles.set(f, loadBinaryFile(f).catch(err => {
        state.histFiles.delete(f);
        throw err;
      }));
    }
    return state.histFiles.get(f);
  });
  const hists = await Promise.all(promises);
  if (seq !== state.loadSeq) return false;
  state.activeHists = hists;
  state.activeYears = yearsKey;
  return true;
}

function getPooled(yearsKey, startM, endM) {
  const key = yearsKey + ":" + startM + "-" + endM;
  if (state.poolCache.has(key)) {
    const hit = state.poolCache.get(key);
    state.poolCache.delete(key);
    state.poolCache.set(key, hit);
    return hit;
  }
  const hists = state.activeHists;
  const nCities = hists[0].nCities;
  let globalMin = hists[0].minBinC;
  let globalMax = hists[0].minBinC + hists[0].nBins;
  for (let i = 1; i < hists.length; i++) {
    globalMin = Math.min(globalMin, hists[i].minBinC);
    globalMax = Math.max(globalMax, hists[i].minBinC + hists[i].nBins);
  }
  const totalBins = globalMax - globalMin;

  const span = (endM - startM + 12) % 12;
  const selMonths = [];
  for (let m = 0; m < 12; m++) {
    if (((m + 1) - startM + 12) % 12 <= span) selMonths.push(m);
  }

  const pooledW = new Float64Array(nCities * totalBins);
  const pooledUSum = new Float64Array(nCities * totalBins);
  const cityLo = new Uint16Array(nCities);
  const cityHi = new Uint16Array(nCities);

  for (let c = 0; c < nCities; c++) {
    const base = c * totalBins;
    let lo = totalBins;
    let hi = 0;
    for (let hiIdx = 0; hiIdx < hists.length; hiIdx++) {
      const h = hists[hiIdx];
      const bOffset = h.minBinC - globalMin;
      const { binScale, startBin, binCount, dataPtr, weightsU16, offsetsU8 } = h;
      for (let mi = 0; mi < selMonths.length; mi++) {
        const idx = c * 12 + selMonths[mi];
        const scale = binScale[idx];
        const cnt = binCount[idx];
        if (!cnt || !scale) continue;
        const sb = startBin[idx];
        const ptr = dataPtr[idx];
        for (let k = 0; k < cnt; k++) {
          const w = weightsU16[ptr + k] * scale;
          if (w <= 0) continue;
          const b = bOffset + sb + k;
          const u = h.minBinC + sb + k + offsetsU8[ptr + k] / 255;
          pooledW[base + b] += w;
          pooledUSum[base + b] += w * u;
          if (b < lo) lo = b;
          if (b > hi) hi = b;
        }
      }
    }
    cityLo[c] = lo;
    cityHi[c] = hi;
  }

  const pooled = { minBinC: globalMin, totalBins, pooledW, pooledUSum, cityLo, cityHi };
  if (state.poolCache.size >= 12) {
    state.poolCache.delete(state.poolCache.keys().next().value);
  }
  state.poolCache.set(key, pooled);
  return pooled;
}

function bandBoundsC(p = state.params) {
  return p.unit === "F"
    ? { loC: fToC(p.low), hiC: fToC(p.high) }
    : { loC: p.low, hiC: p.high };
}

function savedBand() {
  const {unit, low, high} = state.params;
  return {unit, low, high};
}

// Keep custom links and thermal settings intact. Outing thresholds have a
// half-degree grid in Celsius, even when the readout is in Fahrenheit.
function setOutingBand(source) {
  const {loC, hiC} = bandBoundsC(source);
  const high = clamp(Math.round(hiC*2)/2, C_BOUNDS.minH, C_BOUNDS.maxH);
  const low = clamp(Math.round(loC*2)/2, C_BOUNDS.minL, Math.min(high-3, C_BOUNDS.maxL));
  state.rounded = low !== loC || high !== hiC;
  Object.assign(state.params, {unit:"C", low, high});
}

function switchCustomMode(outdoor) {
  if (outdoor) {
    state.thermalBand = savedBand();
    const {loC, hiC} = bandBoundsC();
    setOutingBand(state.outingBand || (loC === 9 && hiC === 26 ? PRESETS.li13 : state.params));
  } else {
    state.outingBand = savedBand();
    Object.assign(state.params, state.thermalBand);
  }
  state.outdoor = outdoor;
  onParamsChanged();
}

function bandBoundsF(p = state.params) {
  return p.unit === "F"
    ? { loF: p.low, hiF: p.high }
    : { loF: cToF(p.low), hiF: cToF(p.high) };
}

// Keep short decimal limits from shared links. Round repeating unit conversions for display only.
function bandDigits(value) {
  return [0, 1, 2, 3].find(digits => Number(value.toFixed(digits)) === value);
}

function fmtBandNum(value) {
  return decimal(value, bandDigits(value) ?? 1);
}

function setBandSlider(input, value, bounds) {
  input.min = String(bounds.minL);
  input.max = String(bounds.maxH);
  const digits = bandDigits(value);
  input.step = Number.isInteger(value / bounds.step) ? String(bounds.step)
    : digits === undefined ? "any" : String(10 ** -digits);
  input.value = String(value);
}

function bandDisplayLabel(p = state.params) {
  const { loC, hiC } = bandBoundsC(p);
  if (p.displayUnit === "F") {
    const { loF, hiF } = bandBoundsF(p);
    return `${fmtBandNum(loF)}–${fmtBandNum(hiF)} °F UTCI (${decimal(loC, 1)}–${decimal(hiC, 1)} °C)`;
  }
  return `${fmtBandNum(loC)}–${fmtBandNum(hiC)} °C UTCI`;
}

function periodText(startM, endM) {
  if (startM === 1 && endM === 12) return tr("custom.allMonths");
  if (startM === endM) return monthLong(startM);
  return `${monthShort(startM)}–${monthShort(endM)}`;
}

function isDefaultParams(p = state.params) {
  const { loC, hiC } = bandBoundsC(p);
  return loC === 9 && hiC === 26 && p.start === 1 && p.end === 12 &&
    p.slope === "standard" && p.cw === 1 && p.hw === 1 && p.years === "2006-2025";
}

function applyBaselineRows() {
  const bandLabel = bandDisplayLabel();
  const scored = state.baseCities.map(r => ({
    ...r,
    rank: r.origRank,
    rankDelta: 0,
    target_low_c: "9",
    target_high_c: "26",
    target_band_label: bandLabel,
    band_slug: "9-26C",
    start_month: 1,
    end_month: 12,
    cold_weight: 1,
    heat_weight: 1,
    cold_slope: "standard",
    years: "2006-2025",
  }));
  rankingGraphic.markTies(scored);
  state.rows = scored;
}

function isAnnual13(p = state.params) {
  const { loC, hiC } = bandBoundsC(p);
  return loC === 13 && hiC === 26 && p.years === DEFAULTS.years &&
    p.cw === 1 && p.hw === 1 && p.start === 1 && p.end === 12;
}

// The published and gentler 13°C curves are optional. Share a pending
// request during quick switches, and allow a failed download to be retried.
let annual13, annual13Request;
function loadAnnual13() {
  annual13Request ??= fetch(asset(document.documentElement.dataset.annual13))
    .then(response => {
      if (!response.ok) throw new Error("Unable to load 13°C data");
      return response.json();
    }).then(data => {
      if (!state.baseCities.every(({city_id:id}) => data.steep?.[id]?.length === 6 &&
          data.standard?.[id]?.length === 5 && data.steep[id].every(Number.isFinite) &&
          data.standard[id].every(Number.isFinite))) throw new Error("Incomplete 13°C data");
      annual13 = data;
    }).catch(error => {
      annual13Request = null;
      throw error;
    });
  return annual13Request;
}

function computeCustomRanking() {
  if (isDefaultParams()) {
    applyBaselineRows();
    return;
  }
  if (isAnnual13()) {
    const {slope} = state.params;
    const bandLabel = bandDisplayLabel();
    const rows = state.baseCities.map(city => {
      const data = annual13[slope][city.city_id];
      const published = slope === "steep";
      const [cold, heat, coldHours, neutralHours, hotHours] = published ? data.slice(1) : data;
      const score = published ? data[0] : Math.max(0, 100-cold-heat);
      return {...city, score, comfort_score:score,
        cold_loss:published ? cold * 100 / 16425 : cold,
        heat_loss:published ? heat * 100 / 16425 : heat,
        cold_fraction:coldHours, neutral_fraction:neutralHours, heat_fraction:hotHours,
        target_low_c:"13", target_high_c:"26", target_band_label:bandLabel,
        band_slug:`13-26C-${slope}`, cold_slope:slope};
    });
    return rankCustomRows(rows);
  }
  if (state.activeYears !== state.params.years) throw new Error("Wrong histogram period");
  const { nCities, cityOrder } = state.activeHists[0];
  const { unit, low, high, start, end, slope, cw, hw, years } = state.params;
  const { loC, hiC } = bandBoundsC();
  const { minBinC, totalBins, pooledW, pooledUSum, cityLo, cityHi } = getPooled(years, start, end);
  const bandLabel = bandDisplayLabel();
  const loLabel = unit === "F" ? decimal(loC, 1) : fmtBandNum(low);
  const hiLabel = unit === "F" ? decimal(hiC, 1) : fmtBandNum(high);
  const bandSlug = `${years !== "2006-2025" ? years + "-" : ""}${low}-${high}${unit}-${slope}${cw !== 1 || hw !== 1 ? `-w${cw}-${hw}` : ""}`;

  const scored = new Array(nCities);
  for (let c = 0; c < nCities; c++) {
    const base = c * totalBins;
    const loB = cityLo[c];
    const hiB = cityHi[c];
    let wSum = 0;
    let coldH = 0;
    let comfortH = 0;
    let hotH = 0;
    let coldPen = 0;
    let heatPen = 0;

    for (let b = loB; b <= hiB; b++) {
      const w = pooledW[base + b];
      if (w <= 0) continue;
      wSum += w;
      const a = minBinC + b;
      const bHi = a + 1;
      const u = pooledUSum[base + b] / w;

      if (a >= loC && bHi <= hiC) {
        comfortH += w;
      } else if (bHi <= loC) {
        coldH += w;
        coldPen += w * coldPenalty(u, loC, slope);
      } else if (a >= hiC) {
        hotH += w;
        heatPen += w * heatPenalty(u, hiC);
      } else {
        if (loC > a) {
          const fc = Math.min(bHi, loC) - a;
          const midC = 0.5 * (a + Math.min(bHi, loC));
          coldH += w * fc;
          coldPen += w * fc * coldPenalty(midC, loC, slope);
        }
        const c0 = Math.max(a, loC);
        const c1 = Math.min(bHi, hiC);
        if (c1 > c0) comfortH += w * (c1 - c0);
        if (hiC < bHi) {
          const fh = bHi - Math.max(a, hiC);
          const midH = 0.5 * (Math.max(a, hiC) + bHi);
          hotH += w * fh;
          heatPen += w * fh * heatPenalty(midH, hiC);
        }
      }
    }

    const denom = 3 * wSum;
    const coldLoss = denom ? 100 * cw * coldPen / denom : 0;
    const heatLoss = denom ? 100 * hw * heatPen / denom : 0;
    const score = denom ? Math.max(0, 100 - coldLoss - heatLoss) : 0;
    const baseCity = cityOrder[c];

    scored[c] = {
      ...baseCity,
      score,
      comfort_score: score,
      cold_loss: coldLoss,
      heat_loss: heatLoss,
      cold_fraction: wSum ? coldH / wSum : 0,
      neutral_fraction: wSum ? comfortH / wSum : 0,
      heat_fraction: wSum ? hotH / wSum : 0,
      target_low_c: loLabel,
      target_high_c: hiLabel,
      target_band_label: bandLabel,
      band_slug: bandSlug,
      start_month: start,
      end_month: end,
      cold_weight: cw,
      heat_weight: hw,
      cold_slope: slope,
      years,
    };
  }

  rankCustomRows(scored);
}

function rankCustomRows(scored) {
  scored.sort((a, b) => b.score - a.score || Number(a.city_id) - Number(b.city_id));
  const countryStats = new Map();
  for (let i = 0; i < scored.length; i++) {
    const r = scored[i];
    r.rank = i > 0 && r.score === scored[i - 1].score ? scored[i - 1].rank : i + 1;
    if (!r.environment) r.rankDelta = r.origRank - r.rank;
    let cg = countryStats.get(r.iso3);
    if (!cg) {
      cg = { count: 0, rank: 1, lastScore: NaN };
      countryStats.set(r.iso3, cg);
    }
    cg.count++;
    if (cg.lastScore !== r.score) {
      cg.rank = cg.count;
      cg.lastScore = r.score;
    }
    r.localRank = cg.rank;
  }
  if (state.outdoor) {
    for (const row of scored) {
      row.worldCount = scored.length;
      row.localCount = countryStats.get(row.iso3).count;
    }
  }

  rankingGraphic.markTies(scored);
  state.rows = scored;
}

function numParam(qs, key, fallback) {
  const raw = qs.get(key);
  if (raw === null || !raw.trim()) return fallback;
  const n = Number(raw);
  return Number.isFinite(n) ? n : fallback;
}

function sanitizeParams(raw) {
  const unit = raw.unit === "F" ? "F" : "C";
  const displayUnit = ["C", "F"].includes(raw.displayUnit) ? raw.displayUnit : unit;
  const b = unit === "F" ? F_BOUNDS : C_BOUNDS;
  let low = Number(raw.low);
  let high = Number(raw.high);
  if (!Number.isFinite(low)) low = unit === "F" ? cToF(DEFAULTS.low) : DEFAULTS.low;
  if (!Number.isFinite(high)) high = unit === "F" ? cToF(DEFAULTS.high) : DEFAULTS.high;
  // Keep the exact requested limits, including decimals in a shared link.
  low = clamp(low, b.minL, b.maxL);
  high = clamp(high, b.minH, b.maxH);
  if (high - low < b.gap) {
    if (high - b.gap >= b.minL) low = high - b.gap;
    else high = low + b.gap;
  }
  const startN = Number(raw.start);
  const endN = Number(raw.end);
  const start = Number.isInteger(startN) && startN >= 1 && startN <= 12 ? startN : 1;
  const end = Number.isInteger(endN) && endN >= 1 && endN <= 12 ? endN : 12;
  const slope = raw.slope === "steep" ? "steep" : "standard";
  const snapW = v => {
    const n = Number(v);
    return Number.isFinite(n) ? clamp(Math.round(n * 4) / 4, 0.5, 2) : 1;
  };
  const years = Object.hasOwn(YEAR_FILES, raw.years) ? raw.years : DEFAULTS.years;
  return { unit, displayUnit, low, high, start, end, slope, cw: snapW(raw.cw), hw: snapW(raw.hw), years };
}

function loadLocation() {
  const qs = new URLSearchParams(location.search);
  state.outdoor = /^[0-7]$/.test(qs.get("environment") ?? "");
  state.envMask = state.outdoor ? Number(qs.get("environment")) : 5;
  state.duration = state.outdoor && /^[234]$/.test(qs.get("duration") ?? "") ? Number(qs.get("duration")) : 0;
  state.thermalBand = state.outingBand = null;
  const code = qs.get("country") || "";
  byId("country").value = state.countries.has(code) ? code : "";
  byId("search").value = qs.get("q") || "";
  state.page = Math.max(1, parseInt(qs.get("page"), 10) || 1);
  const unit = qs.get("unit") === "F" ? "F" : "C";
  state.params = sanitizeParams({
    unit, displayUnit: qs.get("display"),
    low: numParam(qs, "low", NaN),
    high: numParam(qs, "high", NaN),
    start: numParam(qs, "start", 1),
    end: numParam(qs, "end", 12),
    slope: qs.get("slope") ?? "standard",
    cw: numParam(qs, "cw", 1),
    hw: numParam(qs, "hw", 1),
    years: qs.get("years") ?? DEFAULTS.years,
  });
  if (state.outdoor) {
    state.thermalBand = savedBand();
    setOutingBand(qs.has("low") || qs.has("high") ? state.params : PRESETS.li13);
  } else if (qs.has("low") || qs.has("high")) {
    state.outingBand = savedBand();
  }
}

function saveLocation(immediate = false) {
  clearTimeout(state.urlTimer);
  const commit = () => {
    const url = new URL(location.href);
    const p = state.params;
    const entries = [
      ["environment", state.outdoor ? String(state.envMask) : ""],
      ["duration", state.outdoor && state.duration ? String(state.duration) : ""],
      ["unit", p.unit !== DEFAULTS.unit ? p.unit : ""],
      ["display", p.displayUnit !== p.unit ? p.displayUnit : ""],
      ["low", (p.unit !== "C" || p.low !== (state.outdoor ? 13 : DEFAULTS.low) || (state.outdoor && p.high !== 26)) ? String(p.low) : ""],
      ["high", (p.unit !== "C" || p.high !== DEFAULTS.high) ? String(p.high) : ""],
      ["start", p.start !== DEFAULTS.start || p.end !== DEFAULTS.end ? String(p.start) : ""],
      ["end", p.start !== DEFAULTS.start || p.end !== DEFAULTS.end ? String(p.end) : ""],
      ["slope", p.slope !== DEFAULTS.slope ? p.slope : ""],
      ["cw", p.cw !== DEFAULTS.cw ? String(p.cw) : ""],
      ["hw", p.hw !== DEFAULTS.hw ? String(p.hw) : ""],
      ["years", p.years !== DEFAULTS.years ? p.years : ""],
      ["country", byId("country").value],
      ["q", byId("search").value.trim()],
      ["page", state.page > 1 ? String(state.page) : ""],
    ];
    for (const [key, value] of entries) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    saveState(url);
  };
  if (immediate) commit();
  else state.urlTimer = setTimeout(commit, 180);
}

function drawHistogram() {
  const holder = byId("bins");
  holder.replaceChildren();
  const counts = Array(10).fill(0);
  for (const r of state.rows) counts[Math.min(9, Math.floor(r.score / 10))]++;
  const max = Math.max(1, ...counts);
  const note = byId("bin-note");
  const reset = () => { note.textContent = tr("bins"); };
  for (let i = counts.length - 1; i >= 0; i--) {
    const count = counts[i];
    if (count === 0) continue;
    const low = i * 10;
    const high = low + 10;
    const label = i === 9 ? tr("lastBin") : tr("bin", { lo: low, hi: high });
    const message = label + " · " + trCount("counts", count);
    const bar = add(holder, "button", undefined, "bin");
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

// Country counts describe the eligible population before free-text filtering.
function updateCountryCounts() {
  const partial = state.rows.length !== state.baseCities.length;
  if (!partial && !state.partialCounts) return;
  const counts = new Map();
  if (partial) for (const row of state.rows) counts.set(row.iso3, row.localCount);
  for (const option of byId("country").options) {
    const g = state.countries.get(option.value);
    if (!g) continue;
    const n = partial ? counts.get(option.value) || 0 : g.count;
    const label = `${g.name} (${n === g.count ? n : n + "/" + g.count})`;
    if (option.text !== label) option.text = label;
  }
  state.partialCounts = partial;
}

function drawTable(anchorCity, deferUrl = false, deferGraphic = false) {
  byId("reset").hidden = !byId("country").value && !byId("search").value;
  if (!state.ready) {saveLocation(!deferUrl); return;}
  const code = byId("country").value;
  const query = byId("search").value;
  const matches = state.rows.filter(r => (!code || r.iso3 === code) && matchesSearch(r.searchText, query));
  state.filteredRows = matches;
  const total = matches.length;
  updateGuideCity(total === 1 ? matches[0].city_id :
    anchorCity && matches.some(row => String(row.city_id) === anchorCity) ? anchorCity : null);
  const filtered = byId("custom-filtered-csv");
  filtered.hidden = !code && !query.trim();
  filtered.disabled = !total;
  filtered.textContent = tr("custom.filteredCSV", {n:total});
  byId("custom-csv").textContent = tr(state.outdoor ? "custom.outdoorCSV" : "custom.thermalCSV", {n:state.rows.length});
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
      add(name, "small", [provinceName(r), r.climate_area !== r.city ? tr("seat", { name: areaName(r) }) : ""].filter(Boolean).join(" · "));
    }
    const mobile = add(name, "small", countryName(r), "mobile-country");
    mobile.style.display = "none";
    add(row, "td", countryName(r), "place countryname");
    const score = add(add(row, "td", undefined, "number"), "span", undefined, "score");
    const track = add(score, "span", undefined, "track");
    track.setAttribute("aria-hidden", "true");
    add(track, "i").style.width = r.score + "%";
    add(score, "b", rankingGraphic.formatScore(r.score));
    if (r.environment) {
      for (const field of outdoorFields) add(row, "td", outdoorValue(r.environment, field), "number");
    } else {
      add(row, "td", percent(r.neutral_fraction), "number");
    }
  }
  byId("summary").textContent = total
    ? trCount("match", total) + " · " + (code ? state.countries.get(code).name : tr("worldwide"))
    : tr("empty");
  byId("page-label").textContent = total ? tr("page", { n: state.page, total: pages }) : "";

  const groupSize = visible[0]?.localCount ?? state.countries.get(code)?.count;
  clearTimeout(state.graphicTimer);
  if (deferGraphic && byId("ranking-graphic")?.open) {
    state.graphicTimer = setTimeout(() => rankingGraphic.refresh(visible, offset, total, groupSize), 150);
  } else {
    rankingGraphic.refresh(visible, offset, total, groupSize);
  }

  explorerUI.present(visible, state.outdoor ? outdoorComposition : undefined);
  if (!state.outdoor && !isDefaultParams() && !(isAnnual13() && state.params.slope === "steep")) {
    add(byId("summary"), "span", " · " + tr("custom.estimate"));
  }
  const rankingsSection = byId("rankings");
  rankingsSection.classList.toggle("is-default-band", !state.outdoor && isDefaultParams());
  if (state.outdoor && state.rows.length !== state.baseCities.length) {
    add(byId("summary"), "span", tr("custom.envCount", {n:state.rows.length, total:state.baseCities.length}));
  }

  for (let i = 0; i < visible.length; i++) {
    const r = visible[i];
    if (r.rankDelta === undefined) continue;
    const cell = body.rows[i].querySelector('td[data-field="world"]');
    if (!cell) continue;
    const d = r.rankDelta;
    const cls = d > 0 ? "is-up" : d < 0 ? "is-down" : "is-flat";
    const text = d > 0 ? `▲${d}` : d < 0 ? `▼${-d}` : "—";
    const tip = d === 0
      ? tr("custom.deltaSame", { orig: r.origRank })
      : tr("custom.deltaVsOrig", { delta: (d > 0 ? "+" : "−") + Math.abs(d), orig: r.origRank });
    const badge = add(cell, "span", text, `rank-delta ${cls}`);
    badge.title = tip;
    badge.setAttribute("aria-label", tip);
  }

  byId("prev").disabled = state.page <= 1;
  byId("next").disabled = state.page >= pages;
  saveLocation(!deferUrl);
}

function activePresetId() {
  const p = state.params;
  const { loC, hiC } = bandBoundsC(p);
  for (const [id, preset] of Object.entries(PRESETS)) {
    if (loC === preset.low && hiC === preset.high &&
        ["start", "end", "cw", "hw", "slope"].every(key => p[key] === preset[key])) return id;
  }
  return "";
}

function buildControls() {
  const worldTh = document.querySelector('.ranking-table th[data-field="world"]');
  if (worldTh && !worldTh.querySelector(".delta-key")) {
    add(worldTh, "small", tr("custom.deltaKey"), "delta-key");
  }

  const root = byId("custom-controls");
  root.replaceChildren();

  // One set of results, with only the settings that affect the selected score.
  const title = byId("rank-title");
  title.classList.add("sr");
  const modes = document.createElement("div");
  title.after(modes);
  modes.className = "custom-modes";
  modes.setAttribute("role", "group");
  modes.setAttribute("aria-label", tr("custom.mode"));
  const modeButtons = ["thermal", "outdoor"].map(name => {
    const button = add(modes, "button");
    button.type = "button";
    button.dataset.customMode = name;
    button.setAttribute("aria-controls", "custom-controls rows");
    add(button, "span", tr("custom." + name + "Mode"));
    add(button, "small", tr("custom." + name + "Hint"));
    button.onclick = () => {
      const outdoor = name === "outdoor";
      if (state.outdoor === outdoor) return;
      switchCustomMode(outdoor);
    };
    return button;
  });
  const table = document.querySelector("#rankings .ranking-table");
  const band = table.querySelector('th[data-field="band"]');
  const exposure = table.querySelector('th[data-field="exposure"]');
  const thermalHeader = [...exposure.childNodes];
  const guide = document.querySelector("#method .links a");
  const thermalLink = guide.href;
  const explanations = [...document.querySelectorAll("#method article")].slice(0, 2)
    .flatMap(article => [article.querySelector("h3"), article.querySelector("p")]);
  const thermalText = explanations.map(item => item.textContent);
  const outdoorText = ["envQuestion", "envExample", "envChanges", "envFormula"].map(key => tr("custom." + key));
  const envHeader = document.createElement("div");
  envHeader.className = "env-impacts";
  const extra = outdoorFields.map(key => {
    const text = tr("custom." + key);
    add(envHeader, "span", text);
    const th = document.createElement("th");
    th.scope = "col";
    th.className = "number";
    th.dataset.field = key;
    th.textContent = text;
    exposure.before(th);
    return th;
  });
  let renderedMode;

  const top = add(root, "div", undefined, "custom-top");
  const presets = add(top, "div", undefined, "custom-presets");
  presets.setAttribute("role", "group");
  presets.setAttribute("aria-label", tr("custom.presets"));
  add(presets, "span", tr("custom.reference"), "custom-group-label");
  const presetDefs = [
    ["standard", "custom.presetStandard", "custom.presetStandardF"],
    ["li13", "custom.presetLi13", "custom.presetLi13F"],
    ["warm", "custom.presetWarm", "custom.presetWarmF"],
    ["cool", "custom.presetCool", "custom.presetCoolF"],
    ["winter", "custom.presetWinter", "custom.presetWinterF"],
  ];
  const presetButtons = new Map();
  // Narrow screens use one native picker in place of five wrapped buttons.
  const presetPicker = add(top, "select", undefined, "custom-preset-picker");
  presetPicker.setAttribute("aria-label", tr("custom.presets"));
  const modified = new Option(tr("custom.modified"), "");
  modified.disabled = true;
  presetPicker.add(modified);
  const bases = add(presetPicker, "optgroup");
  bases.label = tr("custom.reference");
  const preferences = add(presetPicker, "optgroup");
  preferences.label = tr("custom.examples");
  presetPicker.onchange = () => applyPreset(presetPicker.value);
  for (const [id, msgC, msgF] of presetDefs) {
    if (id === "warm") add(presets, "span", tr("custom.examples"), "custom-group-label preference-label");
    const btn = add(presets, "button", tr(msgC));
    btn.type = "button";
    btn.dataset.preset = id;
    btn.onclick = () => applyPreset(id);
    const option = new Option(tr(msgC), id);
    (id === "standard" || id === "li13" ? bases : preferences).append(option);
    presetButtons.set(id, { btn, msgC, msgF, option });
  }

  const profiles = add(top, "div", undefined, "custom-presets outing-profiles");
  profiles.setAttribute("role", "group");
  profiles.setAttribute("aria-label", tr("custom.profile"));
  add(profiles, "span", tr("custom.profile"), "custom-group-label");
  const profileButtons = [5, 7].map(mask => {
    const button = add(profiles, "button", tr(mask === 5 ? "custom.travel" : "custom.move"));
    button.type = "button";
    button.dataset.outdoorProfile = String(mask);
    button.onclick = () => {
      state.envMask = mask;
      onParamsChanged();
    };
    return button;
  });
  const unitBox = add(top, "div", undefined, "custom-unit");
  unitBox.setAttribute("role", "group");
  unitBox.setAttribute("aria-label", tr("custom.unit"));
  const btnC = add(unitBox, "button", "°C");
  btnC.type = "button";
  btnC.dataset.unit = "C";
  const btnF = add(unitBox, "button", "°F");
  btnF.type = "button";
  btnF.dataset.unit = "F";

  const grid = add(root, "div", undefined, "custom-grid");
  const spectrum = add(grid, "div", undefined, "custom-spectrum");
  const specHead = add(spectrum, "div", undefined, "custom-spectrum-head");
  add(specHead, "span", tr("custom.comfortBand"));
  const bandSummary = add(specHead, "span", undefined, "custom-band-summary");
  const bandPrimary = add(bandSummary, "span", "", "custom-band-primary");
  const bandAlt = add(bandSummary, "span", "", "custom-band-alt");

  const trackWrap = add(spectrum, "div", undefined, "custom-dual-track");
  const bar = add(trackWrap, "div", undefined, "custom-band-bar");
  bar.setAttribute("aria-hidden", "true");
  const segCold = add(bar, "span", undefined, "cb-cold");
  const segBand = add(bar, "span", undefined, "cb-band");
  const segHot = add(bar, "span", undefined, "cb-hot");

  const lowInput = add(trackWrap, "input");
  lowInput.type = "range";
  lowInput.id = "custom-low";
  lowInput.setAttribute("aria-label", tr("custom.lowLimit"));

  const highInput = add(trackWrap, "input");
  highInput.type = "range";
  highInput.id = "custom-high";
  highInput.setAttribute("aria-label", tr("custom.highLimit"));

  const ticksEl = add(spectrum, "div", undefined, "custom-ticks");
  ticksEl.setAttribute("aria-hidden", "true");
  const tickSpans = Array.from({ length: 5 }, () => add(ticksEl, "span", ""));

  const barCaption = add(spectrum, "div", undefined, "custom-band-caption");
  const bandReadout = add(barCaption, "span", "");
  const durationLabel = add(spectrum, "label", tr("custom.duration"), "custom-years-row outing-duration");
  const duration = add(durationLabel, "select");
  duration.id = "custom-duration";
  duration.add(new Option(tr("custom.meanHours"), "0"));
  for (const n of [2, 3, 4]) duration.add(new Option(tr("custom.hours", {n}), String(n)));
  duration.onchange = () => {
    state.duration = Number(duration.value);
    onParamsChanged();
  };
  const rounding = add(spectrum, "small", tr("custom.rounded"), "outing-note");
  const environment = add(grid, "div", undefined, "environment-controls");
  environment.id = "custom-environment";
  const statusLine = add(environment, "div", undefined, "outing-summary");
  const current = add(statusLine, "strong");
  const reference = add(statusLine, "button", "", "custom-reset-btn");
  reference.type = "button";
  reference.id = "custom-reference";
  reference.onclick = () => {
    state.envMask = state.envMask & 2 ? 7 : 5;
    state.duration = 0;
    setOutingBand(PRESETS.li13);
    Object.assign(state.params, {start:1, end:12, years:DEFAULTS.years});
    onParamsChanged();
  };
  const choices = add(environment, "fieldset");
  add(choices, "legend", tr("custom.outdoorHint"), "sr");
  const checks = Object.entries(outdoorBits).map(([key, bit]) => {
    const label = add(choices, "label");
    const box = add(label, "input");
    box.type = "checkbox";
    box.value = String(bit);
    box.id = "custom-" + key;
    add(label, "span", tr("custom." + key));
    box.onchange = () => {
      state.envMask = box.checked ? state.envMask | bit : state.envMask & ~bit;
      onParamsChanged();
    };
    return box;
  });
  const formula = add(environment, "div", undefined, "outing-formula");
  const explain = add(environment, "details", undefined, "env-explain");
  add(explain, "summary", tr("custom.envMethod"));
  add(explain, "p", tr("custom.envBasis"));
  add(explain, "p", tr("custom.envFactors"));
  add(explain, "p", tr("custom.envFormula"));
  add(explain, "p", tr("custom.envEvidence"));
  const citations = add(explain, "p");
  add(citations, "a", tr("custom.studyRain")).href = "https://doi.org/10.3390/atmos13020282";
  citations.append(" · ");
  add(citations, "a", tr("custom.studyMethod")).href = "https://github.com/lisiqi1983/global-city-thermal-comfort/blob/main/OUTDOOR_METHODS.md";
  const statusEl = add(root, "span", "", "custom-status");
  statusEl.id = "custom-status";
  statusEl.setAttribute("role", "status");
  statusEl.setAttribute("aria-live", "polite");

  const mobileToggle = add(root, "button", tr("custom.mobileOptions"), "custom-mobile-toggle");
  grid.before(mobileToggle);
  spectrum.id = "custom-temperature";
  mobileToggle.setAttribute("aria-controls", "custom-temperature custom-dates custom-details");
  mobileToggle.type = "button";
  mobileToggle.setAttribute("aria-expanded", "false");
  mobileToggle.onclick = () => {
    state.mobileExpanded = !state.mobileExpanded;
    root.classList.toggle("mobile-expanded", state.mobileExpanded);
    mobileToggle.setAttribute("aria-expanded", String(state.mobileExpanded));
  };

  const monthsBox = add(grid, "div", undefined, "custom-months");
  monthsBox.id = "custom-dates";
  const yearsRow = add(monthsBox, "label", undefined, "custom-years-row");
  add(yearsRow, "span", tr("custom.years"));
  const yearsSel = add(yearsRow, "select");
  yearsSel.id = "custom-years";
  for (const [val, msgKey] of YEAR_OPTIONS) {
    yearsSel.add(new Option(tr(msgKey), val));
  }
  const mSelects = add(monthsBox, "div", undefined, "custom-month-selects");
  const startLabel = add(mSelects, "label", tr("custom.monthFrom"));
  const startSel = add(startLabel, "select");
  startSel.id = "custom-start";
  const endLabel = add(mSelects, "label", tr("custom.monthTo"));
  const endSel = add(endLabel, "select");
  endSel.id = "custom-end";
  for (let m = 1; m <= 12; m++) {
    startSel.add(new Option(monthLong(m), String(m)));
    endSel.add(new Option(monthLong(m), String(m)));
  }

  const monthStrip = add(monthsBox, "div", undefined, "custom-month-strip");
  monthStrip.setAttribute("aria-hidden", "true");
  const monthSegs = Array.from({ length: 12 }, (_, idx) => {
    const s = add(monthStrip, "span");
    s.title = monthShort(idx + 1);
    return s;
  });

  const quickM = add(monthsBox, "div", undefined, "custom-quick-months");
  quickM.setAttribute("role", "group");
  quickM.setAttribute("aria-label", tr("custom.monthsLabel"));
  const quickDefs = [
    [1, 12, "custom.allMonths"],
    [12, 2, "custom.quickWinter"],
    [3, 5, "custom.quickSpring"],
    [6, 8, "custom.quickSummer"],
    [9, 11, "custom.quickAutumn"],
  ];
  const quickButtons = [];
  for (const [s, e, msg] of quickDefs) {
    const btn = add(quickM, "button", tr(msg));
    btn.type = "button";
    btn.onclick = () => {
      state.params.start = s;
      state.params.end = e;
      onParamsChanged();
    };
    quickButtons.push([s, e, btn]);
  }

  const footer = add(root, "div", undefined, "custom-footer-row");
  footer.id = "custom-details";
  const adv = add(footer, "details", undefined, "custom-advanced");
  const advSummary = add(adv, "summary");
  add(advSummary, "span", tr("custom.advanced"));
  const advBadge = add(advSummary, "span", "", "custom-summary-note");
  const advGrid = add(adv, "div", undefined, "custom-advanced-grid");

  const slopeLbl = add(advGrid, "label", tr("custom.coldSlope"));
  const slopeSel = add(slopeLbl, "select");
  slopeSel.id = "custom-slope";
  slopeSel.add(new Option(tr("custom.slopeStandard"), "standard"));
  slopeSel.add(new Option(tr("custom.slopeSteep"), "steep"));

  const cwLbl = add(advGrid, "label");
  const cwHead = add(cwLbl, "span", undefined, "custom-slider-head");
  add(cwHead, "span", tr("custom.coldWeight"));
  const cwVal = add(cwHead, "span", "", "custom-val");
  const cwInput = add(cwLbl, "input");
  cwInput.type = "range";
  cwInput.id = "custom-cw";
  cwInput.min = "0.5";
  cwInput.max = "2";
  cwInput.step = "0.25";
  cwInput.setAttribute("aria-label", tr("custom.coldWeight"));

  const hwLbl = add(advGrid, "label");
  const hwHead = add(hwLbl, "span", undefined, "custom-slider-head");
  add(hwHead, "span", tr("custom.heatWeight"));
  const hwVal = add(hwHead, "span", "", "custom-val");
  const hwInput = add(hwLbl, "input");
  hwInput.type = "range";
  hwInput.id = "custom-hw";
  hwInput.min = "0.5";
  hwInput.max = "2";
  hwInput.step = "0.25";
  hwInput.setAttribute("aria-label", tr("custom.heatWeight"));

  const utciDetails = add(footer, "details", undefined, "custom-utci-details");
  add(utciDetails, "summary", tr("custom.utciToggle"));
  add(utciDetails, "p", tr("custom.utciNote"));
  const evidence = add(utciDetails, "p", tr("custom.thermalEvidence") + " ");
  add(evidence, "a", tr("custom.utciSource")).href = "https://utci.org/resources/utci_poster.pdf";
  add(utciDetails, "p", tr("custom.yearsNote"));

  const resetBtn = add(footer, "button", tr("custom.resetDefaults"), "custom-reset-btn");
  resetBtn.type = "button";
  resetBtn.id = "custom-reset";
  resetBtn.onclick = () => {
    const prevYears = state.params.years;
    state.params = { ...DEFAULTS, displayUnit: state.params.displayUnit };
    state.outingBand = null;
    if (prevYears !== DEFAULTS.years) {
      loadAndApplyYears(DEFAULTS.years);
    } else {
      onParamsChanged();
    }
  };

  const shareBtn = byId("custom-share");
  if (shareBtn) {
    shareBtn.onclick = async () => {
      saveLocation(true);
      let ok = false;
      try {
        await navigator.clipboard.writeText(location.href);
        ok = true;
      } catch {
        const box = document.createElement("textarea");
        box.value = location.href;
        box.style.cssText = "position:fixed;left:-9999px;top:0";
        document.body.append(box);
        box.select();
        ok = document.execCommand("copy");
        box.remove();
      }
      if (ok) {
        clearTimeout(state.shareTimer);
        shareBtn.textContent = tr("custom.copied");
        window.dispatchEvent(new CustomEvent("custom:share"));
        state.shareTimer = setTimeout(() => { shareBtn.textContent = tr("custom.shareLink"); }, 1800);
      }
    };
  }

  const csvBtn = byId("custom-csv");
  const filteredBtn = byId("custom-filtered-csv");
  csvBtn.onclick = () => downloadCustomCsv(false);
  filteredBtn.onclick = () => downloadCustomCsv(true);

  function syncUI() {
    const p = state.params;
    const outdoor = state.outdoor;
    if (renderedMode !== outdoor) {
      renderedMode = outdoor;
      modeButtons.forEach(btn => btn.setAttribute("aria-pressed", String((btn.dataset.customMode === "outdoor") === outdoor)));
      byId("rankings").classList.toggle("is-outdoor", outdoor);
      presets.hidden = presetPicker.hidden = footer.hidden = band.hidden = barCaption.hidden = outdoor;
      environment.hidden = profiles.hidden = durationLabel.hidden = !outdoor;
      mobileToggle.setAttribute("aria-controls", outdoor ? "custom-dates" : "custom-temperature custom-dates custom-details");
      if (outdoor) grid.prepend(monthsBox);
      else grid.append(monthsBox);
      extra.forEach(th => {th.hidden = !outdoor;});
      exposure.replaceChildren(...(outdoor ? [envHeader] : thermalHeader));
      title.textContent = table.caption.textContent = tr(outdoor ? "custom.outdoorTitle" : "custom.thermalTable");
      explanations.forEach((item, index) => {item.textContent = (outdoor ? outdoorText : thermalText)[index];});
      guide.href = outdoor ? "https://github.com/lisiqi1983/global-city-thermal-comfort/blob/main/OUTDOOR_METHODS.md" : thermalLink;
    }
    rounding.hidden = !outdoor || !state.rounded;
    if (outdoor) {
      const published = (state.envMask === 5 || state.envMask === 7) && p.low === 13 && p.high === 26 &&
        !state.duration && p.start === 1 && p.end === 12 && p.years === DEFAULTS.years;
      profileButtons.forEach(btn => btn.setAttribute("aria-pressed", String(Number(btn.dataset.outdoorProfile) === state.envMask)));
      duration.value = String(state.duration);
      current.textContent = tr(published ? "custom.reference" : "custom.personal");
      reference.hidden = published;
      reference.textContent = tr("custom.restore", {profile:tr(state.envMask & 2 ? "custom.move" : "custom.travel")});
      const air = state.envMask & 2, elevation = state.envMask & 4;
      const base = tr(state.envMask & 1 ? "custom.afterRain" : "custom.base");
      const blend = air ? tr("custom.blend", {base}) : base;
      formula.textContent = !elevation ? blend : air ? `(${blend}) × F²` : `${blend} × F`;
    }
    for (const box of checks) box.checked = Boolean(state.envMask & Number(box.value));
    // Native slider bounds stay in the units of the input, including old °F links.
    // Only the visible scale and accessible labels follow the display preference.
    const b = p.unit === "F" ? F_BOUNDS : C_BOUNDS;
    const showF = p.displayUnit === "F";
    btnC.setAttribute("aria-pressed", String(!showF));
    btnF.setAttribute("aria-pressed", String(showF));

    for (const { btn, msgC, msgF } of presetButtons.values()) {
      btn.textContent = tr(showF ? msgF : msgC);
    }

    setBandSlider(lowInput, p.low, b);
    setBandSlider(highInput, p.high, b);

    const lowZ = (state.activeThumb === "low" || p.low >= b.maxL - b.gap) ? "4" : "2";
    lowInput.style.zIndex = lowZ;
    highInput.style.zIndex = lowZ === "4" ? "2" : "4";

    const { loC, hiC } = bandBoundsC(p);
    const { loF, hiF } = bandBoundsF(p);
    const [lo, hi, altLo, altHi] = (showF ? [loF, hiF, loC, hiC] : [loC, hiC, loF, hiF]).map(fmtBandNum);
    const primary = "°" + p.displayUnit, alt = showF ? "°C" : "°F";
    bandPrimary.textContent = `${lo}–${hi} ${primary}`;
    bandAlt.textContent = `(${altLo}–${altHi} ${alt})`;
    lowInput.setAttribute("aria-valuetext", `${lo} ${primary} (${altLo} ${alt})`);
    highInput.setAttribute("aria-valuetext", `${hi} ${primary} (${altHi} ${alt})`);

    const totalSpan = b.maxH - b.minL;
    const leftPct = clamp((p.low - b.minL) / totalSpan * 100, 0, 100);
    const rightPct = clamp((b.maxH - p.high) / totalSpan * 100, 0, 100);
    const midPct = Math.max(2, 100 - leftPct - rightPct);
    segCold.style.flexGrow = String(leftPct);
    segBand.style.flexGrow = String(midPct);
    segHot.style.flexGrow = String(rightPct);

    tickSpans.forEach((el, i) => {
      const v = b.minL + totalSpan * i / (tickSpans.length - 1);
      const shown = p.unit === p.displayUnit ? v : showF ? cToF(v) : fToC(v);
      el.textContent = fmtBandNum(shown) + primary;
    });

    const pText = periodText(p.start, p.end);
    const periodDisplay = p.years !== "2006-2025" ? `${p.years.replace("-", "–")} · ${pText}` : pText;
    const extraParts = [];
    if (p.slope === "steep") extraParts.push(tr("custom.steepShort"));
    if (p.cw !== 1) extraParts.push(`${tr("custom.coldWeight")} ×${p.cw.toLocaleString(locale)}`);
    if (p.hw !== 1) extraParts.push(`${tr("custom.heatWeight")} ×${p.hw.toLocaleString(locale)}`);
    advBadge.textContent = extraParts.length ? `· ${extraParts.join(" · ")}` : "";
    bandReadout.textContent = tr("custom.bandReadout", { band: bandDisplayLabel(p), period: periodDisplay });
    const period = p.years.replace("-", "–") + " · " + pText;
    mobileToggle.replaceChildren();
    add(mobileToggle, "span", tr(outdoor ? "custom.dateOptions" : "custom.mobileOptions"));
    const thermalReference = isDefaultParams() || (isAnnual13() && p.slope === "steep");
    const category = tr(thermalReference ? "custom.reference" : "custom.personal");
    add(mobileToggle, "small", outdoor ? period : [category, bandPrimary.textContent, ...extraParts, period].join(" · "));
    const heroYears = byId("custom-hero-years");
    if (heroYears) heroYears.textContent = p.years.replace("-", "–");

    yearsSel.value = p.years;
    startSel.value = String(p.start);
    endSel.value = String(p.end);
    const mSpan = (p.end - p.start + 12) % 12;
    for (let m = 0; m < 12; m++) {
      monthSegs[m].classList.toggle("is-active", ((m + 1) - p.start + 12) % 12 <= mSpan);
    }
    for (const [s, e, btn] of quickButtons) {
      btn.setAttribute("aria-pressed", String(p.start === s && p.end === e));
    }

    slopeSel.value = p.slope;
    cwInput.value = String(p.cw);
    hwInput.value = String(p.hw);
    cwVal.textContent = `×${p.cw.toLocaleString(locale)}`;
    hwVal.textContent = `×${p.hw.toLocaleString(locale)}`;
    cwInput.setAttribute("aria-valuetext", `×${p.cw.toLocaleString(locale)}`);
    hwInput.setAttribute("aria-valuetext", `×${p.hw.toLocaleString(locale)}`);

    const activePreset = activePresetId();
    for (const [id, item] of presetButtons) {
      item.btn.setAttribute("aria-pressed", String(id === activePreset));
      if (item.option.text !== item.btn.textContent) item.option.text = item.btn.textContent;
    }
    modified.text = tr("custom.modified") + " · " + bandPrimary.textContent;
    presetPicker.value = activePreset;
    resetBtn.hidden = isDefaultParams(p);
    csvBtn.disabled = !state.ready;
    if (!state.ready) {
      csvBtn.textContent = tr("custom.downloadCsv");
      filteredBtn.hidden = filteredBtn.disabled = true;
    }
  }

  function applyPreset(id) {
    const { displayUnit, years } = state.params;
    state.params = { ...PRESETS[id], displayUnit, years };
    state.outingBand = savedBand();
    window.dispatchEvent(new CustomEvent("custom:preset", { detail: id }));
    onParamsChanged();
  }

  function loadAndApplyYears(yearsKey) {
    state.params.years = yearsKey;
    window.dispatchEvent(new CustomEvent("custom:years", { detail: yearsKey }));
    onParamsChanged();
  }

  yearsSel.onchange = () => loadAndApplyYears(yearsSel.value);

  function switchUnit(targetUnit) {
    if (state.params.displayUnit === targetUnit) return;
    state.params.displayUnit = targetUnit;
    syncUI();
    if (state.ready) {
      const label = state.outdoor ? outdoorBandLabel(state.params, state.duration) : bandDisplayLabel();
      for (const row of state.rows) row.target_band_label = label;
      drawTable();
    } else {
      saveLocation(true);
    }
  }

  btnC.onclick = () => switchUnit("C");
  btnF.onclick = () => switchUnit("F");

  lowInput.addEventListener("pointerdown", () => { state.activeThumb = "low"; });
  highInput.addEventListener("pointerdown", () => { state.activeThumb = "high"; });

  lowInput.oninput = () => {
    state.activeThumb = "low";
    const b = state.params.unit === "F" ? F_BOUNDS : C_BOUNDS;
    const clampedLow = clamp(Number(lowInput.value), b.minL, b.maxL);
    state.params.low = clampedLow;
    if (state.params.high - state.params.low < b.gap) {
      state.params.high = clamp(state.params.low + b.gap, b.minH, b.maxH);
      state.params.low = Math.min(state.params.low, state.params.high - b.gap);
    }
    state.params = sanitizeParams(state.params);
    lowInput.value = String(state.params.low);
    highInput.value = String(state.params.high);
    if (!state.outdoor) state.outingBand = savedBand();
    scheduleDragUpdate();
  };
  highInput.oninput = () => {
    state.activeThumb = "high";
    const b = state.params.unit === "F" ? F_BOUNDS : C_BOUNDS;
    const clampedHigh = clamp(Number(highInput.value), b.minH, b.maxH);
    state.params.high = clampedHigh;
    if (state.params.high - state.params.low < b.gap) {
      state.params.low = clamp(state.params.high - b.gap, b.minL, b.maxL);
      state.params.high = Math.max(state.params.high, state.params.low + b.gap);
    }
    state.params = sanitizeParams(state.params);
    lowInput.value = String(state.params.low);
    highInput.value = String(state.params.high);
    if (!state.outdoor) state.outingBand = savedBand();
    scheduleDragUpdate();
  };
  lowInput.onchange = highInput.onchange = () => {
    if (state.outdoor && state.dragTimer) {
      onParamsChanged();
      return;
    }
    saveLocation(true);
    if (byId("ranking-graphic")?.open) drawTable(undefined, false, false);
  };

  startSel.onchange = () => {
    state.params.start = Number(startSel.value);
    onParamsChanged();
  };
  endSel.onchange = () => {
    state.params.end = Number(endSel.value);
    onParamsChanged();
  };
  slopeSel.onchange = () => {
    state.params.slope = slopeSel.value === "steep" ? "steep" : "standard";
    onParamsChanged();
  };
  cwInput.oninput = () => {
    state.params.cw = Number(cwInput.value);
    scheduleDragUpdate();
  };
  hwInput.oninput = () => {
    state.params.hw = Number(hwInput.value);
    scheduleDragUpdate();
  };
  cwInput.onchange = hwInput.onchange = () => {
    saveLocation(true);
    if (byId("ranking-graphic")?.open) drawTable(undefined, false, false);
  };

  root._syncUI = syncUI;
  syncUI();
}

// Invalidate older requests even when the new selection needs no network data.
async function updateRanking(anchor, drag = false) {
  const seq = ++state.loadSeq;
  const years = state.params.years;
  const status = byId("custom-status");
  const body = byId("rows");
  const needsData = state.outdoor || (isAnnual13() ? !annual13 : !isDefaultParams() && state.activeYears !== years);
  if (needsData) {
    state.ready = false;
    byId("custom-controls")._syncUI();
    saveLocation(!drag);
    status.textContent = tr(state.outdoor ? "custom.envLoading" : "custom.loadingData");
    if (status.getAttribute("aria-busy") !== "true") {
      status.setAttribute("aria-busy", "true");
      clearTimeout(state.graphicTimer);
      state.rows = [];
      state.filteredRows = [];
      updateGuideCity(null);
      byId("distribution").hidden = true;
      body.replaceChildren();
      body.setAttribute("aria-busy", "true");
      byId("summary").textContent = "";
      byId("page-label").textContent = "";
      byId("prev").disabled = byId("next").disabled = true;
      rankingGraphic.refresh([], 0, 0);
      delete document.documentElement.dataset.query;
    }
    try {
      if (state.outdoor) {
        const rows = await loadOutdoorRows(state.baseCities, {...state.params}, state.envMask, state.duration);
        if (seq !== state.loadSeq) return;
        const label = outdoorBandLabel(state.params, state.duration);
        for (const row of rows) row.target_band_label = label;
        rankCustomRows(rows);
      } else if (isAnnual13()) {
        await loadAnnual13();
        if (seq !== state.loadSeq) return;
      } else if (!await ensureYearsLoaded(years, seq)) return;
    } catch (error) {
      if (seq !== state.loadSeq) return;
      status.setAttribute("aria-busy", "false");
      body.setAttribute("aria-busy", "false");
      if (typeof DecompressionStream !== "function" && (state.outdoor || !isAnnual13())) {
        status.textContent = tr("custom.unsupportedBrowser");
        byId("summary").textContent = tr("error");
        return;
      }
      status.textContent = tr("custom.dataError") + " ";
      const retry = add(status, "button", tr("retry"));
      retry.type = "button";
      retry.id = "custom-retry";
      retry.onclick = () => updateRanking(anchor);
      byId("summary").textContent = tr("error");
      return;
    }
  }
  if (!state.outdoor) computeCustomRanking();
  updateCountryCounts();
  state.ready = true;
  byId("distribution").hidden = false;
  status.replaceChildren();
  status.setAttribute("aria-busy", "false");
  body.setAttribute("aria-busy", "false");
  byId("custom-controls")._syncUI();
  drawHistogram();
  drawTable(anchor, drag, drag);
  delete document.documentElement.dataset.query;
}

function scheduleDragUpdate() {
  state.loadSeq++;
  state.ready = false;
  if (state.outdoor) state.rounded = false;
  byId("custom-controls")._syncUI();
  if (state.outdoor) {
    clearTimeout(state.dragTimer);
    state.dragTimer = setTimeout(onParamsChanged, 160);
    return;
  }
  if (state.rafId) return;
  state.rafId = requestAnimationFrame(() => {
    state.rafId = 0;
    state.page = 1;
    updateRanking(undefined, true);
  });
}

function onParamsChanged() {
  clearTimeout(state.dragTimer);
  state.dragTimer = 0;
  cancelAnimationFrame(state.rafId);
  state.rafId = 0;
  state.page = 1;
  updateRanking();
}

function disableCustomControls() {
  const root = byId("custom-controls");
  if (!root) return;
  for (const el of root.querySelectorAll("button, input, select")) {
    el.disabled = true;
  }
  const shareBtn = byId("custom-share");
  const csvBtn = byId("custom-csv");
  if (shareBtn) shareBtn.disabled = true;
  if (csvBtn) csvBtn.disabled = true;
  byId("custom-filtered-csv").disabled = true;
}

function downloadCustomCsv(filtered = false) {
  const rows = filtered ? state.filteredRows : state.rows;
  if (!state.ready || !rows.length) return;
  const { loC, hiC } = bandBoundsC();
  const p = state.params;
  const cols = state.outdoor ? [
    "rank", "local_rank", "city_id", "city", "country_or_area", "iso3", "province", "climate_area",
    "outdoor_score", ...outdoorFields, "environment", "low_c", "high_c", "start_month", "end_month", "years",
    "rain_included", "air_weight", "elevation_exponent", "duration_hours",
  ] : [
    "rank", "delta_vs_original", "city_id", "city", "country_or_area", "iso3", "province", "climate_area",
    "comfort_score", "cold_loss", "heat_loss", "neutral_fraction", "cold_fraction", "heat_fraction",
    "low_c", "high_c", "start_month", "end_month", "cold_weight", "heat_weight", "cold_slope", "years",
  ];
  const quote = v => '"' + String(v ?? "").replaceAll('"', '""') + '"';
  const lines = [cols.join(",")];
  for (const r of rows) {
    if (r.environment) {
      const env = r.environment;
      lines.push([
        r.rank, r.localRank, r.city_id, r.city, r.country_or_area, r.iso3, r.province, r.climate_area,
        r.score.toFixed(6),
        ...outdoorFields.map(key => key === "base" || (env.mask & outdoorBits[key]) ? env[key].toFixed(6) : ""),
        env.mask, loC, hiC, p.start, p.end, p.years, env.mask & 1, env.mask & 2 ? 0.2 : 0,
        env.mask & 4 ? (env.mask & 2 ? 2 : 1) : 0,
        state.duration || "mean",
      ].map(quote).join(","));
      continue;
    }
    lines.push([
      r.rank, r.rankDelta ?? 0, r.city_id, r.city, r.country_or_area, r.iso3, r.province, r.climate_area,
      r.comfort_score, r.cold_loss.toFixed(6), r.heat_loss.toFixed(6),
      r.neutral_fraction.toFixed(6), r.cold_fraction.toFixed(6), r.heat_fraction.toFixed(6),
      loC, hiC, p.start, p.end, p.cw, p.hw, p.slope, p.years,
    ].map(quote).join(","));
  }
  const url = URL.createObjectURL(new Blob([lines.join("\n") + "\n"], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  const scope = filtered ? "filtered-" + (rows.length === 1 ? rows[0].city_id : byId("country").value || "search") : "all";
  const method = state.outdoor
    ? `opportunities-${loC}-${hiC}C-${state.duration || "mean"}-env${state.envMask}`
    : `comfort-${p.low}-${p.high}${p.unit}-${p.slope}-cw${p.cw}-hw${p.hw}`;
  a.download = `custom-${method}-${p.years}-m${p.start}-${p.end}-${scope}-${rows.length}.csv`;
  a.click();
  window.dispatchEvent(new CustomEvent("custom:csv"));
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

async function start() {
  await loadPlaces();
  const ranking = records(annualCsv, ",");
  state.baseCities = ranking.sort((a, b) => Number(a.rank) - Number(b.rank)).map(r => {
    const score = Number(r.comfort_score);
    const coldP = Number(r.cold_penalty);
    const heatP = Number(r.heat_penalty);
    return {
      ...r,
      origRank: Number(r.rank),
      origScore: score,
      score,
      comfort_score: score,
      cold_fraction: Number(r.cold_fraction),
      neutral_fraction: Number(r.neutral_fraction),
      heat_fraction: Number(r.heat_fraction),
      cold_loss: Number.isFinite(coldP) ? coldP * 100 / 16425 : 0,
      heat_loss: Number.isFinite(heatP) ? heatP * 100 / 16425 : 0,
      searchText: searchablePlace(r),
      target_low_c: "9",
      target_high_c: "26",
      start_month: 1,
      end_month: 12,
      cold_weight: 1,
      heat_weight: 1,
      cold_slope: "standard",
      years: "2006-2025",
    };
  });

  for (const r of state.baseCities) {
    if (!state.countries.has(r.iso3)) {
      state.countries.set(r.iso3, { name: countryName(r), count: 0 });
    }
    const g = state.countries.get(r.iso3);
    g.count++;
    if (g.lastScore !== r.score) g.rank = g.count;
    r.localRank = g.rank;
    g.lastScore = r.score;
  }

  const countryPicker = byId("country");
  for (const [code, g] of [...state.countries].sort((a, b) => a[1].name.localeCompare(b[1].name, locale))) {
    countryPicker.add(new Option(g.name + " (" + g.count + ")", code));
  }
  countryPicker.addEventListener("change", () => { state.page = 1; drawTable(); });
  byId("search").addEventListener("input", () => { state.page = 1; drawTable(); });
  byId("reset").addEventListener("click", () => {
    countryPicker.value = "";
    byId("search").value = "";
    state.page = 1;
    drawTable();
    byId("search").focus();
  });
  byId("prev").addEventListener("click", () => { state.page--; drawTable(); focusResults(); });
  byId("next").addEventListener("click", () => { state.page++; drawTable(); focusResults(); });

  loadLocation();
  buildControls();
  // Both methods use the same controls, table, filters and page navigation.
  for (const control of document.querySelectorAll("[data-hydrate]")) control.disabled = false;
  function applyLocation() {
    return updateRanking(/^#city-(\d+)$/.exec(location.hash)?.[1]);
  }
  window.addEventListener("popstate", () => {
    clearTimeout(state.dragTimer);
    state.dragTimer = 0;
    cancelAnimationFrame(state.rafId);
    state.rafId = 0;
    loadLocation();
    applyLocation();
  });
  await applyLocation();
}

start().catch(error => {
  const status = byId("custom-status") || byId("custom-controls").querySelector('[role="status"]');
  if (status) {
    status.setAttribute("aria-busy", "false");
    status.textContent = tr("custom.dataError");
  }
  disableCustomControls();
  delete document.documentElement.dataset.query;
  byId("error").hidden = false;
  byId("summary").textContent = tr("error");
  console.error(error);
});
