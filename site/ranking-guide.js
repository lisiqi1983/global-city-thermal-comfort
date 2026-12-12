/* A single selection shows the scoring rules. Multiple cities share six rows. */
(() => {
  const get = name => document.getElementById("guide-" + name);
  const {initial, cities} = JSON.parse(get("data").textContent);
  const controls = get("controls"), query = get("query"), picker = get("city");
  const chips = get("chips"), empty = get("empty"), add = get("add"), copy = get("copy");
  const table = get("table"), scroll = get("scroll"), legend = get("legend");
  const prev = get("prev"), next = get("next");
  const head = table.tHead.rows[0], headings = [...head.cells];
  const [scoreLabel, rankLabel] = headings.slice(-2).map(cell => cell.textContent);
  const views = [...get("results").rows].map(row => {
    const link = row.querySelector(".guide-open");
    return {row, link, title:link.textContent, route:link.href.split("#")[0], cells:[...row.cells]};
  });
  const collate = new Intl.Collator(locale);
  const names = Object.entries(cities).map(([id, [name, aliases]]) => ({
    id, name, terms:fold([name, aliases, id].join(" "))
  })).sort((a,b) => collate.compare(a.name, b.name));

  // Keep older shared links. Invalid or duplicate IDs never create extra columns.
  const params = new URLSearchParams(location.search);
  const ids = params.has("cities") ? params.get("cities").split(",")
    : params.has("city") || params.has("city2") ? [params.get("city"), params.get("city2")]
    : params.has("choose") ? [] : [initial];
  const selected = new Set(ids.map(id => id?.trim()).filter(id => id && Object.hasOwn(cities, id)));
  const first = () => selected.values().next().value;
  let adding = false, copiedTimer;

  function save() {
    const target = new URL(location.href);
    for (const key of ["city","city2","cities","choose"]) target.searchParams.delete(key);
    if (selected.size > 2) target.searchParams.set("cities", [...selected].join(","));
    else if (selected.size) {
      const [a,b] = selected;
      target.searchParams.set("city", a);
      if (b) target.searchParams.set("city2", b);
    } else target.searchParams.set("choose", "1");
    target.hash = "ranking-guide";
    saveState(target);
  }

  function element(tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  }

  // Move the explanations below the matrix without duplicating their translations.
  const rules = get("rules").querySelector("dl");
  for (const {cells,title} of views) {
    rules.append(element("dt", title), element("dd", cells[1].textContent + " · " + cells[2].textContent));
  }

  function showOne(id) {
    head.replaceChildren(...headings);
    get("current").textContent = cities[id][0];
    views.forEach(({row, link, route, cells}, index) => {
      const [rank, score] = cities[id][2][index];
      link.href = route + "#city-" + id;
      cells[3].textContent = decimal(score, 2);
      cells[4].textContent = decimal(rank, 0);
      row.replaceChildren(...cells);
    });
  }

  function comparison(id, index, best) {
    const [name, , values] = cities[id];
    const [rank, score] = values[index];
    const {title, route} = views[index];
    const link = document.createElement("a");
    link.href = route + "#city-" + id;
    link.className = "guide-comparison";
    link.dataset.city = id;
    link.classList.toggle("guide-best", rank === best);
    link.setAttribute("aria-label", [name, title, rankLabel, rank, scoreLabel, decimal(score, 2),
      rank === best ? legend.dataset.best : ""].filter(Boolean).join(" · "));
    const scoreText = element("span", decimal(score, 2));
    scoreText.dataset.label = scoreLabel;
    link.append(element("strong", decimal(rank, 0)), scoreText);
    const cell = document.createElement("td");
    cell.append(link);
    return cell;
  }

  function showMatrix(ids) {
    get("current").textContent = get("count").textContent;
    const corner = element("th", rankLabel);
    corner.append(element("small",scoreLabel));
    corner.scope = "col";
    head.replaceChildren(corner);
    table.style.setProperty("--cities", ids.length);
    for (const id of ids) {
      const name = cities[id][0], divider = name.lastIndexOf(" · ");
      const cell = element("th", name.slice(0,divider));
      cell.scope = "col";
      cell.append(element("small",name.slice(divider + 3)));
      head.append(cell);
    }
    views.forEach(({row,title}, index) => {
      // Use the source ranks, never the rounded scores. Include all tied leaders.
      const best = Math.min(...ids.map(id => cities[id][2][index][0]));
      const [purpose, method] = title.split(" · ");
      const label = element("th", purpose);
      label.scope = "row";
      if (method) label.append(element("small",method));
      row.replaceChildren(label, ...ids.map(id => comparison(id, index, best)));
    });
  }

  // Fit a whole number of city columns. A partial rank at the edge can look
  // like a different number, especially when the first column is pinned.
  function sizeColumns() {
    if (selected.size > 1) {
      const space = scroll.clientWidth - head.cells[0].getBoundingClientRect().width;
      const minimum = parseFloat(getComputedStyle(scroll).getPropertyValue("--column-min"));
      const count = Math.max(1, Math.floor(space / minimum));
      table.style.setProperty("--visible", count);
    }
    directions();
  }

  function directions() {
    const end = scroll.scrollWidth - scroll.clientWidth;
    prev.parentElement.hidden = end <= 1;
    scroll.tabIndex = end > 1 ? 0 : -1;
    prev.disabled = scroll.scrollLeft <= 1;
    next.disabled = scroll.scrollLeft >= end - 1;
  }
  scroll.addEventListener("scroll", directions, {passive:true});
  if (typeof ResizeObserver === "function") new ResizeObserver(sizeColumns).observe(scroll);
  else window.addEventListener("resize", sizeColumns);
  for (const [button, sign] of [[prev,-1],[next,1]]) {
    button.onclick = () => {
      const width = head.cells[1].getBoundingClientRect().width;
      scroll.scrollLeft += sign * width;
    };
  }

  function render() {
    const multi = selected.size > 1;
    get("selection").hidden = !multi && !adding;
    get("count").textContent = get("count").dataset.label + " (" + selected.size + ")";
    get("reset").hidden = !multi;
    get("picker").hidden = multi && !adding;
    const search = get("search");
    search.textContent = adding ? search.dataset.more : search.dataset.label;
    get("cancel").hidden = !adding;
    add.textContent = adding ? add.dataset.commit : "+ " + add.dataset.start;
    add.disabled = adding ? !picker.value : !selected.size || selected.size === names.length;
    copy.disabled = !selected.size;
    get("url").hidden = true;
    clearTimeout(copiedTimer);
    copy.textContent = tr("custom.shareLink");
    chips.replaceChildren();
    if (multi || adding) {
      for (const id of selected) {
        const name = cities[id][0];
        const chip = element("button",name);
        chip.type = "button";
        chip.dataset.remove = id;
        chip.setAttribute("aria-label",chips.dataset.remove + " " + name);
        chip.title = chips.dataset.remove + " " + name;
        chip.append(element("span","×"));
        chips.append(chip);
      }
    }
    scroll.hidden = table.hidden = !selected.size;
    legend.hidden = get("rules").hidden = !multi;
    table.classList.toggle("guide-matrix",multi);
    if (multi) showMatrix([...selected]);
    else if (selected.size) showOne(first());
    sizeColumns();
  }

  // While adding, filtering changes the candidate only. A partial name never
  // replaces a committed city or silently selects the first alphabetical match.
  function filter() {
    const matches = names.filter(item => matchesSearch(item.terms, query.value));
    const choices = adding ? matches.filter(item => !selected.has(item.id)) : matches;
    const current = !adding && choices.some(item => item.id === first()) ? first() : "";
    const id = current || (choices.length === 1 && query.value.trim() ? choices[0].id : "");
    const options = choices.map(item => new Option(item.name, item.id));
    if (!id) options.unshift(new Option(controls.dataset.select, ""));
    picker.replaceChildren(...options);
    picker.value = id;
    picker.disabled = !choices.length;
    empty.hidden = !!choices.length || get("picker").hidden;
    empty.textContent = matches.length ? empty.dataset.duplicate : empty.dataset.empty;
    if (adding) add.disabled = !id;
  }

  function browse() {
    if (adding) { add.disabled = !picker.value; return; }
    selected.clear();
    if (picker.value) selected.add(picker.value);
    render();
    save();
  }
  function refresh() {
    query.value = "";
    empty.hidden = true;
    if (adding || selected.size <= 1) filter();
    render();
  }
  query.oninput = () => { filter(); browse(); };
  picker.onchange = browse;
  query.onkeydown = event => {
    if (event.isComposing || event.keyCode === 229 || !adding) return;
    if (event.key === "Enter") {
      event.preventDefault();
      if (!add.disabled) add.click();
    }
    if (event.key === "Escape") { event.preventDefault(); get("cancel").click(); }
  };
  add.onclick = () => {
    if (adding) {
      if (!picker.value || selected.has(picker.value)) return;
      selected.add(picker.value);
      save();
    }
    adding = selected.size < names.length;
    refresh();
    chips.scrollTop = chips.scrollHeight;
    scroll.scrollLeft = scroll.scrollWidth;
    if (adding) query.focus({preventScroll:true});
  };
  get("cancel").onclick = () => {
    adding = false;
    refresh();
    add.focus({preventScroll:true});
  };
  chips.onclick = event => {
    const button = event.target.closest("button[data-remove]");
    if (!button) return;
    const index = [...chips.children].indexOf(button);
    selected.delete(button.dataset.remove);
    if (!selected.size) adding = false;
    refresh();
    save();
    (chips.children[index] || chips.lastElementChild || query).focus({preventScroll:true});
  };
  get("reset").onclick = () => {
    const id = first();
    selected.clear();
    selected.add(id);
    adding = false;
    refresh();
    save();
    add.focus({preventScroll:true});
  };
  copy.onclick = async () => {
    save();
    const url = location.href;
    try {
      await navigator.clipboard.writeText(url);
      if (url !== location.href) return;
      clearTimeout(copiedTimer);
      copy.textContent = tr("custom.copied");
      copiedTimer = setTimeout(() => { copy.textContent = tr("custom.shareLink"); }, 1800);
    } catch {
      if (url !== location.href) return;
      const field = get("url");
      field.value = url;
      field.setAttribute("aria-label", tr("custom.shareLink"));
      field.hidden = false;
      field.select();
    }
  };

  controls.hidden = false;
  refresh();
})();
