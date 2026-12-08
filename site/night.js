"use strict";
const nightFields = ["target_hours", "valid_hours", "cold_sum", "heat_sum", "cool_hours",
  "warm_hours", "comfortable_hours", "air_degree_hours", "air_hours"];
const twoDigits = n => String(n).padStart(2,"0");

function tripRanking(inputs, roster, first, last) {
  const totals = new Map();
  for (const row of inputs) {
    if ((Number(row.calendar_month)-first+12)%12 > (last-first+12)%12) continue;
    if (!totals.has(row.city_id)) totals.set(row.city_id, Object.fromEntries(nightFields.map(k => [k,0])));
    const sum = totals.get(row.city_id);
    for (const k of nightFields) sum[k] += Number(row[k]);
  }
  const rows = roster.map(city => {
    const s = totals.get(city.city_id), valid = s.valid_hours;
    return {...city, period:"range-"+twoDigits(first)+"-"+twoDigits(last), start_month:first, end_month:last,
      comfort_score:Math.max(0,100*(1-(s.cold_sum+s.heat_sum)/(3*valid))),
      cold_loss:100*s.cold_sum/(3*valid), heat_loss:100*s.heat_sum/(3*valid),
      cold_fraction:s.cool_hours/valid, heat_fraction:s.warm_hours/valid, neutral_fraction:s.comfortable_hours/valid,
      valid_hours:valid, target_hours:s.target_hours, coverage:valid/s.target_hours, mean_air_c:s.air_degree_hours/s.air_hours};
  }).sort((a,b) => b.comfort_score-a.comfort_score || Number(a.city_id)-Number(b.city_id));
  rows.forEach((row,i) => {
    row.rank = i && row.comfort_score === rows[i-1].comfort_score ? rows[i-1].rank : i+1;
  });
  rankWithinCountries(rows);
  for (const row of rows) row.country_rank = row.countryRank;
  return rows;
}


function showNights() {
  const qs = new URLSearchParams(location.search);
  const view = field("view"), country = field("country"), query = field("query");
  for (const [name, fallback] of [["month",1],["start",1],["end",2]]) {
    const select = field(name);
    months.forEach((label,i) => select.add(new Option(label,String(i+1))));
    const n = Number(qs.get(name));
    select.value = String(Number.isInteger(n) && n>=1 && n<=12 ? n : fallback);
  }
  if ([...view.options].some(o => o.value === qs.get("view"))) view.value = qs.get("view");
  query.value = qs.get("q") || "";
  let roster, inputs, active, filtered = [], columns;
  const render = paginate(() => {
    const q = fold(query.value.trim());
    filtered = active.filter(r => (!country.value || r.iso3 === country.value) && r.search.includes(q));
    field("download").disabled = !filtered.length;
    return filtered;
  }, r => {
    const period = Number(r.start_month) === Number(r.end_month) ? months[r.start_month-1] :
      shortMonths[r.start_month-1]+"–"+shortMonths[r.end_month-1];
    const rounded = points(r.comfort_score);
    const score = node("span", Number(r.comfort_score) < 100 && rounded === points(100) ? "<"+rounded : rounded);
    score.title = String(r.comfort_score);
    const ranks = [r.rank+" / "+roster.length];
    if (country.value) ranks.push(r.country_rank+" / "+r.country_count);
    return fillTableRow([...ranks, cityLabel(r), period, score, countryName(r), pct(r.neutral_fraction),
      pct(r.cold_fraction), pct(r.heat_fraction), points(r.cold_loss), points(r.heat_loss), decimal(r.mean_air_c,1)+" °C"]);
  });

  async function standard(key) {
    const table = await readRankSlice("night/" + key);
    if (!roster) {
      roster = table;
      columns = table.columns;
      setCountryOptions(country, roster, qs.get("country"));
    }
    return table;
  }
  async function rangeTable(first, last) {
    if (!inputs) {
      inputs = load("data/night_inputs.csv?v=1.4.0", ",").catch(error => { inputs = null; throw error; });
    }
    const [rows, cities] = await Promise.all([inputs, roster || standard("annual")]);
    return tripRanking(rows, cities, first, last);
  }
  const select = switchRanking((table, reset) => {
    active = table;
    field("local-head").hidden = !country.value;
    const single = view.value === "month", range = view.value === "range";
    const url = new URL(location.href);
    for (const [k,v] of [["view",view.value],["month",single && field("month").value],
      ["start",range && field("start").value],["end",range && field("end").value],["country",country.value],["q",query.value.trim()]]) {
      if (v) url.searchParams.set(k,v); else url.searchParams.delete(k);
    }
    saveState(url);
    render(reset);
  });
  function update(reset = true) {
    const range = view.value === "range", single = view.value === "month";
    field("single-label").hidden = !single;
    for (const name of ["start-label","end-label","range-note"]) field(name).hidden = !range;
    if (range) {
      const first = Number(field("start").value), last = Number(field("end").value);
      return select("range-" + first + "-" + last, () => rangeTable(first, last), reset);
    }
    const key = single ? "month-" + twoDigits(field("month").value) : view.value;
    return select(key, () => standard(key), reset);
  }
  field("download").onclick = () => {
    const quote = value => '"'+String(value).replaceAll('"','""')+'"';
    const csv = [columns, ...filtered.map(r => columns.map(k => r[k]))].map(row => row.map(quote).join(",")).join("\r\n");
    const url = URL.createObjectURL(new Blob([csv+"\r\n"], {type:"text/csv;charset=utf-8"}));
    const a = document.createElement("a");
    a.href = url; a.download = "night-"+active[0].period+"-"+(country.value || "world")+".csv"; a.click();
    setTimeout(() => URL.revokeObjectURL(url),1000);
  };
  for (const id of ["view","month","start","end","country"]) field(id).onchange = () => update();
  query.oninput = () => update();
  return update(false);
}
showNights().catch(showError);
