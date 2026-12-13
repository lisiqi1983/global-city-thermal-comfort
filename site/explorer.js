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
      compareRows.attach(fields.city, row);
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
