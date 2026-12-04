"""API für die Seite „Lohnfertigung“: Lohnaufträge anlegen, bearbeiten, löschen und ihre Laufzeit je
NLC-Position auswerten (``contracts``)."""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.responses import Response

from . import contracts
from .orders_api import active_orders

if TYPE_CHECKING:
    from .main import AppContext

router = APIRouter(prefix="/api/contracts")
log = logging.getLogger(__name__)


def _ctx(request: Request) -> AppContext:
    return request.app.state.ctx


@router.get("")
def list_contracts(request: Request) -> dict[str, Any]:
    ctx = _ctx(request)
    return {"now": time.time(), "contracts": contracts.list_contracts(ctx.db, active_orders(ctx))}


@router.post("", status_code=201)
def create_contract(request: Request, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    ctx = _ctx(request)
    try:
        contract = contracts.create(ctx.db, payload)
    except contracts.ContractError as exc:
        raise HTTPException(400, str(exc)) from None
    log.info("Lohnauftrag %s angelegt (Positionen %d–%d)", contract["number"], contract["first_pos"], contract["last_pos"])
    return contract


@router.get("/{contract_id}")
def get_contract(request: Request, contract_id: int) -> dict[str, Any]:
    ctx = _ctx(request)
    result = contracts.detail(ctx.db, contract_id, ctx.tz, active_orders(ctx))
    if result is None:
        raise HTTPException(404, "Unbekannter Lohnauftrag")
    return {"now": time.time(), **result}


@router.put("/{contract_id}")
def update_contract(request: Request, contract_id: int, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    ctx = _ctx(request)
    try:
        contract = contracts.update(ctx.db, contract_id, payload)
    except contracts.ContractError as exc:
        raise HTTPException(400, str(exc)) from None
    if contract is None:
        raise HTTPException(404, "Unbekannter Lohnauftrag")
    return contract


@router.put("/{contract_id}/setup2")
def mark_setup2(request: Request, contract_id: int, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Spannung 2 (Mehrfachspannung) von Hand: ``{"positions": ["6496", …], "done": true}`` oder mit
    ``"first"``/``"last"`` für einen Bereich."""
    ctx = _ctx(request)
    keys = payload.get("positions")
    if keys is None:
        try:
            first, last = int(str(payload.get("first")).strip()), int(str(payload.get("last") or payload.get("first")).strip())
        except ValueError:
            raise HTTPException(400, "Bitte die Positionen von … bis eintragen, z. B. 6496 bis 6500.") from None
        if last < first:
            raise HTTPException(400, "Die letzte Position muss gleich oder größer als die erste sein.")
        keys = [str(n) for n in range(first, last + 1)]
    if not isinstance(keys, list):
        raise HTTPException(400, "positions: Liste der Positionen erwartet.")
    try:
        result = contracts.mark_setup2(ctx.db, contract_id, keys, bool(payload.get("done", True)))
    except contracts.ContractError as exc:
        raise HTTPException(400, str(exc)) from None
    if result is None:
        raise HTTPException(404, "Unbekannter Lohnauftrag")
    log.info("Spannung 2 %s: %s", "gelaufen" if result["done"] else "zurückgenommen", ", ".join(result["positions"]))
    return result


@router.post("/{contract_id}/pallets", status_code=201)
def add_pallet(request: Request, contract_id: int, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Palette der Mehrfachspannung: ``{"positions": ["6496", "6497", "6499"]}`` (höchstens 10)."""
    ctx = _ctx(request)
    try:
        pallet = contracts.add_pallet(ctx.db, contract_id, payload.get("positions"))
    except contracts.ContractError as exc:
        raise HTTPException(400, str(exc)) from None
    if pallet is None:
        raise HTTPException(404, "Unbekannter Lohnauftrag")
    log.info("Palette %s angelegt", pallet["label"])
    return pallet


@router.put("/{contract_id}/pallets/{pallet_id}")
def update_pallet(request: Request, contract_id: int, pallet_id: int, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Positionen einer Palette ändern: ``{"positions": [...], "move": true}`` holt Positionen von
    anderen Paletten herüber (ohne ``move`` ist das ein Fehler)."""
    ctx = _ctx(request)
    try:
        pallet = contracts.update_pallet(ctx.db, contract_id, pallet_id, payload.get("positions"), bool(payload.get("move")))
    except contracts.ContractError as exc:
        raise HTTPException(400, str(exc)) from None
    if pallet is None:
        raise HTTPException(404, "Unbekannte Palette")
    log.info("Palette %s geändert%s", pallet["label"], f", herübergeholt: {', '.join(pallet['moved'])}" if pallet["moved"] else "")
    return pallet


@router.delete("/{contract_id}/pallets/{pallet_id}", status_code=204)
def delete_pallet(request: Request, contract_id: int, pallet_id: int) -> Response:
    ctx = _ctx(request)
    if not contracts.delete_pallet(ctx.db, contract_id, pallet_id):
        raise HTTPException(404, "Unbekannte Palette")
    return Response(status_code=204)


@router.delete("/{contract_id}", status_code=204)
def delete_contract(request: Request, contract_id: int) -> Response:
    """Nur die Klammer entfernen: Die Positionen (Aufträge) und ihre Laufzeiten bleiben."""
    ctx = _ctx(request)
    contract = ctx.db.contract_order(contract_id)
    if contract is None:
        raise HTTPException(404, "Unbekannter Lohnauftrag")
    ctx.db.delete_contract_order(contract_id)
    log.info("Lohnauftrag %s entfernt", contract["number"])
    return Response(status_code=204)
