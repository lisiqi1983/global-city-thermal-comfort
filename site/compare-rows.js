/* The guide is annual, so only city IDs follow the reader across ranking views.
   A filter, page or scoring change never changes the checked cities. */
const compareRows = (() => {
  const get = key => document.getElementById("compare-" + key);
  const bar = get("bar"), list = get("list"), toggle = get("toggle"), open = get("open");
  const topLink = document.querySelector(".intro .guide-link, .hero .guide-link");
  const base = topLink.href, linkText = topLink.textContent;
  const roster = webPlaces.cities;
  let selected = readComparison(roster);
  let defaultId = null;
  const name = id => localized(roster[id]?.names, id);

  // Detail panels are always about the clicked city, even when the main link
  // is showing a different selection.
  function cityLink(row) {
    const link = document.createElement("a");
    link.className = "guide-link";
    link.textContent = linkText;
    link.href = guideDestination(base, [row.city_id]).href;
    link.title = tr("guideFor", {city:cityName(row)});
    link.setAttribute("aria-label",link.title);
    return link;
  }

  function updateLink(id) {
    defaultId = id || null;
    const ids = selected.size ? [...selected] : defaultId ? [defaultId] : [];
    topLink.href = guideDestination(base,ids).href;
    topLink.textContent = selected.size ? linkText + " (" + selected.size + ")" : linkText;
    if (ids.length === 1) {
      topLink.title = tr("guideFor", {city:name(ids[0])});
      topLink.setAttribute("aria-label",topLink.title);
    } else {
      topLink.removeAttribute("title");
      topLink.removeAttribute("aria-label");
    }
    if (selected.size) open.href = topLink.href;
    else open.removeAttribute("href");
  }

  function attach(cell, row) {
    const id = String(row.city_id);
    const label = document.createElement("label");
    label.className = "compare-pick";
    label.title = tr("compare.pick", {city:cityName(row)});
    const check = document.createElement("input");
    check.type = "checkbox";
    check.className = "compare-check";
    check.value = id;
    check.autocomplete = "off";
    check.checked = selected.has(id);
    check.setAttribute("aria-label",label.title);
    cell.parentElement.classList.toggle("is-picked", check.checked);
    label.append(check);
    cell.prepend(label);
  }

  function showList(visible) {
    list.hidden = !visible;
    toggle.setAttribute("aria-expanded",String(visible));
    list.replaceChildren();
    if (!visible) return;
    const names = new Set(), duplicates = new Set();
    for (const id of selected) {
      const city = name(id);
      if (names.has(city)) duplicates.add(city);
      names.add(city);
    }
    for (const id of selected) {
      const city = duplicates.has(name(id)) ? name(id) + " · " + id : name(id);
      const remove = document.createElement("button");
      remove.type = "button";
      remove.dataset.remove = id;
      remove.textContent = city;
      remove.title = tr("compare.remove",{city});
      remove.setAttribute("aria-label",remove.title);
      const cross = document.createElement("span");
      cross.textContent = "×";
      remove.append(cross);
      list.append(remove);
    }
  }

  function render() {
    for (const box of document.querySelectorAll("#rows .compare-check")) {
      box.checked = selected.has(box.value);
      box.closest("tr").classList.toggle("is-picked", box.checked);
    }
    updateLink(defaultId);
    bar.hidden = !selected.size;
    document.documentElement.classList.toggle("comparing", !!selected.size);
    showList(!!selected.size && !list.hidden);
    if (selected.size) {
      const count = trCount("compare.selected",selected.size);
      toggle.title = tr("compare.show");
      toggle.setAttribute("aria-label",count + " · " + toggle.title);
      get("count").textContent = count;
      const summary = [...selected].slice(0,4).map(name).join(" · ");
      get("preview").textContent = summary + (selected.size > 4 ? " …" : "");
    }
  }

  function commit() {
    storeComparison(selected);
    render();
  }
  document.getElementById("rows").addEventListener("change", event => {
    const box = event.target;
    if (!box.matches(".compare-check")) return;
    if (box.checked) selected.add(box.value);
    else selected.delete(box.value);
    commit();
    if (!bar.hidden) {
      const overlap = box.getBoundingClientRect().bottom + 8 - bar.getBoundingClientRect().top;
      if (overlap > 0) window.scrollBy({top:overlap,behavior:"instant"});
    }
  });
  toggle.onclick = () => {
    showList(list.hidden);
    if (!list.hidden) list.firstElementChild?.focus({preventScroll:true});
  };
  function focusRanking() {
    (document.querySelector("#rows .compare-check") || document.querySelector("#search, #query"))?.focus({preventScroll:true});
  }
  get("clear").onclick = () => {
    selected.clear();
    commit();
    focusRanking();
  };
  list.onclick = event => {
    const chip = event.target.closest("button[data-remove]");
    if (!chip) return;
    const index = [...list.children].indexOf(chip);
    selected.delete(chip.dataset.remove);
    commit();
    if (!selected.size) focusRanking();
    else (list.children[index] || list.lastElementChild).focus({preventScroll:true});
  };
  document.addEventListener("click", event => {
    // Removing a chip rebuilds the list before the click reaches document.
    if (!list.hidden && !event.composedPath().includes(bar)) showList(false);
  });
  bar.addEventListener("keydown", event => {
    if (event.key === "Escape" && !list.hidden) {
      showList(false);
      toggle.focus({preventScroll:true});
    }
  });
  window.addEventListener("pageshow", event => {
    if (event.persisted) selected = readComparison(roster);
    render();
  });
  render();
  return {attach, updateLink, cityLink};
})();

function updateGuideCity(cityId) {
  compareRows.updateLink(cityId);
}
