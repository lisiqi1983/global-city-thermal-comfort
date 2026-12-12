"use strict";

const sliceRoot = "site/rank-data/v1.4.4/";
const sliceCache = new Map();
let sliceNamesReady;

function readRankSlice(key) {
  if (!sliceCache.has(key)) {
    sliceNamesReady ??= Promise.resolve().then(loadPlaces).catch(error => {
      sliceNamesReady = null;
      throw error;
    });
    const pending = Promise.all([load(sliceRoot + key + ".csv", ","), sliceNamesReady])
      .then(([rows]) => {
        rows.columns = Object.keys(rows[0]);
        rankWithinCountries(rows);
        for (const row of rows) row.search = searchablePlace(row);
        return rows;
      }).catch(error => {
        if (sliceCache.get(key) === pending) sliceCache.delete(key);
        throw error;
      });
    if (sliceCache.size >= 8) sliceCache.delete(sliceCache.keys().next().value);
    sliceCache.set(key, pending);
  }
  return sliceCache.get(key);
}

// Controls can change again while an earlier comparison is still in flight.
function switchRanking(applyRows) {
  let current, wanted, rows, pending, resetPage;
  const body = field("rows");
  return async function select(key, read, reset) {
    resetPage = reset;
    if (key === wanted && key === current) {
      applyRows(rows, reset);
      return;
    }
    if (key !== wanted) {
      body.setAttribute("aria-busy", "true");
      field("summary").setAttribute("aria-busy", "true");
      body.inert = true;
      if (wanted !== undefined || !body.children.length) field("summary").textContent = tr("loading");
      rankingGraphic.refresh([], 0, 0);
      field("prev").disabled = field("next").disabled = true;
      if (field("download")?.tagName === "BUTTON") field("download").disabled = true;
      wanted = key;
      current = undefined;
      pending = read();
    }
    const request = pending;
    try {
      const result = await request;
      if (pending !== request || wanted !== key || current === key) return;
      rows = result;
      current = key;
      applyRows(rows, resetPage);
      field("summary").setAttribute("aria-busy", "false");
      body.setAttribute("aria-busy", "false");
      body.inert = false;
    } catch (error) {
      if (pending !== request || wanted !== key) return;
      current = wanted = undefined;
      pending = null;
      body.replaceChildren();
      body.setAttribute("aria-busy", "false");
      body.inert = false;
      showError();
      const retry = node("button", tr("retry"));
      retry.type = "button";
      retry.onclick = () => select(key, read, resetPage);
      field("summary").append(" ", retry);
      console.error(error);
    }
  };
}
