"""Lohnaufträge: ein Auftrag des Kunden, der eine Reihe von NLC-Positionen sammelt.

Lohnfertigungsprogramme heißen wie unsere eigenen (``26-6496-01-01``), nur ist die Nummer die
vierstellige NLC-Position statt unserer fünfstelligen Auftragsnummer. Jede Position ist darum schon
ein eigener Auftrag (Schlüssel ``6496``) mit Laufzeit, Ø-Zeit je Teil und fertigen Teilen.

Ein Lohnauftrag fasst die Positionen ``first_pos`` bis ``last_pos`` zusammen, z. B. Auftrag 6012 von
Hinteregger mit den Positionen 6496 bis 6538: Jedes Programm, dessen Nummer in diesem Bereich liegt,
zählt zum Lohnauftrag – auch eines, das erst später läuft. Die Bereiche zweier Lohnaufträge dürfen sich
nicht überschneiden. Reine Laufzeitauswertung: je Position und als Summe des ganzen Auftrags.

Fortschritt je Position: Spannung 1 zählt 50 %, Spannung 2 die anderen 50 %. Spannung 1 gilt als
gelaufen, sobald ein Programm ``…-01-…`` der Position lief. Spannung 2 läuft als Mehrfachspannung (mehrere
NLC-Positionen auf einer Palette, ein Programm), darum wird sie je Position von Hand als gelaufen markiert
(``contract_setup_marks``); lief doch ein Programm ``…-02-…`` der Position, zählt sie automatisch.

Paletten (``contract_pallets``): Das Programm der Mehrfachspannung trägt die Nummer einer Position
(``26-6496-02-01`` für die Positionen 6496, 6497, 6499 auf einer Palette, auch mit Lücken; höchstens 10).
Ist die Palette angelegt, wird
die Laufzeit dieses Programms gleichmäßig auf ihre Positionen verteilt, jede bekommt die fertigen Teile
der Palette, und Spannung 2 gilt für alle als gelaufen, sobald das Programm lief.

Kalkulation (``plan``): Mit kalkulierten Stunden vergleicht der Lohnauftrag die Laufzeit mit der
Kalkulation (Zeit verbraucht) und mit dem Fortschritt des Auftrags (Ø-Fortschritt der Positionen).
Bei gleichem Tempo ergibt sich die Hochrechnung = Laufzeit ÷ Fortschritt.
"""

from __future__ import annotations

import time
from typing import Any
from zoneinfo import ZoneInfo

from . import orders
from .db import Database

POSITION_MIN, POSITION_MAX = 1000, 9999  # Lohnfertigung: immer vierstellig
SPAN_MAX = 1000  # höchstens so viele Positionen je Lohnauftrag (Schutz vor Tippfehlern)
NUMBER_MAX, CUSTOMER_MAX, TITLE_MAX, NOTE_MAX = 20, 80, 120, 500
PLANNED_MAX_H = 100_000.0
MULTI_SETUP = 2  # Spannung 2: Mehrfachspannung, von Hand als gelaufen markiert
SETUP_SHARE = 0.5  # Anteil je Spannung am Fortschritt einer Position
ON_PLAN_TOLERANCE = 0.05  # Hochrechnung bis 5 % über/unter der Kalkulation gilt als „im Plan“
STATUSES = ("open", "closed")


class ContractError(ValueError):
    """Ungültige Eingabe (Text für die Oberfläche)."""


def _text(payload: dict[str, Any], key: str, label: str, maximum: int, current: str = "") -> str:
    value = payload.get(key, current)
    text = "" if value is None else str(value).strip()
    if len(text) > maximum:
        raise ContractError(f"{label}: höchstens {maximum} Zeichen.")
    return text


def _position(value: Any, label: str) -> int:
    text = "" if value is None else str(value).strip()
    if not text.isdigit() or not POSITION_MIN <= int(text) <= POSITION_MAX:
        raise ContractError(f"{label}: bitte eine vierstellige Positionsnummer eintragen, z. B. 6496.")
    return int(text)


def _hours(value: Any) -> float | None:
    """Kalkulierte Stunden mit Dezimalkomma (``80``, ``12,5``); leer = keine Kalkulation."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    text = str(value).strip().lower().removesuffix("h").strip().replace(" ", "")
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    try:
        hours = float(text)
    except ValueError:
        raise ContractError("Kalkulierte Stunden: bitte eine Zahl eintragen, z. B. 80 oder 12,5.") from None
    if not 0 < hours <= PLANNED_MAX_H:
        raise ContractError(f"Kalkulierte Stunden: bitte eine Zahl über 0 bis {PLANNED_MAX_H:,.0f} eintragen.".replace(",", "."))
    return round(hours, 2)


def validate(db: Database, payload: dict[str, Any], current: dict[str, Any] | None = None) -> dict[str, Any]:
    """Felder für ``db.add_contract_order``/``update_contract_order``; beim Bearbeiten bleibt ein
    fehlender Schlüssel beim bisherigen Wert."""
    current = current or {}
    number = _text(payload, "number", "Auftragsnummer", NUMBER_MAX, current.get("number", ""))
    if not number:
        raise ContractError("Bitte die Auftragsnummer eintragen, z. B. 6012.")
    first = _position(payload.get("first_pos", current.get("first_pos")), "Erste Position")
    last = _position(payload.get("last_pos", current.get("last_pos")), "Letzte Position")
    if last < first:
        raise ContractError("Die letzte Position muss gleich oder größer als die erste sein.")
    if last - first + 1 > SPAN_MAX:
        raise ContractError(f"Höchstens {SPAN_MAX} Positionen je Lohnauftrag – Bereich prüfen.")
    status = payload.get("status", current.get("status", "open"))
    if status not in STATUSES:
        raise ContractError("Status: offen oder abgeschlossen.")
    for other in db.contract_orders():
        if other["id"] == current.get("id"):
            continue
        if other["number"].upper() == number.upper():
            raise ContractError(f"Den Lohnauftrag {number} gibt es schon.")
        if first <= other["last_pos"] and other["first_pos"] <= last:
            lo, hi = max(first, other["first_pos"]), min(last, other["last_pos"])
            span = f"{lo}" if lo == hi else f"{lo} bis {hi}"
            raise ContractError(f"Position {span} gehört schon zum Lohnauftrag {other['number']}.")
    return {
        "number": number,
        "customer": _text(payload, "customer", "Kunde", CUSTOMER_MAX, current.get("customer", "")),
        "title": _text(payload, "title", "Bezeichnung", TITLE_MAX, current.get("title", "")),
        "first_pos": first,
        "last_pos": last,
        "planned_h": _hours(payload["planned_h"]) if "planned_h" in payload else current.get("planned_h"),
        "note": _text(payload, "note", "Bemerkung", NOTE_MAX, current.get("note", "")),
        "status": status,
    }


def create(db: Database, payload: dict[str, Any], now: float | None = None) -> dict[str, Any]:
    fields = validate(db, payload)
    contract_id = db.add_contract_order(fields, time.time() if now is None else now)
    return db.contract_order(contract_id)


def update(db: Database, contract_id: int, payload: dict[str, Any], now: float | None = None) -> dict[str, Any] | None:
    current = db.contract_order(contract_id)
    if current is None:
        return None
    db.update_contract_order(contract_id, validate(db, payload, current), time.time() if now is None else now)
    return db.contract_order(contract_id)


def positions(contract: dict[str, Any]) -> list[str]:
    """Auftragsschlüssel der Positionen: ``6496`` … ``6538``."""
    return [str(n) for n in range(contract["first_pos"], contract["last_pos"] + 1)]


def is_position(order_key: str) -> bool:
    """Lohnfertigung? Jede vierstellige Nummer ist eine NLC-Position, alles darüber ein eigener Artikel
    (darum zeigt die Artikelliste vierstellige Nummern nicht)."""
    return order_key.isdigit() and len(order_key) == 4


def contract_of(db: Database, order_key: str) -> dict[str, Any] | None:
    """Lohnauftrag, zu dem ein Auftrag (eine NLC-Position) gehört."""
    if not is_position(order_key):
        return None
    number = int(order_key)
    return next((c for c in db.contract_orders() if c["first_pos"] <= number <= c["last_pos"]), None)


# --- Auswertung ------------------------------------------------------------------------------


def _ran(row: dict[str, Any] | None) -> bool:
    return bool(row) and (row["runs"] > 0 or row["running_s"] + row["stopped_s"] > 0)


def pallet_members(pallet: dict[str, Any]) -> list[str]:
    return list(pallet["positions"])


def pallet_label(keys: list[str]) -> str:
    """Positionen kurz: ``6496–6499, 6502, 6505–6506`` (Lücken bleiben sichtbar)."""
    numbers = sorted(int(k) for k in keys)
    runs: list[list[int]] = []
    for n in numbers:
        if runs and n == runs[-1][-1] + 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    return ", ".join(f"{r[0]}–{r[-1]}" if len(r) > 1 else f"{r[0]}" for r in runs)


def _is_setup2(program: str | None) -> bool:
    code = orders.parse_program(program)
    return code is not None and code.kind == "order" and code.setup == MULTI_SETUP


_FIELDS = ("running_s", "stopped_s", "runs", "parts", "first_activity", "last_activity", "machines", "setups")


def _blank() -> dict[str, Any]:
    return {"running_s": 0.0, "stopped_s": 0.0, "runs": 0, "parts": 0, "first_activity": None,
            "last_activity": None, "machines": [], "setups": []}


def _effective(
    db: Database, keys: list[str], order_rows: dict[str, dict[str, Any]], pallets: list[dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Zahlen je Position, bei Paletten der Mehrfachspannung umverteilt: Die Spannung 2 einer Palette
    läuft als ein Programm mit der Nummer einer Position (``26-6496-02-01`` für 6496 bis 6499). Ihre
    Laufzeit wird gleichmäßig auf die Positionen der Palette verteilt; jede Position bekommt die
    fertigen Teile der Palette und gilt in Spannung 2 als gelaufen, sobald das Programm lief.
    ``pallet`` je Position: die Palette mit Laufzeit der Spannung 2 und Anteil je Position."""
    eff: dict[str, dict[str, Any]] = {}
    for key in keys:
        row = order_rows.get(key)
        e = {f: row[f] for f in _FIELDS} if row else _blank()
        e["machines"], e["setups"], e["pallet"] = list(e["machines"]), list(e["setups"]), None
        eff[key] = e
    wanted = set(keys)
    groups = [(p, [k for k in pallet_members(p) if k in wanted]) for p in pallets]
    groups = [(p, members) for p, members in groups if members]
    if not groups:
        return eff
    member_keys = {k for _, members in groups for k in members}
    totals = [r for r in db.program_state_totals(sorted(member_keys), orders.RUN_TIME_STATES) if _is_setup2(r["program"])]
    finished = [r for r in db.order_program_finished() if r["order_key"] in member_keys and _is_setup2(r["program"])]
    for pallet, members in groups:
        inside = set(members)
        rows = [r for r in totals if r["order_key"] in inside]
        running = sum(r["seconds"] or 0.0 for r in rows if r["state"] == "RUNNING")
        stopped = sum(r["seconds"] or 0.0 for r in rows if r["state"] != "RUNNING")
        for r in rows:  # Spannung 2 aus der Position mit dem Programm herausnehmen …
            field = "running_s" if r["state"] == "RUNNING" else "stopped_s"
            eff[r["order_key"]][field] -= r["seconds"] or 0.0
        # fertige Teile der Palette: fertige Läufe ihres letzten Programms der Spannung 2
        counts: dict[tuple[int, str], int] = {}
        for r in finished:
            if r["order_key"] in inside:
                code = orders.parse_program(r["program"])
                rank = (code.program, code.name)
                counts[rank] = counts.get(rank, 0) + (r["finished"] or 0)
        parts = counts[max(counts)] if counts else 0
        n = len(members)
        info = {
            "id": pallet["id"], "positions": members, "label": pallet_label(members), "size": n,
            "ran": bool(rows), "running_s": running, "stopped_s": stopped, "share_running_s": running / n,
            "programs": sorted({orders.program_name(r["program"]) for r in rows}), "parts": parts,
        }
        first = min((r["first"] for r in rows if r["first"] is not None), default=None)
        last = max((r["last"] for r in rows if r["last"] is not None), default=None)
        for key in members:  # … und gleichmäßig auf alle Positionen der Palette verteilen
            e = eff[key]
            e["running_s"] += running / n
            e["stopped_s"] += stopped / n
            e["pallet"] = info
            if rows:
                e["parts"] = parts
                e["setups"] = sorted({*e["setups"], MULTI_SETUP})
                e["machines"] = sorted({*e["machines"], *(r["machine_id"] for r in rows)})
                e["first_activity"] = min(v for v in (e["first_activity"], first) if v is not None)
                e["last_activity"] = max(v for v in (e["last_activity"], last) if v is not None)
    return eff


def progress(
    key: str, row: dict[str, Any] | None, marks: dict[str, float], live: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    """Fortschritt einer Position: Spannung 1 und 2 je 50 %. ``setup2_auto``: ein Programm der
    Spannung 2 lief – der Position selbst oder ihrer Palette (dann zählt sie ohne Markierung).
    ``live``: Das Programm der Spannung 2 (der Position oder ihrer Palette) läuft gerade; dann ist
    Spannung 2 noch nicht fertig, sondern zählt mit dem Fortschritt des Programms wie in der
    Live-Ansicht (``setup2_live``, 0 bis 1). Eine Markierung von Hand gilt weiter als gelaufen."""
    setups = set(row["setups"]) if row else set()
    setup1 = 1 in setups
    manual = key in marks
    running = None if manual or not live else max((a.get("progress") or 0.0) for a in live)
    auto = MULTI_SETUP in setups and running is None
    setup2 = auto or manual
    share2 = 1.0 if setup2 else (running or 0.0)
    return {
        "setup1": setup1,
        "setup2": setup2,
        "setup2_auto": auto,
        "setup2_live": running,
        "setup2_marked_at": marks.get(key),
        "progress": SETUP_SHARE * setup1 + SETUP_SHARE * share2,
    }


def live_setup2(
    keys: list[str], pallets: list[dict[str, Any]], active: dict[str, list[dict[str, Any]]] | None
) -> dict[str, list[dict[str, Any]]]:
    """Positionen, deren Spannung 2 gerade läuft: das Programm ``…-02-…`` der Position selbst oder
    eines Mitglieds ihrer Palette (dann läuft sie für alle Positionen der Palette)."""
    running = {k: [a for a in (active or {}).get(k, []) if _is_setup2(a.get("program"))] for k in keys}
    running = {k: v for k, v in running.items() if v}
    for pallet in pallets:
        members = pallet_members(pallet)
        entries = [a for k in members for a in (active or {}).get(k, []) if _is_setup2(a.get("program"))]
        if entries:
            for k in members:
                if k in keys:
                    running[k] = entries
    return running


def _totals(rows: list[dict[str, Any]], total: int, steps: list[dict[str, Any]]) -> dict[str, Any]:
    ran = [r for r in rows if _ran(r)]
    first = [r["first_activity"] for r in ran if r["first_activity"] is not None]
    last = [r["last_activity"] for r in ran if r["last_activity"] is not None]
    return {
        "positions": total,
        "positions_run": len(ran),
        "running_s": sum(r["running_s"] for r in ran),
        "stopped_s": sum(r["stopped_s"] for r in ran),
        "runs": sum(r["runs"] for r in ran),
        "parts": sum(r["parts"] for r in ran),
        "first_activity": min(first, default=None),
        "last_activity": max(last, default=None),
        "machines": sorted({m for r in ran for m in r["machines"]}),
        "setup1_done": sum(s["setup1"] for s in steps),
        "setup2_done": sum(s["setup2"] for s in steps),
        "positions_done": sum(s["progress"] >= 1 for s in steps),
        "progress": sum(s["progress"] for s in steps) / total if total else 0.0,
    }


def _evaluate(
    db: Database, keys: list[str], order_rows: dict[str, dict[str, Any]], pallets: list[dict[str, Any]],
    marks: dict[str, float], live: dict[str, list[dict[str, Any]]] | None = None,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Zahlen je Position (mit Paletten umverteilt), Fortschritt je Position und Summen des Auftrags.
    ``live``: Positionen, deren Spannung 2 gerade läuft (``live_setup2``)."""
    eff = _effective(db, keys, order_rows, pallets)
    live = live or {}
    steps = [progress(k, eff[k], marks, live.get(k)) for k in keys]
    return eff, steps, _totals([eff[k] for k in keys], len(keys), steps)


def plan(contract: dict[str, Any], totals: dict[str, Any]) -> dict[str, Any] | None:
    """Laufzeit gegen Kalkulation. ``time``: Anteil der kalkulierten Stunden, der verbraucht ist;
    ``progress``: Fortschritt des Auftrags (Spannung 1 und 2 je 50 % je Position); ``forecast_s``: Hochrechnung bei gleichem
    Tempo; ``verdict``: ``over`` (über der Kalkulation), ``on`` (im Plan), ``under`` oder ``open``
    (noch keine Position gelaufen). None ohne Kalkulation."""
    if not contract.get("planned_h"):
        return None
    planned_s = contract["planned_h"] * 3600
    running = totals["running_s"]
    done = totals["progress"]
    forecast = running / done if done else None
    if forecast is None:
        verdict = "open"
    elif forecast > planned_s * (1 + ON_PLAN_TOLERANCE):
        verdict = "over"
    elif forecast < planned_s * (1 - ON_PLAN_TOLERANCE):
        verdict = "under"
    else:
        verdict = "on"
    return {
        "planned_s": planned_s,
        "time": running / planned_s,
        "progress": done,
        "remaining_s": planned_s - running,  # negativ: Kalkulation schon überschritten
        "forecast_s": forecast,
        "forecast_diff_s": forecast - planned_s if forecast is not None else None,
        "planned_per_position_s": planned_s / totals["positions"] if totals["positions"] else None,
        # gelaufen je fertige Position: Laufzeit ÷ (Fortschritt × Positionen)
        "run_per_position_s": running / (done * totals["positions"]) if done else None,
        "verdict": verdict,
    }


def list_contracts(db: Database, active: dict[str, list[dict[str, Any]]] | None = None) -> list[dict[str, Any]]:
    """Alle Lohnaufträge mit den Summen ihrer Positionen; ``active``: laufende Aufträge (live)."""
    contracts = db.contract_orders()
    if not contracts:
        return []
    order_rows = {o["key"]: o for o in orders.list_orders(db) if o["kind"] == "order"}
    marks = db.setup_marks(MULTI_SETUP)
    pallets = db.contract_pallets()
    active = active or {}
    result = []
    for contract in contracts:
        keys = positions(contract)
        _, _, totals = _evaluate(db, keys, order_rows, pallets, marks, live_setup2(keys, pallets, active))
        result.append({
            **contract,
            "totals": totals,
            "plan": plan(contract, totals),
            "active": [{**a, "position": k} for k in keys for a in active.get(k, [])],
        })
    return result


def _setup_parts(info: dict[str, Any] | None) -> tuple[float, bool, float, bool]:
    """Ø-Zeit je Teil aus dem Auftragsdetail, getrennt: (ohne Spannung 2, vollständig, Spannung 2,
    vollständig). Ohne Aufspannung gilt die Zeit als unvollständig."""
    setups = [s for s in (info or {}).get("setups", []) if not s["fixture"]]
    own = [s for s in setups if s["setup"] != MULTI_SETUP]
    two = [s for s in setups if s["setup"] == MULTI_SETUP]
    return (
        sum(s["part_run_s"] for s in own), bool(own) and all(s["part_complete"] for s in own),
        sum(s["part_run_s"] for s in two), bool(two) and all(s["part_complete"] for s in two),
    )


def detail(
    db: Database, contract_id: int, tz: ZoneInfo, active: dict[str, list[dict[str, Any]]] | None = None
) -> dict[str, Any] | None:
    """Lohnauftrag mit einer Zeile je Position (auch Positionen, die noch nie liefen) und seinen Paletten."""
    contract = db.contract_order(contract_id)
    if contract is None:
        return None
    active = active or {}
    keys = positions(contract)
    wanted = set(keys)
    order_rows = {o["key"]: o for o in orders.list_orders(db) if o["key"] in wanted and o["kind"] == "order"}
    pallets = [p for p in db.contract_pallets() if any(k in wanted for k in pallet_members(p))]
    live = live_setup2(keys, pallets, active)
    eff, steps, totals = _evaluate(db, keys, order_rows, pallets, db.setup_marks(MULTI_SETUP), live)
    infos = {k: orders.order_detail(db, k, tz) for k, o in order_rows.items() if _ran(o)}
    # Ø-Zeit der Spannung 2 je Palette (ein Durchgang der ganzen Palette), verteilt auf ihre Positionen
    cycles: dict[int, tuple[float, bool]] = {}
    for p in pallets:
        parts = [_setup_parts(infos.get(k)) for k in pallet_members(p) if k in infos]
        parts = [x for x in parts if x[2] or x[3]]
        cycles[p["id"]] = (sum(x[2] for x in parts), bool(parts) and all(x[3] for x in parts))
    rows = []
    for key, step in zip(keys, steps):
        order = order_rows.get(key)
        e = eff[key]
        row: dict[str, Any] = {
            "key": key,
            "exists": order is not None,
            "title": order["title"] if order else "",
            "status": order["status"] if order else None,
            **{f: e[f] for f in (*_FIELDS, "pallet")},
            "programs": order["programs"] if order else 0,
            "part_run_s": None,
            "part_complete": False,
            # läuft die Palette, läuft die Position mit (Programm steht bei der Position mit der Nummer)
            "active": active.get(key) or live.get(key, []),
            **step,
        }
        if e["pallet"] is not None:
            own_s, own_ok, _, _ = _setup_parts(infos.get(key))
            cycle_s, cycle_ok = cycles[e["pallet"]["id"]]
            row["part_run_s"] = own_s + cycle_s / e["pallet"]["size"]
            row["part_complete"] = own_ok and cycle_ok
        elif infos.get(key) is not None:
            own = infos[key]["totals"]
            row["part_run_s"], row["part_complete"] = own["part_run_s"], own["part_complete"]
        row["ran"] = _ran(e)
        rows.append(row)
    pallet_rows = []
    for p in pallets:
        info = next((eff[k]["pallet"] for k in pallet_members(p) if k in eff and eff[k]["pallet"]), None) or {}
        cycle_s, cycle_ok = cycles[p["id"]]
        running = next((live[k] for k in pallet_members(p) if k in live), None)
        pallet_rows.append({
            **p, **info, "label": pallet_label(pallet_members(p)), "size": len(pallet_members(p)),
            "cycle_s": cycle_s if cycle_ok else None,
            "live": running[0] if running else None,  # läuft gerade: Maschine, Zustand, Fortschritt
        })
    return {"contract": contract, "totals": totals, "plan": plan(contract, totals), "positions": rows, "pallets": pallet_rows}


def mark_setup2(db: Database, contract_id: int, keys: list[Any], done: bool, now: float | None = None) -> dict[str, Any] | None:
    """Spannung 2 der Positionen ``keys`` von Hand als gelaufen markieren (``done``) oder zurücknehmen.
    Nur Positionen des Lohnauftrags."""
    contract = db.contract_order(contract_id)
    if contract is None:
        return None
    wanted = [str(k).strip() for k in keys]
    if not wanted:
        raise ContractError("Keine Position gewählt.")
    allowed = set(positions(contract))
    outside = [k for k in wanted if k not in allowed]
    if outside:
        raise ContractError(
            f"Position {', '.join(outside[:5])} gehört nicht zum Lohnauftrag {contract['number']} "
            f"({contract['first_pos']} bis {contract['last_pos']})."
        )
    db.set_setup_marks(wanted, MULTI_SETUP, bool(done), time.time() if now is None else now)
    return {"positions": wanted, "done": bool(done)}


PALLET_MAX = 10  # Positionen je Palette (Felder in der Oberfläche)


def _positions(values: Any) -> list[str]:
    """Positionen aus einer Liste (leere Felder zählen nicht), doppelte nur einmal."""
    if not isinstance(values, list):
        raise ContractError("Bitte die Positionen der Palette eintragen, z. B. 6496, 6497, 6499.")
    keys: list[str] = []
    for value in values:
        if value is None or not str(value).strip():
            continue
        key = str(_position(value, "Position"))
        if key not in keys:
            keys.append(key)
    return sorted(keys, key=int)


def _pallet_keys(contract: dict[str, Any], values: Any) -> list[str]:
    """Positionen einer Palette prüfen: 2 bis 10, alle aus dem Lohnauftrag."""
    keys = _positions(values)
    if len(keys) < 2:
        raise ContractError("Eine Palette braucht mindestens 2 Positionen, z. B. 6496 und 6497.")
    if len(keys) > PALLET_MAX:
        raise ContractError(f"Höchstens {PALLET_MAX} Positionen je Palette.")
    outside = [k for k in keys if not contract["first_pos"] <= int(k) <= contract["last_pos"]]
    if outside:
        raise ContractError(
            f"Position {', '.join(outside)} gehört nicht zum Lohnauftrag {contract['number']} "
            f"({contract['first_pos']} bis {contract['last_pos']})."
        )
    return keys


def _taken(db: Database, keys: list[str], skip: int | None = None) -> list[tuple[dict[str, Any], list[str]]]:
    """Andere Paletten (ohne ``skip``), auf denen schon Positionen aus ``keys`` liegen."""
    return [
        (other, taken)
        for other in db.contract_pallets()
        if other["id"] != skip and (taken := [k for k in keys if k in other["positions"]])
    ]


def _taken_error(other: dict[str, Any], taken: list[str]) -> ContractError:
    return ContractError(f"Position {', '.join(taken)} liegt schon auf der Palette {pallet_label(other['positions'])}.")


def add_pallet(db: Database, contract_id: int, values: Any, now: float | None = None) -> dict[str, Any] | None:
    """Palette der Mehrfachspannung anlegen: Diese Positionen (auch mit Lücken, z. B. 6496, 6497, 6499)
    laufen in Spannung 2 zusammen. Nur Positionen des Lohnauftrags, keine Position auf zwei Paletten."""
    contract = db.contract_order(contract_id)
    if contract is None:
        return None
    keys = _pallet_keys(contract, values)
    for other, taken in _taken(db, keys):
        raise _taken_error(other, taken)
    pallet_id = db.add_contract_pallet(keys, time.time() if now is None else now)
    return {"id": pallet_id, "positions": keys, "label": pallet_label(keys)}


def _contract_pallet(db: Database, contract: dict[str, Any], pallet_id: int) -> dict[str, Any] | None:
    pallet = next((p for p in db.contract_pallets() if p["id"] == pallet_id), None)
    if pallet is None or not any(contract["first_pos"] <= int(k) <= contract["last_pos"] for k in pallet["positions"]):
        return None
    return pallet


def update_pallet(db: Database, contract_id: int, pallet_id: int, values: Any, move: bool = False) -> dict[str, Any] | None:
    """Positionen einer Palette ändern (Losteile tauschen, dazunehmen, herausnehmen). Liegt eine Position
    schon auf einer anderen Palette, wird sie nur mit ``move`` von dort herübergeholt; bleibt die andere
    Palette dabei mit weniger als 2 Positionen zurück, wird sie aufgelöst."""
    contract = db.contract_order(contract_id)
    if contract is None or _contract_pallet(db, contract, pallet_id) is None:
        return None
    keys = _pallet_keys(contract, values)
    taken = _taken(db, keys, skip=pallet_id)
    if taken and not move:
        raise _taken_error(*taken[0])
    others = {other["id"]: [k for k in other["positions"] if k not in keys] for other, _ in taken}
    db.update_contract_pallet(pallet_id, keys, others)
    return {
        "id": pallet_id,
        "positions": keys,
        "label": pallet_label(keys),
        "moved": [k for _, t in taken for k in t],
        "dissolved": [pallet_label(o["positions"]) for o, _ in taken if len(others[o["id"]]) < 2],
    }


def delete_pallet(db: Database, contract_id: int, pallet_id: int) -> bool:
    """Palette auflösen (nur eine des Lohnauftrags); die Laufzeit bleibt dann bei der Position mit dem Programm."""
    contract = db.contract_order(contract_id)
    if contract is None or _contract_pallet(db, contract, pallet_id) is None:
        return False
    return db.delete_contract_pallet(pallet_id)
