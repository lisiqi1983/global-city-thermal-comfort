// The source CSV includes quoted names containing commas and doubled quotes.
function records(text, separator) {
  const rows = [];
  let row = [], field = "", quoted = false;
  text = text.replace(/^\uFEFF/, "");
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (char === '"') {
      if (quoted && text[i + 1] === '"') { field += '"'; i++; }
      else quoted = !quoted;
    } else if (!quoted && char === separator) {
      row.push(field); field = "";
    } else if (!quoted && (char === "\r" || char === "\n")) {
      if (char === "\r" && text[i + 1] === "\n") i++;
      row.push(field); rows.push(row); row = []; field = "";
    } else field += char;
  }
  if (quoted) throw Error("Unclosed quoted field");
  if (row.length || field) { row.push(field); rows.push(row); }
  const keys = rows.shift();
  return rows.filter(cells => cells.some(Boolean)).map(cells => {
    if (cells.length !== keys.length) throw Error("Invalid data row");
    return Object.fromEntries(keys.map((key, i) => [key, cells[i]]));
  });
}

async function load(path, separator) {
  const response = await fetch(asset(path));
  if (!response.ok) throw Error("Unable to read " + path);
  return records(await response.text(), separator);
}
