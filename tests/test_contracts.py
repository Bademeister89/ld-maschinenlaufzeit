"""Lohnaufträge: NLC-Positionen 6496 bis 6538 unter einem Auftrag sammeln, Laufzeit je Position."""

import pytest
from fastapi.testclient import TestClient

from app.config import MachineConfig, Settings
from app.main import create_app

from .conftest import feed, snap

HINTEREGGER = {"number": "6012", "customer": "Hinteregger", "title": "Einsätze AS", "first_pos": "6496", "last_pos": "6538"}


def run_part(col, t0, program, run_s):
    feed(col, (t0, snap("IDLE", program)), (t0 + 10, snap("STARTED", program)), (t0 + 10 + run_s, snap("FINISHED", program)))
    return t0 + 10 + run_s


@pytest.fixture
def client(tmp_path):
    settings = Settings(
        machines=(MachineConfig("m1", "DMU 70", "10.0.0.1"),), db_path=tmp_path / "c.db", simulate=True
    )
    app = create_app(settings, run_collectors=False)
    with TestClient(app) as c:
        yield c


def test_programs_of_the_positions_count_to_the_contract(client):
    col = client.app.state.ctx.collectors["m1"]
    r = client.post("/api/contracts", json=HINTEREGGER)
    assert r.status_code == 201, r.text
    cid = r.json()["id"]

    t = run_part(col, 1000, "TNC:\\LOHN\\26-6496-01-01.H", 600)
    t = run_part(col, t + 10, "TNC:\\LOHN\\26-6496-01-01.H", 400)
    t = run_part(col, t + 10, "TNC:\\LOHN\\26-6538-01-01.H", 300)
    t = run_part(col, t + 10, "TNC:\\LOHN\\26-6539-01-01.H", 999)  # außerhalb des Bereichs
    run_part(col, t + 10, "TNC:\\X\\26-21055-01-01.H", 999)  # eigener Auftrag

    [row] = client.get("/api/contracts").json()["contracts"]
    totals = row["totals"]
    assert (totals["positions"], totals["positions_run"], totals["parts"], totals["runs"]) == (43, 2, 3, 3)
    assert totals["running_s"] == pytest.approx(1300)

    d = client.get(f"/api/contracts/{cid}").json()
    positions = {p["key"]: p for p in d["positions"]}
    assert len(positions) == 43 and d["positions"][0]["key"] == "6496"
    assert positions["6496"]["running_s"] == pytest.approx(1000)
    assert positions["6496"]["parts"] == 2
    assert positions["6496"]["part_run_s"] == pytest.approx(500)
    assert positions["6538"]["part_run_s"] == pytest.approx(300)
    assert positions["6500"]["ran"] is False and positions["6500"]["running_s"] == 0
    assert d["totals"]["running_s"] == pytest.approx(1300)

    # Löschen entfernt nur die Klammer – die Positionen bleiben Aufträge
    assert client.delete(f"/api/contracts/{cid}").status_code == 204
    assert client.get("/api/contracts").json()["contracts"] == []
    assert client.app.state.ctx.db.order("6496") is not None


def test_contract_positions_are_not_in_the_article_list(client):
    col = client.app.state.ctx.collectors["m1"]
    t = run_part(col, 1000, "TNC:\\LOHN\\26-6496-01-01.H", 600)
    t = run_part(col, t + 10, "TNC:\\LOHN\\26-6539-01-01.H", 300)  # in keinem Lohnauftrag
    run_part(col, t + 10, "TNC:\\X\\26-21055-01-01.H", 300)  # eigener Auftrag

    def listed():
        return {a["key"] for a in client.get("/api/articles").json()["articles"]}

    # vierstellig = Lohnfertigung, auch ohne Lohnauftrag
    assert listed() == {"21055"}
    cid = client.post("/api/contracts", json=HINTEREGGER).json()["id"]
    assert listed() == {"21055"}
    # Excel-Export zeigt sie ebenfalls nicht; das Artikel-Fenster der Position gibt es weiter
    r = client.post("/api/articles/export.xlsx", json={"keys": ["6496"]})
    assert r.status_code == 404
    assert client.get("/api/articles/6496").json()["article"]["key"] == "6496"
    assert client.put("/api/articles/6496", json={"note": "Lohn"}).json()["note"] == "Lohn"

    assert client.delete(f"/api/contracts/{cid}").status_code == 204
    assert listed() == {"21055"}


def test_validation_and_overlap(client):
    assert client.post("/api/contracts", json=HINTEREGGER).status_code == 201
    bad = [
        {**HINTEREGGER, "number": ""},
        {**HINTEREGGER, "number": "6013", "first_pos": "649"},  # nicht vierstellig
        {**HINTEREGGER, "number": "6013", "first_pos": "6600", "last_pos": "6599"},
        {**HINTEREGGER, "number": "6013", "first_pos": "6530", "last_pos": "6600"},  # überschneidet 6012
        {**HINTEREGGER, "first_pos": "7000", "last_pos": "7010"},  # 6012 gibt es schon
    ]
    for payload in bad:
        r = client.post("/api/contracts", json=payload)
        assert r.status_code == 400, payload
    r = client.post("/api/contracts", json={**HINTEREGGER, "number": "6013", "first_pos": "6539", "last_pos": "6600"})
    assert r.status_code == 201
    assert "6530 bis 6538" in client.post(
        "/api/contracts", json={**HINTEREGGER, "number": "6014", "first_pos": "6530", "last_pos": "6538"}
    ).json()["detail"]

    # Bearbeiten: eigener Bereich überschneidet sich nicht mit sich selbst; fehlende Felder bleiben
    cid = r.json()["id"]
    r = client.put(f"/api/contracts/{cid}", json={"last_pos": "6650", "status": "closed"})
    assert r.status_code == 200, r.text
    assert (r.json()["first_pos"], r.json()["last_pos"], r.json()["status"], r.json()["customer"]) == (6539, 6650, "closed", "Hinteregger")
    assert client.put(f"/api/contracts/{cid}", json={"first_pos": "6538"}).status_code == 400
    assert client.put("/api/contracts/999", json={}).status_code == 404
    assert client.get("/api/contracts/999").status_code == 404


def test_calculated_hours_against_runtime_and_progress(client):
    col = client.app.state.ctx.collectors["m1"]
    payload = {**HINTEREGGER, "first_pos": "6496", "last_pos": "6499", "planned_h": "1,5"}  # 4 Positionen, 90 min
    cid = client.post("/api/contracts", json=payload).json()["id"]
    d = client.get(f"/api/contracts/{cid}").json()
    assert d["contract"]["planned_h"] == 1.5
    assert d["plan"]["verdict"] == "open" and d["plan"]["forecast_s"] is None and d["plan"]["time"] == 0

    # Spannung 1 von 2 der 4 Positionen (je 30 min): 2 × 50 % von 4 Positionen = 25 %
    t = run_part(col, 1000, "TNC:\\LOHN\\26-6496-01-01.H", 1800)
    run_part(col, t + 10, "TNC:\\LOHN\\26-6497-01-01.H", 1800)
    assert client.get(f"/api/contracts/{cid}").json()["plan"]["progress"] == pytest.approx(0.25)
    # Spannung 2 (Mehrfachspannung) von Hand: Hälfte gelaufen, 2/3 der Zeit verbraucht → Hochrechnung 2 h
    r = client.put(f"/api/contracts/{cid}/setup2", json={"first": "6496", "last": "6497", "done": True})
    assert r.status_code == 200, r.text
    p = client.get(f"/api/contracts/{cid}").json()["plan"]
    assert p["progress"] == pytest.approx(0.5)
    assert p["time"] == pytest.approx(2 / 3)
    assert p["remaining_s"] == pytest.approx(1800)
    assert p["forecast_s"] == pytest.approx(7200)
    assert p["forecast_diff_s"] == pytest.approx(1800)
    assert p["verdict"] == "over"
    assert client.get("/api/contracts").json()["contracts"][0]["plan"]["verdict"] == "over"

    # mehr kalkuliert: im Plan bzw. darunter; leer = ohne Kalkulation; Unsinn abgelehnt
    assert client.put(f"/api/contracts/{cid}", json={"planned_h": "2"}).json()["planned_h"] == 2
    assert client.get(f"/api/contracts/{cid}").json()["plan"]["verdict"] == "on"
    assert client.put(f"/api/contracts/{cid}", json={"planned_h": "3 h"}).json()["planned_h"] == 3
    assert client.get(f"/api/contracts/{cid}").json()["plan"]["verdict"] == "under"
    assert client.put(f"/api/contracts/{cid}", json={"title": "x"}).json()["planned_h"] == 3  # bleibt
    assert client.put(f"/api/contracts/{cid}", json={"planned_h": ""}).json()["planned_h"] is None
    assert client.get(f"/api/contracts/{cid}").json()["plan"] is None
    for bad in ("abc", "0", "-5", "200000"):
        assert client.put(f"/api/contracts/{cid}", json={"planned_h": bad}).status_code == 400, bad


def test_contract_table_without_planned_hours_gets_the_column(tmp_path):
    import sqlite3

    from app.db import Database

    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute(
        "CREATE TABLE contract_orders (id INTEGER PRIMARY KEY AUTOINCREMENT, number TEXT NOT NULL UNIQUE, "
        "customer TEXT NOT NULL DEFAULT '', title TEXT NOT NULL DEFAULT '', first_pos INTEGER NOT NULL, "
        "last_pos INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open', "
        "created_at REAL NOT NULL, updated_at REAL NOT NULL)"
    )
    con.execute("INSERT INTO contract_orders(number, first_pos, last_pos, created_at, updated_at) VALUES ('6012', 6496, 6538, 1, 1)")
    con.commit()
    con.close()
    db = Database(path)
    try:
        [row] = db.contract_orders()
        assert (row["number"], row["planned_h"]) == ("6012", None)
    finally:
        db.close()


def test_setup_1_counts_half_and_setup_2_is_marked_by_hand(client):
    col = client.app.state.ctx.collectors["m1"]
    payload = {**HINTEREGGER, "first_pos": "6496", "last_pos": "6499"}
    cid = client.post("/api/contracts", json=payload).json()["id"]
    t = run_part(col, 1000, "TNC:/LOHN/26-6496-01-01.H", 600)
    t = run_part(col, t + 10, "TNC:/LOHN/26-6497-01-01.H", 600)
    run_part(col, t + 10, "TNC:/LOHN/26-6498-02-01.H", 600)  # Spannung 2 mit eigener Nummer: zählt automatisch

    def rows():
        d = client.get(f"/api/contracts/{cid}").json()
        return {p["key"]: p for p in d["positions"]}, d["totals"]

    pos, totals = rows()
    assert [(pos[k]["setup1"], pos[k]["setup2"], pos[k]["progress"]) for k in ("6496", "6497", "6498", "6499")] == [
        (True, False, 0.5), (True, False, 0.5), (False, True, 0.5), (False, False, 0.0)]
    assert pos["6498"]["setup2_auto"] is True
    assert (totals["setup1_done"], totals["setup2_done"], totals["positions_done"]) == (2, 1, 0)
    assert totals["progress"] == pytest.approx(1.5 / 4)

    # einzeln und als Bereich markieren, zurücknehmen
    assert client.put(f"/api/contracts/{cid}/setup2", json={"positions": ["6496"], "done": True}).status_code == 200
    pos, totals = rows()
    assert (pos["6496"]["progress"], pos["6496"]["setup2_auto"], totals["positions_done"]) == (1.0, False, 1)
    assert pos["6496"]["setup2_marked_at"] is not None
    client.put(f"/api/contracts/{cid}/setup2", json={"first": "6496", "last": "6499"})
    pos, totals = rows()
    assert totals["setup2_done"] == 4 and totals["progress"] == pytest.approx(3 / 4)
    client.put(f"/api/contracts/{cid}/setup2", json={"positions": ["6496", "6499"], "done": False})
    pos, _ = rows()
    assert (pos["6496"]["setup2"], pos["6499"]["setup2"], pos["6497"]["setup2"]) == (False, False, True)
    assert client.get("/api/contracts").json()["contracts"][0]["totals"]["setup2_done"] == 2

    # nur Positionen des Lohnauftrags
    assert client.put(f"/api/contracts/{cid}/setup2", json={"positions": ["6500"]}).status_code == 400
    assert client.put(f"/api/contracts/{cid}/setup2", json={"first": "6499", "last": "6496"}).status_code == 400
    assert client.put(f"/api/contracts/{cid}/setup2", json={"first": "abc"}).status_code == 400
    assert client.put("/api/contracts/999/setup2", json={"positions": ["6496"]}).status_code == 404


def test_pallet_spreads_the_multi_setup_program_over_its_positions(client):
    col = client.app.state.ctx.collectors["m1"]
    cid = client.post("/api/contracts", json={**HINTEREGGER, "first_pos": "6496", "last_pos": "6501"}).json()["id"]
    t = run_part(col, 1000, "TNC:/LOHN/26-6496-01-01.H", 600)
    t = run_part(col, t + 10, "TNC:/LOHN/26-6497-01-01.H", 600)
    run_part(col, t + 10, "TNC:/LOHN/26-6496-02-01.H", 1200)  # Palette 6496, 6497, 6499, 6501 in einem Programm
    keys = ("6496", "6497", "6498", "6499", "6500", "6501")

    def detail():
        d = client.get(f"/api/contracts/{cid}").json()
        return {p["key"]: p for p in d["positions"]}, d

    pos, d = detail()  # ohne Palette: alles bei 6496
    assert pos["6496"]["running_s"] == pytest.approx(1800) and pos["6499"]["running_s"] == 0
    assert [pos[k]["setup2"] for k in ("6496", "6497", "6499")] == [True, False, False]

    # Einzelpositionen mit Lücken; leere Felder und doppelte zählen nicht
    r = client.post(f"/api/contracts/{cid}/pallets", json={"positions": ["6496", "6497", "", "6499", " 6501 ", "6497", None]})
    assert r.status_code == 201, r.text
    assert (r.json()["positions"], r.json()["label"]) == (["6496", "6497", "6499", "6501"], "6496–6497, 6499, 6501")
    pos, d = detail()
    assert [pos[k]["running_s"] for k in keys] == pytest.approx([900, 900, 0, 300, 0, 300])
    assert d["totals"]["running_s"] == pytest.approx(2400)  # Summe bleibt
    assert [pos[k]["setup2"] for k in keys] == [True, True, False, True, False, True]
    assert pos["6501"]["setup2_auto"] is True and pos["6498"]["pallet"] is None
    assert [pos[k]["parts"] for k in keys] == [1, 1, 0, 1, 0, 1]
    assert d["totals"]["parts"] == 4
    assert d["totals"]["progress"] == pytest.approx((1 + 1 + 0 + 0.5 + 0 + 0.5) / 6)
    assert (pos["6496"]["part_run_s"], pos["6496"]["part_complete"]) == (pytest.approx(900), True)
    assert (pos["6497"]["part_run_s"], pos["6497"]["part_complete"]) == (pytest.approx(900), True)
    assert pos["6499"]["part_complete"] is False  # Spannung 1 noch nicht gelaufen
    assert pos["6499"]["ran"] is True and pos["6499"]["machines"] == ["m1"]
    [pallet] = d["pallets"]
    assert (pallet["size"], pallet["label"], pallet["running_s"], pallet["share_running_s"], pallet["programs"], pallet["cycle_s"]) == (
        4, "6496–6497, 6499, 6501", pytest.approx(1200), pytest.approx(300), ["26-6496-02-01"], pytest.approx(1200))
    [row] = client.get("/api/contracts").json()["contracts"]
    assert (row["totals"]["parts"], row["totals"]["setup2_done"]) == (4, 4)

    # keine Position auf zwei Paletten, nur im Auftrag, 2 bis 10 Positionen
    for bad in (["6499", "6500"], ["6500", "6502"], ["6500"], ["6500", "x"], "6498,6500", [str(n) for n in range(6400, 6411)]):
        assert client.post(f"/api/contracts/{cid}/pallets", json={"positions": bad}).status_code == 400, bad
    assert "6499" in client.post(f"/api/contracts/{cid}/pallets", json={"positions": ["6498", "6499"]}).json()["detail"]
    assert client.post(f"/api/contracts/{cid}/pallets", json={"positions": ["6498", "6500"]}).status_code == 201

    # auflösen: Laufzeit wieder bei 6496
    assert client.delete(f"/api/contracts/{cid}/pallets/{pallet['id']}").status_code == 204
    assert client.delete(f"/api/contracts/{cid}/pallets/{pallet['id']}").status_code == 404
    pos, d = detail()
    assert pos["6496"]["running_s"] == pytest.approx(1800) and [p["label"] for p in d["pallets"]] == ["6498, 6500"]


def test_pallet_can_be_edited_and_take_positions_from_another(client):
    col = client.app.state.ctx.collectors["m1"]
    cid = client.post("/api/contracts", json={**HINTEREGGER, "first_pos": "6496", "last_pos": "6505"}).json()["id"]
    run_part(col, 1000, "TNC:/LOHN/26-6496-02-01.H", 1200)
    a = client.post(f"/api/contracts/{cid}/pallets", json={"positions": ["6496", "6497", "6498"]}).json()
    b = client.post(f"/api/contracts/{cid}/pallets", json={"positions": ["6500", "6501", "6502"]}).json()
    url = f"/api/contracts/{cid}/pallets"

    def pallets():
        return {p["id"]: p["positions"] for p in client.get(f"/api/contracts/{cid}").json()["pallets"]}

    # Losteil tauschen: 6498 heraus, 6499 hinein; Laufzeit der Spannung 2 neu verteilt
    r = client.put(f"{url}/{a['id']}", json={"positions": ["6496", "6497", "6499"]})
    assert r.status_code == 200, r.text
    assert (r.json()["label"], r.json()["moved"], r.json()["dissolved"]) == ("6496–6497, 6499", [], [])
    assert pallets() == {a["id"]: ["6496", "6497", "6499"], b["id"]: ["6500", "6501", "6502"]}
    pos = {p["key"]: p for p in client.get(f"/api/contracts/{cid}").json()["positions"]}
    assert [pos[k]["running_s"] for k in ("6496", "6497", "6498", "6499")] == pytest.approx([400, 400, 0, 400])

    # Position einer anderen Palette nur mit move herüberholen
    r = client.put(f"{url}/{a['id']}", json={"positions": ["6496", "6497", "6499", "6500"]})
    assert r.status_code == 400 and "6500" in r.json()["detail"]
    r = client.put(f"{url}/{a['id']}", json={"positions": ["6496", "6497", "6499", "6500"], "move": True})
    assert (r.json()["moved"], r.json()["dissolved"]) == (["6500"], [])
    assert pallets() == {a["id"]: ["6496", "6497", "6499", "6500"], b["id"]: ["6501", "6502"]}

    # bleibt auf der anderen Palette weniger als 2, wird sie aufgelöst
    r = client.put(f"{url}/{a['id']}", json={"positions": ["6496", "6497", "6499", "6500", "6501"], "move": True})
    assert r.json()["dissolved"] == ["6501–6502"]
    assert pallets() == {a["id"]: ["6496", "6497", "6499", "6500", "6501"]}

    # gleiche Regeln wie beim Anlegen; unbekannte Palette oder Auftrag: 404
    for bad in (["6496"], ["6496", "6506"], [str(n) for n in range(6496, 6507)], "6496,6497"):
        assert client.put(f"{url}/{a['id']}", json={"positions": bad, "move": True}).status_code == 400, bad
    assert client.put(f"{url}/{b['id']}", json={"positions": ["6502", "6503"]}).status_code == 404
    assert client.put(f"/api/contracts/999/pallets/{a['id']}", json={"positions": ["6502", "6503"]}).status_code == 404
    other = client.post("/api/contracts", json={**HINTEREGGER, "number": "6013", "first_pos": "6600", "last_pos": "6610"}).json()["id"]
    assert client.put(f"/api/contracts/{other}/pallets/{a['id']}", json={"positions": ["6600", "6601"]}).status_code == 404


def test_running_pallet_shows_all_positions_running_with_live_progress(client):
    from app import contracts
    from app.orders_api import live_progress

    col = client.app.state.ctx.collectors["m1"]
    ctx = client.app.state.ctx
    cid = client.post("/api/contracts", json={**HINTEREGGER, "first_pos": "6496", "last_pos": "6499"}).json()["id"]
    t = run_part(col, 1000, "TNC:/LOHN/26-6496-01-01.H", 600)
    t = run_part(col, t + 10, "TNC:/LOHN/26-6497-01-01.H", 600)
    client.post(f"/api/contracts/{cid}/pallets", json={"positions": ["6496", "6497", "6498"]})
    client.put(f"/api/contracts/{cid}/setup2", json={"positions": ["6498"], "done": True})  # von Hand: bleibt gelaufen
    feed(col, (t + 10, snap("IDLE", "TNC:/LOHN/26-6496-02-01.H")), (t + 20, snap("STARTED", "TNC:/LOHN/26-6496-02-01.H")),
         (t + 320, snap("STARTED", "TNC:/LOHN/26-6496-02-01.H")))

    d = client.get(f"/api/contracts/{cid}").json()
    pos = {p["key"]: p for p in d["positions"]}
    # Palette läuft: alle drei Positionen laufen mit, Spannung 2 noch nicht fertig
    assert [bool(pos[k]["active"]) for k in ("6496", "6497", "6498", "6499")] == [True, True, True, False]
    assert pos["6497"]["active"][0]["program"] == "26-6496-02-01"
    assert [pos[k]["setup2"] for k in ("6496", "6497", "6498")] == [False, False, True]
    assert [pos[k]["setup2_live"] for k in ("6496", "6497", "6498")] == [0.0, 0.0, None]
    assert [pos[k]["progress"] for k in ("6496", "6497", "6498", "6499")] == [0.5, 0.5, 0.5, 0.0]
    assert d["totals"]["positions_done"] == 0 and d["totals"]["setup2_done"] == 1
    [pallet] = d["pallets"]
    assert pallet["live"]["machine"] == "DMU 70" and pallet["live"]["state"] == "RUNNING"

    # Fortschritt des Programms wie in der Live-Ansicht: Prognose, sonst Satz ÷ Satzanzahl
    assert live_progress({"forecast": {"progress": 0.4}, "blocks": {"line": 9, "total": 10}}) == 0.4
    assert live_progress({"forecast": None, "blocks": {"line": 3, "total": 10}}) == 0.3
    assert live_progress({"forecast": None, "blocks": {"line": 3, "total": None}}) is None
    active = {"6496": [{"machine": "DMU 70", "state": "RUNNING", "program": "26-6496-02-01", "progress": 0.4}]}
    pos = {p["key"]: p for p in contracts.detail(ctx.db, cid, ctx.tz, active)["positions"]}
    assert [pos[k]["progress"] for k in ("6496", "6497")] == pytest.approx([0.7, 0.7])

    # Palette fertig gelaufen: Spannung 2 für alle gelaufen
    feed(col, (t + 620, snap("FINISHED", "TNC:/LOHN/26-6496-02-01.H")))
    pos = {p["key"]: p for p in client.get(f"/api/contracts/{cid}").json()["positions"]}
    assert [(pos[k]["setup2"], pos[k]["setup2_live"], pos[k]["progress"]) for k in ("6496", "6497")] == [(True, None, 1.0)] * 2


def test_pallets_kept_as_range_become_single_positions(tmp_path):
    import sqlite3

    from app.db import Database

    path = tmp_path / "dev.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE contract_pallets (id INTEGER PRIMARY KEY AUTOINCREMENT, first_pos INTEGER NOT NULL, "
                "last_pos INTEGER NOT NULL, created_at REAL NOT NULL)")
    con.execute("INSERT INTO contract_pallets(first_pos, last_pos, created_at) VALUES (6496, 6498, 1)")
    con.commit()
    con.close()
    db = Database(path)
    try:
        assert [(p["id"], p["positions"]) for p in db.contract_pallets()] == [(1, ["6496", "6497", "6498"])]
        assert db.delete_contract_pallet(1) and db.contract_pallets() == []
    finally:
        db.close()
