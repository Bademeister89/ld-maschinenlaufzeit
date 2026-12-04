// Seite „Lohnfertigung“: Lohnaufträge sammeln die NLC-Positionen von … bis (z. B. 6496 bis 6538).
// Oben die Liste der Lohnaufträge mit ihren Summen, darunter der gewählte Auftrag mit einer Zeile je
// Position: Laufzeit, Stopps, fertige Teile, Ø je Teil. Klick auf eine gelaufene Position öffnet das
// Artikel-Fenster (artikel-detail.js).

import { openArticle } from "./artikel-detail.js";
import { api, el, fmtDateTime, fmtDuration, fmtHours, loadMeta, machineName, send, stateBadge } from "./common.js";

const $ = (id) => document.getElementById(id);
const REFRESH_MS = 60000;
const KEY = "ldm-lohn-filter";

const PALLET_FIELDS = 10; // Einzelpositionen je Palette (Mehrfachspannung)
const state = { status: loadStatus(), selected: null, show: "all", sort: "key", draft: Array(PALLET_FIELDS).fill(""), editPallet: null };
let contracts = [];
let detail = null;
let editing = null; // Lohnauftrag im Bearbeiten-Fenster (null = neu)

function loadStatus() {
  try {
    return localStorage.getItem(KEY) || "open";
  } catch {
    return "open";
  }
}

function saveStatus() {
  try {
    localStorage.setItem(KEY, state.status);
  } catch {
    /* privates Fenster: Filter nur für diese Sitzung */
  }
}

function showError(err) {
  $("banner").textContent = err.message;
  $("banner").hidden = false;
}

const fmtDate = (t) => (t == null ? "—" : new Date(t * 1000).toLocaleDateString("de-DE"));
const range = (c) => `${c.first_pos} – ${c.last_pos}`;
const machines = (ids) => (ids?.length ? ids.map(machineName).join(", ") : "—");
const STATUS_LABELS = { open: "offen", closed: "abgeschlossen" };
const pct = (x) => `${Math.round(x * 100)} %`;
const hours = new Intl.NumberFormat("de-DE", { maximumFractionDigits: 1 });
const fmtH = (sec) => `${hours.format(sec / 3600)} h`;
const VERDICTS = {
  over: ["über Kalkulation", "lohn-over"],
  on: ["im Plan", "lohn-on"],
  under: ["unter Kalkulation", "lohn-under"],
  open: ["noch nichts gelaufen", ""],
};

/** Balken mit Füllung ``value`` (0…1); darüber hinaus wird der Balken rot verlängert dargestellt. */
function bar(value, cls = "") {
  const scale = Math.max(value, 1);
  const over = value > 1 ? value - 1 : 0;
  return el(
    "span",
    { class: `lohn-meter ${cls}` },
    el("span", { class: "lohn-meter-fill", style: { width: `${(Math.min(value, 1) / scale) * 100}%` } }),
    over ? el("span", { class: "lohn-meter-over", style: { width: `${(over / scale) * 100}%` } }) : null,
  );
}

/** Kurzform für die Liste: Zeit verbraucht gegen Kalkulation. */
function planCell(c) {
  const p = c.plan;
  if (!p) return el("span", { class: "muted", text: "—" });
  const [label, cls] = VERDICTS[p.verdict];
  return el(
    "span",
    {
      class: "lohn-plan-cell",
      title: `Zeit: ${fmtH(c.totals.running_s)} von ${fmtH(p.planned_s)} (${pct(p.time)})\nFortschritt: ${pct(p.progress)} (${c.totals.positions_done} von ${c.totals.positions} Positionen fertig)\n${label}`,
    },
    bar(p.time, cls),
    el("span", { class: "art-sub", text: `${fmtH(c.totals.running_s)} / ${fmtH(p.planned_s)} · ${pct(p.progress)} gelaufen` }),
  );
}

/** Block „Kalkulation“ im Lohnauftrag: Zeit verbraucht, Fortschritt der Positionen, Hochrechnung. */
function planBlock(d) {
  const p = d.plan;
  const t = d.totals;
  if (!p) {
    return el("p", { class: "muted lohn-note", text: "Keine Kalkulation – unter „Bearbeiten“ die kalkulierten Stunden eintragen, dann zeigt der Auftrag, wie er zeitlich liegt." });
  }
  const [label, cls] = VERDICTS[p.verdict];
  const diff = p.forecast_diff_s;
  const forecast =
    p.forecast_s == null
      ? "Hochrechnung, sobald die erste Spannung gelaufen ist."
      : `Hochrechnung bei gleichem Tempo: ca. ${fmtH(p.forecast_s)} – ${
          Math.abs(diff) < 0.05 * 3600 ? "genau die Kalkulation" : `${fmtH(Math.abs(diff))} ${diff > 0 ? "über" : "unter"} der Kalkulation`
        }.`;
  const perPosition =
    p.run_per_position_s != null
      ? ` Je fertige Position: kalkuliert Ø ${fmtDuration(p.planned_per_position_s)}, gelaufen Ø ${fmtDuration(p.run_per_position_s)}.`
      : "";
  return el(
    "div",
    { class: "lohn-plan" },
    el(
      "div",
      { class: "lohn-plan-head" },
      el("strong", { text: `Kalkulation ${fmtH(p.planned_s)}` }),
      p.verdict !== "open" ? el("span", { class: `lohn-verdict ${cls}`, text: label }) : null,
    ),
    el(
      "div",
      { class: "lohn-plan-row" },
      el("span", { class: "lohn-plan-label", text: "Zeit verbraucht" }),
      bar(p.time, cls),
      el(
        "span",
        { class: "lohn-plan-value" },
        `${fmtH(t.running_s)} von ${fmtH(p.planned_s)} · ${pct(p.time)}`,
        el("span", { class: "art-sub", text: p.remaining_s >= 0 ? `noch ${fmtH(p.remaining_s)}` : `${fmtH(-p.remaining_s)} überschritten` }),
      ),
    ),
    el(
      "div",
      { class: "lohn-plan-row" },
      el("span", { class: "lohn-plan-label", text: "Auftrag gelaufen" }),
      bar(p.progress, "lohn-progress"),
      el(
        "span",
        { class: "lohn-plan-value" },
        `${pct(p.progress)} · ${t.positions_done} von ${t.positions} Positionen fertig`,
        el("span", { class: "art-sub", text: `Sp. 1: ${t.setup1_done} · Sp. 2: ${t.setup2_done} von ${t.positions} (je 50 %)` }),
      ),
    ),
    el("p", { class: "muted lohn-note", text: forecast + perPosition }),
  );
}

function statusCell(c) {
  if (c.active?.length) {
    const [a] = c.active;
    return el(
      "span",
      { class: "art-status", title: c.active.map((x) => `${x.machine}: ${x.program}`).join("\n") },
      stateBadge(a.state),
      el("span", { class: "art-sub", text: `${a.machine} · Pos. ${a.position}` }),
    );
  }
  return el("span", { class: `order-status ${c.status}`, text: STATUS_LABELS[c.status] ?? c.status });
}

// --- Liste der Lohnaufträge --------------------------------------------------------------------

function visible() {
  return contracts.filter((c) => state.status === "all" || c.status === state.status);
}

function renderList() {
  const rows = visible();
  $("count").textContent = `${rows.length} Lohnauftr${rows.length === 1 ? "ag" : "äge"}`;
  if (!rows.length) {
    $("contracts").replaceChildren(
      el("p", { class: "empty", text: contracts.length ? "Keine Lohnaufträge mit diesem Status." : "Noch kein Lohnauftrag angelegt – oben „+ Lohnauftrag anlegen“." }),
    );
    return;
  }
  const head = ["Auftrag", "Kunde", "Bezeichnung", "Positionen", "Fortschritt", "Laufzeit", "Kalkulation", "Gestoppt", "Teile fertig", "Erster Lauf", "Letzter Lauf", "Maschinen", "Status"];
  const right = new Set(["Fortschritt", "Laufzeit", "Gestoppt", "Teile fertig"]);
  const table = el(
    "table",
    {},
    el("thead", {}, el("tr", {}, ...head.map((h) => el("th", { class: right.has(h) ? "r" : "", text: h })))),
    el(
      "tbody",
      {},
      ...rows.map((c) => {
        const t = c.totals;
        const tr = el(
          "tr",
          { class: "selectable", "aria-selected": String(c.id === state.selected), tabindex: "0" },
          el("td", {}, el("span", { class: "order-key", text: c.number })),
          el("td", { text: c.customer || "—" }),
          el("td", { class: "wrap", text: c.title || "—" }),
          el("td", { text: range(c) }),
          el("td", { class: "r", text: pct(t.progress), title: `Sp. 1: ${t.setup1_done} · Sp. 2: ${t.setup2_done} von ${t.positions} Positionen · ${t.positions_done} fertig` }),
          el("td", { class: "r", text: fmtHours(t.running_s) }),
          el("td", {}, planCell(c)),
          el("td", { class: "r", text: t.stopped_s ? fmtHours(t.stopped_s) : "—" }),
          el("td", { class: "r", text: String(t.parts) }),
          el("td", { text: fmtDate(t.first_activity) }),
          el("td", { text: fmtDateTime(t.last_activity) }),
          el("td", { text: machines(t.machines) }),
          el("td", {}, statusCell(c)),
        );
        const open = () => select(c.id);
        tr.addEventListener("click", open);
        tr.addEventListener("keydown", (e) => e.key === "Enter" && open());
        return tr;
      }),
    ),
  );
  $("contracts").replaceChildren(el("div", { class: "table-wrap" }, table));
}

async function loadList() {
  try {
    contracts = (await api("/api/contracts")).contracts;
    $("banner").hidden = true;
  } catch (err) {
    showError(err);
  }
  renderList();
}

// --- Ein Lohnauftrag: Laufzeit je Position --------------------------------------------------------

async function select(id, scroll = true) {
  if (state.selected !== id) {
    state.draft = Array(PALLET_FIELDS).fill(""); // anderer Lohnauftrag: Felder leer
    state.editPallet = null;
  }
  state.selected = id;
  const url = new URL(location.href);
  url.searchParams.set("id", id);
  history.replaceState(null, "", url);
  renderList();
  await loadDetail();
  if (scroll) $("detail").scrollIntoView({ behavior: "smooth", block: "start" });
}

async function loadDetail() {
  if (state.selected == null) return;
  try {
    detail = await api(`/api/contracts/${state.selected}`);
  } catch (err) {
    detail = null;
    $("detail").hidden = true;
    state.selected = null;
    showError(err);
    return;
  }
  renderDetail();
}

function tile(label, value, sub) {
  return el(
    "div",
    {},
    el("div", { class: "tile-label", text: label }),
    el("div", { class: "tile-value", text: value }),
    sub ? el("div", { class: "tile-sub", text: sub }) : null,
  );
}

const SORTS = {
  key: (a, b) => a.key.localeCompare(b.key),
  running: (a, b) => b.running_s - a.running_s || a.key.localeCompare(b.key),
  last: (a, b) => (b.last_activity ?? 0) - (a.last_activity ?? 0) || a.key.localeCompare(b.key),
};

function positionStatus(p) {
  if (p.active?.length) {
    const [a] = p.active;
    // Spannung 2 läuft (auch als Palette): Fortschritt des Programms wie in der Live-Ansicht
    const done = p.setup2_live ?? a.progress;
    return el(
      "span",
      { class: "art-status", title: `${a.machine}: ${a.program}${done != null ? `
Programm zu ${pct(done)} gelaufen` : ""}` },
      stateBadge(a.state),
      el("span", { class: "art-sub", text: done != null ? `${a.machine} · ${pct(done)}` : a.machine }),
    );
  }
  if (p.progress >= 1) return el("span", { class: "order-status lohn-done", text: "fertig" });
  if (p.setup1) return el("span", { class: "order-status open", text: "Sp. 1 gelaufen" });
  if (p.setup2) return el("span", { class: "order-status open", text: "Sp. 2 gelaufen" });
  return p.ran ? el("span", { class: "order-status open", text: "gelaufen" }) : el("span", { class: "muted", text: "noch nicht" });
}

const started = (p) => p.ran || p.progress > 0;
const finished = (p) => p.progress >= 1;

// Auswahl „Anzeigen“ über der Positionstabelle: angefangen = gelaufen, aber noch nicht fertig.
const SHOWS = {
  all: { label: "alle Positionen", test: () => true },
  started: { label: "nur angefangene", test: (p) => started(p) && !finished(p) },
  idle: { label: "nur nicht angefangene", test: (p) => !started(p) },
  done: { label: "nur fertige", test: finished },
};

/** Spannung 2 (Mehrfachspannung) von Hand: ``body`` = {positions: […]} oder {first, last}. */
async function markSetup2(body, done) {
  await send("PUT", `/api/contracts/${state.selected}/setup2`, { ...body, done });
  await Promise.all([loadDetail(), loadList()]);
}

/** Schalter Spannung 2 einer Position; lief ein Programm …-02-… der Position, ist er fest an. */
function setup2Switch(p) {
  const box = el("input", { type: "checkbox", "aria-label": `Spannung 2 von ${p.key} gelaufen` });
  box.checked = p.setup2;
  if (p.setup2_live != null) {
    box.disabled = true;
    box.title = `Spannung 2 läuft gerade${p.pallet ? ` (Palette ${p.pallet.label})` : ""}: ${pct(p.setup2_live)} des Programms`;
  } else if (p.setup2_auto) {
    box.disabled = true;
    box.title = p.pallet?.ran
      ? `Palette ${p.pallet.label} ist gelaufen (${p.pallet.programs.join(", ")})`
      : "Ein Programm der Spannung 2 dieser Position ist gelaufen";
  } else {
    box.title = p.setup2_marked_at ? `von Hand markiert am ${fmtDateTime(p.setup2_marked_at)}` : "Spannung 2 von Hand als gelaufen markieren";
  }
  box.addEventListener("click", (e) => e.stopPropagation());
  box.addEventListener("change", async () => {
    box.disabled = true;
    try {
      await markSetup2({ positions: [p.key] }, box.checked);
    } catch (err) {
      box.checked = !box.checked;
      box.disabled = false;
      showError(err);
    }
  });
  return el("label", { class: "lohn-switch", onclick: (e) => e.stopPropagation() }, box);
}

/** Block „Spannung 2 · Mehrfachspannung“: bis zu 10 Einzelpositionen (auch mit Lücken) als Palette
 *  zusammenfassen oder Spannung 2 von Hand markieren bzw. zurücknehmen; darunter die Paletten.
 *  Die Eingaben stehen in ``state.draft``, damit das Neuladen alle 60 s sie nicht löscht. */
function palletTool(d) {
  const editing = d.pallets?.find((p) => p.id === state.editPallet) ?? null;
  if (!editing) state.editPallet = null; // Palette inzwischen aufgelöst
  const msg = el("span", { class: "form-msg error", role: "alert" });
  const fields = state.draft.map((value, i) => {
    const input = el("input", {
      type: "text",
      maxlength: "4",
      inputmode: "numeric",
      autocomplete: "off",
      placeholder: String(i + 1),
      "aria-label": `Position ${i + 1} der Palette`,
    });
    input.value = value;
    input.addEventListener("input", () => {
      input.value = input.value.replace(/\D/g, "").slice(0, 4);
      state.draft[i] = input.value;
      if (input.value.length === 4 && i < fields.length - 1) fields[i + 1].focus(); // gleich ins nächste Feld
    });
    // Mehrere Nummern einfügen (z. B. „6496 6497 6499“ aus Excel): auf die Felder ab hier verteilen
    input.addEventListener("paste", (e) => {
      const numbers = (e.clipboardData?.getData("text") ?? "").match(/\d{4}/g) ?? [];
      if (numbers.length < 2) return;
      e.preventDefault();
      numbers.slice(0, fields.length - i).forEach((n, k) => {
        fields[i + k].value = n;
        state.draft[i + k] = n;
      });
      fields[Math.min(i + numbers.length, fields.length - 1)].focus();
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "Backspace" && !input.value && i > 0) fields[i - 1].focus();
      if (e.key === "Enter") run(editing ? "save" : "pallet");
      if (e.key === "Escape" && editing) stopEditing();
    });
    return input;
  });
  const keys = () => state.draft.map((v) => v.trim()).filter(Boolean);
  const clear = () => {
    state.draft = Array(PALLET_FIELDS).fill("");
    state.editPallet = null;
  };
  const stopEditing = () => {
    clear();
    renderDetail();
  };
  async function run(action) {
    msg.textContent = "";
    const positions = keys();
    try {
      if (!positions.length) throw new Error("Bitte die Positionen der Palette eintragen, z. B. 6496, 6497, 6499.");
      if (action === "pallet") {
        await send("POST", `/api/contracts/${state.selected}/pallets`, { positions });
        clear();
        await Promise.all([loadDetail(), loadList()]);
      } else if (action === "save") {
        const move = confirmMove(d, editing, positions);
        if (move === null) return;
        await send("PUT", `/api/contracts/${state.selected}/pallets/${editing.id}`, { positions, move });
        clear();
        await Promise.all([loadDetail(), loadList()]);
      } else {
        await markSetup2({ positions }, action === "done");
        clear();
        renderDetail();
      }
    } catch (err) {
      msg.textContent = err.message;
    }
  }
  const button = (text, action, cls, title) => {
    const b = el("button", { type: "button", class: cls, text, title });
    b.addEventListener("click", () => run(action));
    return b;
  };
  const reset = el("button", { type: "button", class: "link-button", text: "Felder leeren" });
  reset.addEventListener("click", () => {
    state.draft = Array(PALLET_FIELDS).fill("");
    for (const f of fields) f.value = "";
    msg.textContent = "";
    fields[0].focus();
  });
  const cancel = el("button", { type: "button", class: "btn", text: "Abbrechen", title: "Bearbeiten beenden, die Palette bleibt wie sie war (Esc)" });
  cancel.addEventListener("click", stopEditing);
  const buttons = editing
    ? [button("Palette speichern", "save", "btn primary", "Geänderte Positionen der Palette speichern (Enter)"), cancel, reset]
    : [
        button("Als Palette", "pallet", "btn primary", "Positionen als Palette der Mehrfachspannung zusammenfassen"),
        button("Sp. 2 gelaufen", "done", "btn", "Spannung 2 dieser Positionen von Hand als gelaufen markieren"),
        button("zurücknehmen", "undo", "link-button", "Markierung Spannung 2 von Hand zurücknehmen"),
        reset,
      ];
  return el(
    "div",
    { class: `lohn-s2${editing ? " editing" : ""}` },
    el(
      "div",
      { class: "lohn-s2-head" },
      el("strong", { text: editing ? `Palette ${editing.label} bearbeiten` : "Spannung 2 · Mehrfachspannung" }),
      el("span", {
        class: "muted",
        text: editing
          ? "Positionen tauschen, dazunehmen oder herausnehmen (2 bis 10). Eine Position von einer anderen Palette wird nach Rückfrage von dort herübergeholt."
          : "Bis zu 10 Positionen einer Palette eintragen, Lücken erlaubt (z. B. 6496, 6497, 6499). „Als Palette“: Das Programm …-02-… einer dieser Positionen zählt für alle, seine Laufzeit wird gleichmäßig verteilt. Eine Palette unten anklicken, um sie zu bearbeiten.",
      }),
    ),
    el("div", { class: "lohn-s2-row" }, el("div", { class: "lohn-s2-fields" }, ...fields), ...buttons, msg),
    palletList(d, (p) => {
      state.editPallet = p.id;
      state.draft = Array.from({ length: PALLET_FIELDS }, (_, i) => p.positions[i] ?? "");
      renderDetail();
      document.querySelector(".lohn-s2-fields input")?.focus();
    }),
  );
}

/** Rückfrage, wenn die bearbeitete Palette Positionen einer anderen Palette bekommt: ``true`` = herüberholen,
 *  ``false`` = nichts zu holen, ``null`` = abgebrochen. */
function confirmMove(d, editing, positions) {
  const lines = [];
  for (const other of d.pallets ?? []) {
    if (other.id === editing.id) continue;
    const taken = positions.filter((k) => other.positions.includes(k));
    if (!taken.length) continue;
    const rest = other.positions.length - taken.length;
    lines.push(`• ${taken.join(", ")} von Palette ${other.label}${rest < 2 ? ` – dort bleib${rest === 1 ? "t nur 1 Position, die Palette wird aufgelöst" : "t keine Position, die Palette wird aufgelöst"}` : ` (dort bleiben ${rest})`}`);
  }
  if (!lines.length) return false;
  return confirm(`Diese Positionen liegen schon auf einer anderen Palette und werden herübergeholt:\n\n${lines.join("\n")}\n\nFortfahren?`) ? true : null;
}

/** Paletten des Lohnauftrags mit Laufzeit der Spannung 2 und Anteil je Position; ✕ löst eine auf. */
function palletList(d, onEdit) {
  if (!d.pallets?.length) return null;
  return el(
    "div",
    { class: "lohn-pallets" },
    el("span", { class: "lohn-plan-label", text: "Paletten (Spannung 2):" }),
    ...d.pallets.map((p) => {
      const remove = el("button", { type: "button", class: "lohn-chip-x", text: "✕", title: "Palette auflösen", "aria-label": `Palette ${p.label} auflösen` });
      remove.addEventListener("click", async (e) => {
        e.stopPropagation();
        if (!confirm(`Palette ${p.label} auflösen?\n\nDie Laufzeit der Spannung 2 steht dann wieder nur bei der Position mit dem Programm.`)) return;
        try {
          await send("DELETE", `/api/contracts/${state.selected}/pallets/${p.id}`);
          await Promise.all([loadDetail(), loadList()]);
        } catch (err) {
          showError(err);
        }
      });
      const text = p.live
        ? `läuft auf ${p.live.machine}${p.live.progress != null ? ` · ${pct(p.live.progress)}` : ""}`
        : p.ran
          ? `${fmtDuration(p.running_s)} · je Position ${fmtDuration(p.share_running_s)} · ${p.parts} Durchgänge`
          : "Sp. 2 noch nicht gelaufen";
      const info = p.ran ? `Programm: ${p.programs.join(", ")}${p.cycle_s ? `\nØ ${fmtDuration(p.cycle_s)} je Durchgang` : ""}` : `Läuft ein Programm …-02-… einer dieser Positionen, zählt es für alle ${p.size}.`;
      const chip = el(
        "span",
        {
          class: `lohn-chip${p.ran ? " ran" : ""}${p.id === state.editPallet ? " editing" : ""}`,
          role: "button",
          tabindex: "0",
          title: `${info}\nKlicken zum Bearbeiten`,
          "aria-label": `Palette ${p.label} bearbeiten`,
        },
        el("strong", { text: p.label }),
        ` (${p.size}) · ${text}`,
        remove,
      );
      chip.addEventListener("click", () => onEdit(p));
      chip.addEventListener("keydown", (e) => {
        if (e.target === chip && (e.key === "Enter" || e.key === " ")) {
          e.preventDefault();
          onEdit(p);
        }
      });
      return chip;
    }),
  );
}

function progressCell(p) {
  return el(
    "span",
    { class: "lohn-progress-cell", title: "Spannung 1 = 50 %, Spannung 2 = 50 %" },
    bar(p.progress, "lohn-progress"),
    el("span", { class: "lohn-progress-pct", text: pct(p.progress) }),
  );
}

function renderDetail() {
  const box = $("detail");
  if (!detail) {
    box.hidden = true;
    return;
  }
  const c = detail.contract;
  const t = detail.totals;
  const max = Math.max(0, ...detail.positions.map((p) => p.running_s));
  const rows = detail.positions.filter(SHOWS[state.show].test).sort(SORTS[state.sort]);
  const perPart = detail.positions.filter((p) => p.part_complete);

  const edit = el("button", { type: "button", class: "btn", text: "Bearbeiten" });
  edit.addEventListener("click", () => openEditor(c));
  const close = el("button", { type: "button", class: "link-button", text: "Schließen" });
  close.addEventListener("click", () => {
    state.selected = null;
    detail = null;
    const url = new URL(location.href);
    url.searchParams.delete("id");
    history.replaceState(null, "", url);
    box.hidden = true;
    renderList();
  });

  const show = el(
    "select",
    { "aria-label": "Positionen anzeigen" },
    ...Object.entries(SHOWS).map(([value, s]) =>
      el("option", { value, text: `${s.label} (${detail.positions.filter(s.test).length})` }),
    ),
  );
  show.value = state.show;
  show.addEventListener("change", () => {
    state.show = show.value;
    renderDetail();
  });
  const sort = el(
    "select",
    { "aria-label": "Sortierung" },
    el("option", { value: "key", text: "nach Position" }),
    el("option", { value: "running", text: "nach Laufzeit" }),
    el("option", { value: "last", text: "zuletzt gelaufen zuerst" }),
  );
  sort.value = state.sort;
  sort.addEventListener("change", () => {
    state.sort = sort.value;
    renderDetail();
  });

  const head = ["Position", "Bezeichnung", "Status", "Sp. 1", "Sp. 2", "Palette", "Fortschritt", "Laufzeit", "Anteil", "Gestoppt", "Teile fertig", "Ø je Teil", "Läufe", "Maschinen", "Letzter Lauf"];
  const right = new Set(["Laufzeit", "Gestoppt", "Teile fertig", "Ø je Teil", "Läufe"]);
  const center = new Set(["Sp. 1", "Sp. 2"]);
  const titles = { "Sp. 1": "Spannung 1: läuft automatisch mit dem Programm …-01-… der Position", "Sp. 2": "Spannung 2 (Mehrfachspannung): von Hand als gelaufen markieren" };
  const table = el(
    "table",
    { class: "lohn-positions" },
    el("thead", {}, el("tr", {}, ...head.map((h) => el("th", { class: right.has(h) ? "r" : center.has(h) ? "c" : "", text: h, title: titles[h] })))),
    el(
      "tbody",
      {},
      rows.length ? null : el("tr", {}, el("td", { colspan: String(head.length), class: "muted", text: "Keine Positionen in dieser Auswahl." })),
      ...rows.map((p) => {
        const share = t.running_s ? p.running_s / t.running_s : 0;
        const tr = el(
          "tr",
          { class: p.ran ? "selectable" : started(p) ? "" : "lohn-idle", tabindex: p.ran ? "0" : null, title: p.ran ? `${p.key} öffnen` : null },
          el("td", {}, el("span", { class: "order-key", text: p.key })),
          el("td", { class: "wrap", text: p.title || "" }),
          el("td", {}, positionStatus(p)),
          el("td", { class: "c", text: p.setup1 ? "✓" : "—", title: p.setup1 ? "Programm der Spannung 1 gelaufen" : null }),
          el("td", { class: "c" }, setup2Switch(p)),
          el("td", { class: "lohn-pallet-cell wrap", text: p.pallet ? p.pallet.label : "" }),
          el("td", {}, progressCell(p)),
          el("td", {
            class: "r",
            text: p.ran ? fmtDuration(p.running_s) : "—",
            title: p.pallet?.ran ? `davon Spannung 2: ${fmtDuration(p.pallet.share_running_s)} (1/${p.pallet.size} der Palette ${p.pallet.label})` : null,
          }),
          el(
            "td",
            { class: "lohn-share", title: p.ran ? `${Math.round(share * 100)} % der Laufzeit des Auftrags` : null },
            p.ran ? el("span", { class: "lohn-bar", style: { width: `${max ? (p.running_s / max) * 100 : 0}%` } }) : null,
          ),
          el("td", { class: "r", text: p.stopped_s ? fmtDuration(p.stopped_s) : "—" }),
          el("td", { class: "r", text: p.ran ? String(p.parts) : "—" }),
          el("td", { class: "r", text: p.part_complete ? fmtDuration(p.part_run_s) : "—", title: p.ran && !p.part_complete ? "noch nicht jedes Programm vollständig gelaufen" : null }),
          el("td", { class: "r", text: p.ran ? String(p.runs) : "—" }),
          el("td", { text: machines(p.machines) }),
          el("td", { text: fmtDateTime(p.last_activity) }),
        );
        if (p.ran) {
          const open = () => openArticle(p.key, { onChanged: loadDetail });
          tr.addEventListener("click", open);
          tr.addEventListener("keydown", (e) => e.key === "Enter" && open());
        }
        return tr;
      }),
    ),
    el(
      "tfoot",
      {},
      el(
        "tr",
        {},
        el("td", { colspan: "3", text: `Summe ${t.positions} Positionen` }),
        el("td", { class: "c", text: `${t.setup1_done}` }),
        el("td", { class: "c", text: `${t.setup2_done}` }),
        el("td", { text: detail.pallets?.length ? `${detail.pallets.length} Pal.` : "" }),
        el("td", {}, progressCell({ progress: t.progress })),
        el("td", { class: "r", text: fmtDuration(t.running_s) }),
        el("td"),
        el("td", { class: "r", text: t.stopped_s ? fmtDuration(t.stopped_s) : "—" }),
        el("td", { class: "r", text: String(t.parts) }),
        el("td"),
        el("td", { class: "r", text: String(t.runs) }),
        el("td", { text: machines(t.machines) }),
        el("td", { text: fmtDateTime(t.last_activity) }),
      ),
    ),
  );

  const titleLine = [c.customer, c.title].filter(Boolean).join(" · ");
  box.replaceChildren(
    el(
      "div",
      { class: "section-head" },
      el("h2", { text: `Lohnauftrag ${c.number}` }),
      titleLine ? el("span", { class: "order-title", text: titleLine }) : null,
      el("span", { class: `order-status ${c.status}`, text: STATUS_LABELS[c.status] ?? c.status }),
      el("span", { class: "spacer" }),
      edit,
      close,
    ),
    el(
      "p",
      { class: "muted" },
      `NLC-Positionen ${c.first_pos} bis ${c.last_pos} (${t.positions}). Laufzeit = Programmläufe der Positionen, ohne die Zeit, in der ein Programm nur angewählt ist.`,
      c.note ? ` Bemerkung: ${c.note}` : "",
    ),
    el(
      "div",
      { class: "kpi-tiles" },
      tile("Laufzeit gesamt", fmtHours(t.running_s), detail.plan ? `kalkuliert ${fmtH(detail.plan.planned_s)}` : fmtDuration(t.running_s)),
      tile("Gestoppt / Fehler", fmtHours(t.stopped_s), "innerhalb der Läufe"),
      tile("Fortschritt", pct(t.progress), `Sp. 1: ${t.setup1_done} · Sp. 2: ${t.setup2_done} von ${t.positions} · ${t.positions_done} fertig`),
      tile("Sp. 1 fertig", String(t.setup1_done), `${t.setup1_done} von ${t.positions} Losteilen fertig`),
      tile("Sp. 2 fertig", String(t.setup2_done), `${t.setup2_done} von ${t.positions} Losteilen fertig`),
      tile(
        "Zeitraum",
        t.first_activity ? fmtDate(t.first_activity) : "—",
        t.last_activity ? `bis ${fmtDateTime(t.last_activity)}` : "noch kein Lauf",
      ),
    ),
    planBlock(detail),
    perPart.length
      ? el("p", { class: "muted lohn-note", text: `Ø je Teil: Summe der Ø-Laufzeiten aller Aufspannungen der Position (${perPart.length} Positionen vollständig gelaufen).` })
      : null,
    el(
      "div",
      { class: "lohn-tools" },
      el("label", { class: "lohn-check" }, "Anzeigen:", show),
      sort,
    ),
    palletTool(detail),
    el("div", { class: "table-wrap" }, table),
  );
  box.hidden = false;
}

// --- Anlegen / Bearbeiten ----------------------------------------------------------------------

function openEditor(c = null) {
  editing = c;
  $("editor-title").textContent = c ? `Lohnauftrag ${c.number} bearbeiten` : "Lohnauftrag anlegen";
  $("e-save").textContent = c ? "Speichern" : "Anlegen";
  $("e-number").value = c?.number ?? "";
  $("e-customer").value = c?.customer ?? "";
  $("e-title").value = c?.title ?? "";
  $("e-first").value = c?.first_pos ?? "";
  $("e-last").value = c?.last_pos ?? "";
  $("e-planned").value = c?.planned_h == null ? "" : String(c.planned_h).replace(".", ",");
  $("e-note").value = c?.note ?? "";
  $("e-closed").checked = c?.status === "closed";
  $("e-closed-wrap").hidden = !c;
  $("e-delete").hidden = !c;
  $("e-error").hidden = true;
  $("editor").showModal();
  $("e-number").focus();
}

async function save(e) {
  e.preventDefault();
  const body = {
    number: $("e-number").value,
    customer: $("e-customer").value,
    title: $("e-title").value,
    first_pos: $("e-first").value,
    last_pos: $("e-last").value,
    planned_h: $("e-planned").value,
    note: $("e-note").value,
    status: editing && $("e-closed").checked ? "closed" : "open",
  };
  try {
    const c = editing ? await send("PUT", `/api/contracts/${editing.id}`, body) : await send("POST", "/api/contracts", body);
    $("editor").close();
    if (!editing && state.status === "closed") {
      state.status = "open";
      saveStatus();
      syncFilters();
    }
    await loadList();
    await select(c.id, !editing);
  } catch (err) {
    $("e-error").textContent = err.message;
    $("e-error").hidden = false;
  }
}

async function remove() {
  if (!editing) return;
  if (!confirm(`Lohnauftrag ${editing.number} löschen?\n\nDie Positionen ${editing.first_pos} bis ${editing.last_pos} und ihre Laufzeiten bleiben als Artikel erhalten.`)) return;
  try {
    await send("DELETE", `/api/contracts/${editing.id}`);
    $("editor").close();
    if (state.selected === editing.id) {
      state.selected = null;
      detail = null;
      $("detail").hidden = true;
    }
    await loadList();
  } catch (err) {
    $("e-error").textContent = err.message;
    $("e-error").hidden = false;
  }
}

// --- Start ---------------------------------------------------------------------------------------

function syncFilters() {
  for (const b of $("status").querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.status === state.status));
}

async function main() {
  await loadMeta();
  for (const b of $("status").querySelectorAll("button")) {
    b.addEventListener("click", () => {
      state.status = b.dataset.status;
      saveStatus();
      syncFilters();
      renderList();
    });
  }
  $("add").addEventListener("click", () => openEditor());
  $("editor-form").addEventListener("submit", save);
  $("e-cancel").addEventListener("click", () => $("editor").close());
  $("e-delete").addEventListener("click", remove);
  syncFilters();
  await loadList();
  const id = Number(new URLSearchParams(location.search).get("id"));
  if (id && contracts.some((c) => c.id === id)) await select(id, false);
  setInterval(async () => {
    if (document.querySelector("dialog[open]")) return;
    await loadList();
    await loadDetail();
  }, REFRESH_MS);
}

main().catch(showError);
