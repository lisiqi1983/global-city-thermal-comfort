/* Each column links to the selected city's six year-round rankings. */
(() => {
  const {initial, cities} = JSON.parse(document.getElementById("guide-data").textContent);
  const get = name => document.getElementById("guide-" + name);
  const controls = get("controls");
  const second = get("second");
  const table = get("table");
  const copy = get("copy");
  const fields = ["", "2"].map(suffix => ({
    picker: get("city" + suffix), query: get("query" + suffix), empty: get("empty" + suffix)
  }));
  const rows = [...get("results").rows];
  const routes = rows.map(row => row.querySelector(".guide-open").href.split("#")[0]);
  const headings = [...table.tHead.rows[0].cells].slice(-2);
  const [scoreLabel, rankLabel] = headings.map(cell => cell.textContent);
  const collate = new Intl.Collator(locale);
  const names = Object.entries(cities).map(([id, [name, aliases]]) => ({
    id, name, terms: fold([name, aliases, id].join(" "))
  })).sort((a,b) => collate.compare(a.name, b.name));
  const params = new URLSearchParams(location.search);
  const city = params.get("city") ?? (params.has("choose") ? "" : initial);
  const selected = [Object.hasOwn(cities, city) ? city : "", params.get("city2")];
  if (!selected[0] || !Object.hasOwn(cities, selected[1]) || selected[1] === city) selected[1] = "";
  second.hidden = !selected[1];
  let copiedTimer;

  function save() {
    const target = new URL(location.href);
    for (const key of ["city", "city2", "choose"]) target.searchParams.delete(key);
    if (selected[0]) {
      target.searchParams.set("city", selected[0]);
      if (selected[1]) target.searchParams.set("city2", selected[1]);
    } else {
      target.searchParams.set("choose", "1");
    }
    target.hash = "ranking-guide";
    saveState(target);
  }

  function comparison(id, index, title) {
    const [name, , values] = cities[id];
    const [rank, score] = values[index];
    const link = document.createElement("a");
    link.href = routes[index] + "#city-" + id;
    link.className = "guide-comparison";
    link.dataset.city = id;
    link.setAttribute("aria-label", [title, name, rankLabel, rank, scoreLabel, decimal(score, 2)].join(" · "));
    const label = document.createElement("span");
    label.className = "guide-place";
    label.textContent = name;
    const rankText = document.createElement("strong");
    rankText.textContent = decimal(rank, 0);
    rankText.dataset.label = rankLabel;
    const scoreText = document.createElement("span");
    scoreText.textContent = decimal(score, 2);
    scoreText.dataset.label = scoreLabel;
    link.append(label, rankText, scoreText);
    return link;
  }

  function display() {
    const [first, other] = selected;
    table.hidden = !first;
    copy.disabled = get("add").disabled = !first;
    get("add").hidden = !second.hidden;
    get("remove").hidden = second.hidden;
    get("url").hidden = true;
    clearTimeout(copiedTimer);
    copy.textContent = tr("custom.shareLink");
    if (!first) return;
    table.classList.toggle("guide-pair", !!other);
    get("current").textContent = other ? controls.dataset.hint : cities[first][0];
    headings[0].textContent = other ? cities[first][0] : scoreLabel;
    headings[1].textContent = other ? cities[other][0] : rankLabel;
    rows.forEach((row, index) => {
      const board = row.querySelector(".guide-open");
      const left = row.cells[3], right = row.cells[4];
      if (other) {
        board.removeAttribute("href");
        left.replaceChildren(comparison(first, index, board.textContent));
        right.replaceChildren(comparison(other, index, board.textContent));
      } else {
        board.href = routes[index] + "#city-" + first;
        const [rank, score] = cities[first][2][index];
        left.textContent = decimal(score, 2);
        right.textContent = decimal(rank, 0);
      }
    });
  }

  function filter(index) {
    const {query, picker, empty} = fields[index];
    const matches = names.filter(item => item.id !== selected[1 - index] && matchesSearch(item.terms, query.value));
    if (!matches.some(item => item.id === selected[index])) {
      // Never substitute the first alphabetic result for an ambiguous search.
      selected[index] = matches.length === 1 ? matches[0].id : "";
    }
    const options = matches.map(item => new Option(item.name, item.id));
    if (!selected[index]) options.unshift(new Option(controls.dataset.select, ""));
    picker.replaceChildren(...options);
    picker.value = selected[index];
    picker.disabled = !matches.length;
    empty.hidden = !!matches.length;
  }

  function change(index) {
    if (!second.hidden) filter(1 - index);
    display();
    save();
  }

  fields.forEach(({query, picker}, index) => {
    query.value = "";
    query.addEventListener("input", () => { filter(index); change(index); });
    picker.addEventListener("change", () => { selected[index] = picker.value; change(index); });
  });
  get("add").onclick = () => {
    second.hidden = false;
    filter(1);
    display();
    fields[1].query.focus();
  };
  get("remove").onclick = () => {
    second.hidden = true;
    selected[1] = fields[1].query.value = "";
    fields[1].empty.hidden = true;
    filter(0);
    display();
    save();
    get("add").focus();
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

  filter(0);
  if (!second.hidden) filter(1);
  display();
  controls.hidden = false;
})();
