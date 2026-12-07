const el = (id) => document.getElementById(id);
const form = el("inputs"),
  status = el("status"),
  out = el("out");
let sequence = 0;
function showLines(target, rows, empty) {
  target.replaceChildren();
  if (!rows.length) {
    const p = document.createElement("p");
    p.className = "empty";
    p.textContent = empty;
    target.append(p);
    return;
  }
  for (const row of rows) {
    const div = document.createElement("div");
    div.className = "lot";
    const id = document.createElement("code");
    id.textContent = row.lot;
    const date = document.createElement("span");
    date.textContent = row.expires || "Expiry unknown";
    const qty = document.createElement("span");
    qty.textContent = row.units.toLocaleString("en-US") + " units";
    div.append(id, date, qty);
    if (row.reason) {
      const note = document.createElement("small");
      note.className = "reason";
      note.textContent = row.reason;
      div.append(note);
    }
    target.append(div);
  }
}
async function build() {
  const ticket = ++sequence;
  out.hidden = true;
  status.textContent = "Building pick sheet…";
  const query = new URLSearchParams(new FormData(form));
  try {
    const response = await fetch("/api/plan?" + query);
    const result = await response.json();
    if (ticket !== sequence) return;
    if (!response.ok) throw Error(result.error || "Inventory is unavailable.");
    const option = el("item").selectedOptions[0];
    el("product").textContent = option.textContent;
    for (const field of ["filled", "shortage", "held"])
      el(field).textContent = result[field].toLocaleString("en-US");
    el("boundary").textContent =
      "Ship on " +
      result.ship +
      ". Stock expiring on or before " +
      result.cutoff +
      " is held.";
    el("holdtitle").textContent = "Held lots (" + result.holds.length + ")";
    showLines(
      el("picks"),
      result.picks,
      "No eligible stock. Review the held lots or choose an earlier ship date within the snapshot.",
    );
    showLines(
      el("holds"),
      result.holds,
      "No positive stock is held for expiry.",
    );
    el("csv").href = "/api/pick.csv?" + query;
    out.hidden = false;
    status.textContent = result.shortage
      ? "Partial fill: " +
        result.shortage.toLocaleString("en-US") +
        " units still needed."
      : "Ready: the requested quantity can be filled.";
  } catch (error) {
    if (ticket === sequence)
      status.textContent = error.message + " Review the inputs and try again.";
  }
}
form.addEventListener("submit", (e) => {
  e.preventDefault();
  build();
});
form.addEventListener("input", () => {
  sequence++;
  out.hidden = true;
  status.textContent = "Inputs changed. Build a new sheet.";
});
async function load() {
  try {
    const response = await fetch("/api/items");
    if (!response.ok) throw Error();
    const items = await response.json();
    if (!items.length) throw Error();
    el("item").replaceChildren(
      ...items.map((x) => new Option(x.name + " · " + x.code, x.code)),
    );
    el("item").value = items.some((x) => x.code === "PART004")
      ? "PART004"
      : items[0].code;
    await build();
  } catch {
    status.textContent = "Could not load inventory. ";
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = "Retry";
    b.onclick = load;
    status.append(b);
  }
}
load();
