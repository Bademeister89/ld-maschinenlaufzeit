"""SQLite-Speicher. Alle Zeitstempel sind Unix-Sekunden (UTC).

Offene Intervalle/Läufe haben ``ended_at IS NULL``. ``last_seen`` wird bei jeder Abfrage
fortgeschrieben; als Ende eines offenen Intervalls gilt immer ``last_seen``. So bleibt die
Auswertung auch nach einem Absturz des Tools korrekt (keine erfundene Laufzeit).
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 22

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS machines (
    id         TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    host       TEXT NOT NULL,
    port       INTEGER NOT NULL,
    note       TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0,
    image      TEXT,
    removed    INTEGER NOT NULL DEFAULT 0,
    check_host TEXT NOT NULL DEFAULT '',
    tool_slots INTEGER,
    hourly_rate REAL,
    pause_limit_min INTEGER NOT NULL DEFAULT 2
);
CREATE TABLE IF NOT EXISTS program_runs (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id     TEXT NOT NULL REFERENCES machines(id),
    program        TEXT,
    started_at     REAL NOT NULL,
    ended_at       REAL,
    result         TEXT,
    had_error      INTEGER NOT NULL DEFAULT 0,
    start_observed INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS ix_runs_machine_time ON program_runs(machine_id, started_at);
CREATE TABLE IF NOT EXISTS state_intervals (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id TEXT NOT NULL REFERENCES machines(id),
    state      TEXT NOT NULL,
    pgm_state  TEXT,
    exec_mode  TEXT,
    program    TEXT,
    run_id     INTEGER REFERENCES program_runs(id),
    started_at REAL NOT NULL,
    ended_at   REAL,
    last_seen  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_intervals_machine_time ON state_intervals(machine_id, started_at);
CREATE INDEX IF NOT EXISTS ix_intervals_run ON state_intervals(run_id);
CREATE TABLE IF NOT EXISTS events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id TEXT NOT NULL REFERENCES machines(id),
    ts         REAL NOT NULL,
    type       TEXT NOT NULL,
    payload    TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_events_machine_time ON events(machine_id, ts);
CREATE INDEX IF NOT EXISTS ix_runs_machine_program ON program_runs(machine_id, program, started_at);
CREATE TABLE IF NOT EXISTS run_progress (
    run_id  INTEGER NOT NULL REFERENCES program_runs(id),
    t_run   REAL NOT NULL,
    program TEXT,
    line_no INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_progress_run ON run_progress(run_id, t_run);
CREATE TABLE IF NOT EXISTS orders (
    key        TEXT PRIMARY KEY,
    year       INTEGER NOT NULL,
    number     TEXT NOT NULL,
    title      TEXT NOT NULL DEFAULT '',
    status     TEXT NOT NULL DEFAULT 'open',
    created_at REAL NOT NULL,
    closed_at  REAL,
    image      TEXT,
    opened_at  REAL,
    closed_auto INTEGER NOT NULL DEFAULT 0,
    kind       TEXT NOT NULL DEFAULT 'order'
);
CREATE TABLE IF NOT EXISTS program_files (
    machine_id TEXT NOT NULL REFERENCES machines(id),
    path       TEXT NOT NULL,
    size       INTEGER,
    mtime      REAL,
    blocks     INTEGER,
    error      TEXT,
    checked_at REAL NOT NULL,
    calls      TEXT,
    content    TEXT,
    PRIMARY KEY (machine_id, path)
);
CREATE TABLE IF NOT EXISTS tools (
    machine_id TEXT NOT NULL REFERENCES machines(id),
    number     INTEGER NOT NULL,
    name       TEXT NOT NULL DEFAULT '',
    note       TEXT NOT NULL DEFAULT '',
    limit_s    REAL,
    reset_at   REAL NOT NULL,
    created_at REAL NOT NULL,
    manufacturer TEXT NOT NULL DEFAULT '',
    article_no TEXT NOT NULL DEFAULT '',
    diameter   REAL,
    radius     REAL,
    warn_s     REAL,
    PRIMARY KEY (machine_id, number)
);
CREATE TABLE IF NOT EXISTS tool_usage (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id TEXT NOT NULL REFERENCES machines(id),
    number     INTEGER NOT NULL,
    started_at REAL NOT NULL,
    ended_at   REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_tool_usage ON tool_usage(machine_id, number, ended_at);
CREATE TABLE IF NOT EXISTS tool_resets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id TEXT NOT NULL REFERENCES machines(id),
    number     INTEGER NOT NULL,
    reset_at   REAL NOT NULL,
    used_s     REAL NOT NULL,
    limit_s    REAL
);
CREATE INDEX IF NOT EXISTS ix_tool_resets ON tool_resets(machine_id, number, reset_at);
CREATE TABLE IF NOT EXISTS tool_calls (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id TEXT NOT NULL REFERENCES machines(id),
    number     INTEGER NOT NULL,
    called_at  REAL NOT NULL,
    program    TEXT
);
CREATE INDEX IF NOT EXISTS ix_tool_calls ON tool_calls(machine_id, number, called_at);
CREATE TABLE IF NOT EXISTS manufacturers (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS rim_designs (
    code       INTEGER PRIMARY KEY,
    name       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS program_plans (
    name       TEXT PRIMARY KEY,
    program    TEXT NOT NULL,
    order_key  TEXT NOT NULL,
    planned_s  REAL NOT NULL,
    source     TEXT NOT NULL,
    file       TEXT,
    machine    TEXT,
    updated_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_plans_order ON program_plans(order_key);
CREATE TABLE IF NOT EXISTS setup_images (
    order_key  TEXT NOT NULL,
    version    TEXT NOT NULL DEFAULT '',
    setup      INTEGER NOT NULL,
    image      TEXT NOT NULL,
    updated_at REAL NOT NULL,
    PRIMARY KEY (order_key, version, setup)
);
CREATE TABLE IF NOT EXISTS materials (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    density      REAL,
    price_per_kg REAL,
    created_at   REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS articles (
    key         TEXT PRIMARY KEY,
    order_key   TEXT NOT NULL,
    version     TEXT NOT NULL DEFAULT '',
    material_id INTEGER REFERENCES materials(id) ON DELETE SET NULL,
    shape       TEXT,
    dim_a       REAL,
    dim_b       REAL,
    dim_c       REAL,
    price_ek    REAL,
    price_vk    REAL,
    note        TEXT NOT NULL DEFAULT '',
    manual      INTEGER NOT NULL DEFAULT 0,
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_articles_order ON articles(order_key);
CREATE TABLE IF NOT EXISTS program_resets (
    name       TEXT PRIMARY KEY,
    reset_at   REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS milestones (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    sort_order INTEGER NOT NULL DEFAULT 0,
    done       INTEGER NOT NULL DEFAULT 0,
    milling    INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS workers (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS article_changes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    article_key TEXT NOT NULL,
    number      INTEGER NOT NULL,
    description TEXT NOT NULL,
    worker_id   INTEGER REFERENCES workers(id) ON DELETE SET NULL,
    status      TEXT NOT NULL DEFAULT 'open',
    created_at  REAL NOT NULL,
    done_at     REAL,
    setup       INTEGER,  -- Aufspannung bzw. Spannung; NULL = alle Spannungen des Artikels
    UNIQUE (article_key, number)
);
CREATE INDEX IF NOT EXISTS ix_changes_article ON article_changes(article_key, status);
CREATE TABLE IF NOT EXISTS change_images (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    change_id  INTEGER NOT NULL REFERENCES article_changes(id) ON DELETE CASCADE,
    image      TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT NOT NULL,
    note         TEXT NOT NULL DEFAULT '',
    article_key  TEXT,
    milestone_id INTEGER NOT NULL REFERENCES milestones(id),
    worker_id    INTEGER REFERENCES workers(id) ON DELETE SET NULL,
    priority     INTEGER NOT NULL DEFAULT 2,
    due_date     TEXT,
    position     INTEGER NOT NULL DEFAULT 0,
    change_id    INTEGER REFERENCES article_changes(id) ON DELETE SET NULL,
    created_at   REAL NOT NULL,
    updated_at   REAL NOT NULL,
    done_at      REAL
);
CREATE INDEX IF NOT EXISTS ix_tasks_milestone ON tasks(milestone_id, position);
CREATE INDEX IF NOT EXISTS ix_tasks_article ON tasks(article_key);
CREATE TABLE IF NOT EXISTS contract_orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    number     TEXT NOT NULL UNIQUE,
    customer   TEXT NOT NULL DEFAULT '',
    title      TEXT NOT NULL DEFAULT '',
    first_pos  INTEGER NOT NULL,
    last_pos   INTEGER NOT NULL,
    planned_h  REAL,
    note       TEXT NOT NULL DEFAULT '',
    status     TEXT NOT NULL DEFAULT 'open',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS contract_pallets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS contract_pallet_positions (
    order_key TEXT PRIMARY KEY,
    pallet_id INTEGER NOT NULL REFERENCES contract_pallets(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS contract_setup_marks (
    order_key TEXT NOT NULL,
    setup     INTEGER NOT NULL,
    done_at   REAL NOT NULL,
    PRIMARY KEY (order_key, setup)
);
"""

_END = "COALESCE(i.ended_at, i.last_seen)"


class Database:
    def __init__(self, path: Path | str):
        path = str(path)
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._con = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._con.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self._tx_depth = 0
        with self._lock:
            self._con.execute("PRAGMA journal_mode=WAL")
            self._con.execute("PRAGMA synchronous=NORMAL")
            self._con.execute("PRAGMA foreign_keys=ON")
            tables = {row[0] for row in self._con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            self._con.executescript(SCHEMA)
            self._migrate(tables)

    def _migrate(self, tables: set[str]) -> None:
        """``tables``: Tabellen, die es vor diesem Start schon gab (leer bei neuer Datenbank)."""
        # v1 → v2: Maschinen werden in der Datenbank gepflegt (Notiz, Reihenfolge, Bild, entfernt)
        # v3 → v4: Prüfadresse am Standort
        # v8 → v9: Werkzeugplätze im Magazin
        columns = {row["name"] for row in self._con.execute("PRAGMA table_info(machines)")}
        for name, ddl in (
            ("note", "TEXT NOT NULL DEFAULT ''"),
            ("sort_order", "INTEGER NOT NULL DEFAULT 0"),
            ("image", "TEXT"),
            ("removed", "INTEGER NOT NULL DEFAULT 0"),
            ("check_host", "TEXT NOT NULL DEFAULT ''"),
            ("tool_slots", "INTEGER"),
            ("hourly_rate", "REAL"),  # v16 → v17: Stundensatz (Preis Fräsen der Artikel)
            ("pause_limit_min", "INTEGER NOT NULL DEFAULT 2"),  # v20 → v21: Pausengrenze der Produktionszeit
        ):
            if name not in columns:
                self._con.execute(f"ALTER TABLE machines ADD COLUMN {name} {ddl}")
        # v4 → v5: Auftragsnummer (aus dem Programmnamen) an Zustandsabschnitten und Läufen
        for table in ("state_intervals", "program_runs"):
            columns = {row["name"] for row in self._con.execute(f"PRAGMA table_info({table})")}
            if "order_key" not in columns:
                self._con.execute(f"ALTER TABLE {table} ADD COLUMN order_key TEXT")
        self._con.execute("CREATE INDEX IF NOT EXISTS ix_intervals_order ON state_intervals(order_key)")
        self._con.execute("CREATE INDEX IF NOT EXISTS ix_runs_order ON program_runs(order_key)")
        # v6 → v7: Werkzeugdaten (Hersteller, Artikelnummer, Durchmesser, Radius) und Vorwarnzeit
        columns = {row["name"] for row in self._con.execute("PRAGMA table_info(tools)")}
        for name, ddl in (
            ("manufacturer", "TEXT NOT NULL DEFAULT ''"),
            ("article_no", "TEXT NOT NULL DEFAULT ''"),
            ("diameter", "REAL"),
            ("radius", "REAL"),
            ("warn_s", "REAL"),
        ):
            if name not in columns:
                self._con.execute(f"ALTER TABLE tools ADD COLUMN {name} {ddl}")
        # Herstellerliste einmalig aus den schon eingetragenen Herstellern füllen (danach nicht mehr,
        # sonst kämen gelöschte Hersteller beim nächsten Start zurück)
        if self.get_meta("manufacturers_seeded") is None:
            self._con.execute(
                "INSERT OR IGNORE INTO manufacturers(name, created_at) "
                "SELECT DISTINCT manufacturer, CAST(strftime('%s', 'now') AS REAL) FROM tools WHERE manufacturer != ''"
            )
            self.set_meta("manufacturers_seeded", "1")
        # v7 → v8: Bild je Auftrag (Dateiname des großen Bildes; die Datei liegt in images/orders/)
        columns = {row["name"] for row in self._con.execute("PRAGMA table_info(orders)")}
        if "image" not in columns:
            self._con.execute("ALTER TABLE orders ADD COLUMN image TEXT")
        # v11 → v12: Aufträge ohne Programmlauf schließen sich nach ORDER_IDLE_DAYS selbst. opened_at =
        # zuletzt (wieder) geöffnet (sonst gilt created_at), closed_auto = automatisch abgeschlossen.
        if "opened_at" not in columns:
            self._con.execute("ALTER TABLE orders ADD COLUMN opened_at REAL")
        if "closed_auto" not in columns:
            self._con.execute("ALTER TABLE orders ADD COLUMN closed_auto INTEGER NOT NULL DEFAULT 0")
        # Felgen (eigenes Nummernschema) sind Einträge der Art "rim"; ihre Design-Namen stehen in
        # rim_designs, beim ersten Start mit der Liste aus orders.RIM_DESIGNS gefüllt
        if "kind" not in columns:
            self._con.execute("ALTER TABLE orders ADD COLUMN kind TEXT NOT NULL DEFAULT 'order'")
        if self.get_meta("rim_designs_seeded") is None:
            from .orders import RIM_DESIGNS

            self._con.executemany("INSERT OR IGNORE INTO rim_designs(code, name) VALUES (?, ?)", RIM_DESIGNS.items())
            self.set_meta("rim_designs_seeded", "1")
        # v12 → v13: Versionen (26-21053V1 …) gehören seit 1.17.0 zum Grundauftrag 26-21053; bis dahin
        # waren sie eigene Aufträge. Einmalig zusammenführen.
        if self.get_meta("order_versions_merged") is None:
            self._merge_orders(r"(\d{2}-(\d{4,5}))V\d{1,2}")
            self.set_meta("order_versions_merged", "1")
        # v13 → v14: Das Jahr im Programmnamen zählt nicht mehr – 21-21053, 26-21053 … sind der Auftrag
        # 21053 (Schlüssel nur noch die Nummer).
        if self.get_meta("order_years_merged") is None:
            self._merge_orders(r"\d{2}-((\d{4,5}))(?:V\d{1,2})?")
            self.set_meta("order_years_merged", "1")
        # v8 → v9: Werkzeugaufrufe. Die Tabelle tool_calls kommt über SCHEMA. Nur bei einem Update
        # (Ereignisse vorhanden, tool_calls neu) trägt tools.backfill_calls die bisherigen Werkzeugwechsel
        # einmalig nach – eine Datenbank, die schon Aufrufe zählt, würde sonst doppelt zählen.
        if "events" in tables and "tool_calls" not in tables:
            self.set_meta("tool_calls_backfill", "pending")
        # v9 → v10: aufgerufene Programme je Programmdatei (Oberprogramme, z. B. Palettenprogramm).
        # Schon gelesene Dateien einmal neu einlesen, damit die Aufrufe bekannt werden.
        columns = {row["name"] for row in self._con.execute("PRAGMA table_info(program_files)")}
        if "calls" not in columns:
            self._con.execute("ALTER TABLE program_files ADD COLUMN calls TEXT")
            self._con.execute("UPDATE program_files SET size = NULL, mtime = NULL")
        # v10 → v11: Text der Palettentabellen (Ablaufliste auf der Live-Seite). Schon gelesene
        # Tabellen einmal neu einlesen, damit der Text vorliegt.
        if "content" not in columns:
            self._con.execute("ALTER TABLE program_files ADD COLUMN content TEXT")
            self._con.execute("UPDATE program_files SET size = NULL, mtime = NULL WHERE UPPER(path) LIKE '%.P'")
        # Seit 1.10.4 werden Palettentabellen (.P) ausgewertet: einmal neu einlesen
        if self.get_meta("pallet_tables_reread") is None:
            self._con.execute("UPDATE program_files SET size = NULL, mtime = NULL WHERE UPPER(path) LIKE '%.P'")
            self.set_meta("pallet_tables_reread", "1")
        # v15 → v16: Bild je Aufspannung. Die Tabelle setup_images kommt über SCHEMA.
        # v17 → v18: Ø-Zeit je Programm zurücksetzen (Tabelle program_resets über SCHEMA)
        # v16 → v17: Artikel und Materialien (Tabellen über SCHEMA), Stundensatz je Maschine (oben).
        # Materialien werden je kg eingekauft: Dichte (g/cm³) und Preis je kg (eine frühe Entwicklungs-
        # fassung hatte nur einen Preis je Liter).
        columns = {row["name"] for row in self._con.execute("PRAGMA table_info(materials)")}
        for name in ("density", "price_per_kg"):
            if name not in columns:
                self._con.execute(f"ALTER TABLE materials ADD COLUMN {name} REAL")
        # v18 → v19: Planung und Änderungsliste (Tabellen über SCHEMA). Meilensteine einmalig füllen
        # (danach in der Konfiguration pflegbar; gelöschte kämen sonst beim nächsten Start zurück)
        # milling: Spalte, in die eine Aufgabe rückt, sobald ein Programm ihres Auftrags läuft
        columns = {row["name"] for row in self._con.execute("PRAGMA table_info(milestones)")}
        if "milling" not in columns:
            self._con.execute("ALTER TABLE milestones ADD COLUMN milling INTEGER NOT NULL DEFAULT 0")
        if self.get_meta("milestones_seeded") is None:
            from .planning import MILESTONES

            self._con.executemany(
                "INSERT OR IGNORE INTO milestones(name, sort_order, done, milling) VALUES (?, ?, ?, ?)",
                [(name, index * 10, int(done), int(milling)) for index, (name, done, milling) in enumerate(MILESTONES)],
            )
            self.set_meta("milestones_seeded", "1")
            self.set_meta("milestones_milling_seeded", "1")
        if self.get_meta("milestones_milling_seeded") is None:  # Entwicklungsstand ohne die Spalte
            self._con.execute("UPDATE milestones SET milling = 1 WHERE name = 'Fräsen'")
            self.set_meta("milestones_milling_seeded", "1")
        # v19 → v20: Änderung an einer bestimmten Spannung (NULL = alle, wie bisher)
        columns = {row["name"] for row in self._con.execute("PRAGMA table_info(article_changes)")}
        if "setup" not in columns:
            self._con.execute("ALTER TABLE article_changes ADD COLUMN setup INTEGER")
        # v21 → v22: Lohnaufträge (Tabellen contract_orders, contract_pallets, contract_pallet_positions und
        # contract_setup_marks über SCHEMA). Ein Entwicklungsstand hatte Paletten als Bereich von … bis
        # (Spalten first_pos/last_pos): in einzelne Positionen umbauen.
        columns = {row["name"] for row in self._con.execute("PRAGMA table_info(contract_pallets)")}
        if "first_pos" in columns:
            old = self._con.execute("SELECT id, first_pos, last_pos, created_at FROM contract_pallets").fetchall()
            self._con.execute("DROP TABLE contract_pallets")
            self._con.execute("CREATE TABLE contract_pallets (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at REAL NOT NULL)")
            for row in old:
                self._con.execute("INSERT INTO contract_pallets(id, created_at) VALUES (?, ?)", (row["id"], row["created_at"]))
                self._con.executemany(
                    "INSERT OR IGNORE INTO contract_pallet_positions(order_key, pallet_id) VALUES (?, ?)",
                    [(str(n), row["id"]) for n in range(row["first_pos"], row["last_pos"] + 1)],
                )
        # kalkulierte Stunden
        columns = {row["name"] for row in self._con.execute("PRAGMA table_info(contract_orders)")}
        if "planned_h" not in columns:  # Entwicklungsstand ohne die Spalte
            self._con.execute("ALTER TABLE contract_orders ADD COLUMN planned_h REAL")
        self.set_meta("schema_version", str(SCHEMA_VERSION))

    def _merge_orders(self, pattern: str) -> None:
        """Aufträge zusammenführen, deren Schlüssel auf ``pattern`` passt (Gruppe 1: neuer Schlüssel,
        Gruppe 2: Nummer): Abschnitte und Läufe umhängen. Gibt es den neuen Auftrag noch nicht, wird der
        alte zu ihm. Sonst bleiben Bezeichnung und Bild des Ziels (fehlen sie, die des alten), und er ist
        offen, wenn einer der beiden offen war."""
        with self.transaction():
            for row in self._con.execute("SELECT * FROM orders WHERE kind = 'order' ORDER BY key").fetchall():
                match = re.fullmatch(pattern, row["key"], re.IGNORECASE)
                if match is None:
                    continue
                base, number = match.groups()
                for table in ("state_intervals", "program_runs"):
                    self._con.execute(f"UPDATE {table} SET order_key = ? WHERE order_key = ?", (base, row["key"]))
                target = self._con.execute("SELECT * FROM orders WHERE key = ?", (base,)).fetchone()
                if target is None:
                    self._con.execute("UPDATE orders SET key = ?, number = ? WHERE key = ?", (base, number, row["key"]))
                    continue
                is_open = "open" in (target["status"], row["status"])
                self._con.execute(
                    "UPDATE orders SET title = ?, image = ?, created_at = ?, opened_at = ?, status = ?, "
                    "closed_at = ?, closed_auto = ? WHERE key = ?",
                    (
                        target["title"] or row["title"],
                        target["image"] or row["image"],
                        min(target["created_at"], row["created_at"]),
                        max(v for v in (target["opened_at"], row["opened_at"], target["created_at"]) if v is not None),
                        "open" if is_open else "closed",
                        None if is_open else max(target["closed_at"] or 0, row["closed_at"] or 0) or None,
                        0 if is_open else target["closed_auto"],
                        base,
                    ),
                )
                self._con.execute("DELETE FROM orders WHERE key = ?", (row["key"],))

    def get_meta(self, key: str) -> str | None:
        rows = self._query("SELECT value FROM meta WHERE key = ?", (key,))
        return rows[0]["value"] if rows else None

    def set_meta(self, key: str, value: str) -> None:
        self._execute(
            "INSERT INTO meta(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    def close(self) -> None:
        with self._lock:
            self._con.close()

    def backup_to(self, path: Path | str) -> None:
        """Vollständige, in sich stimmige Kopie der Datenbank (auch während die Erfassung schreibt)."""
        target = sqlite3.connect(str(path))
        try:
            with self._lock:
                self._con.backup(target)
        finally:
            target.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Transaktion; verschachtelte Aufrufe laufen in der äußeren mit."""
        with self._lock:
            if self._tx_depth:
                self._tx_depth += 1
                try:
                    yield
                finally:
                    self._tx_depth -= 1
                return
            self._con.execute("BEGIN")
            self._tx_depth = 1
            try:
                yield
            except BaseException:
                self._con.execute("ROLLBACK")
                raise
            else:
                self._con.execute("COMMIT")
            finally:
                self._tx_depth = 0

    def _execute(self, sql: str, params: Any = ()) -> sqlite3.Cursor:
        with self._lock:
            return self._con.execute(sql, params)

    def _query(self, sql: str, params: Any = ()) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(row) for row in self._con.execute(sql, params).fetchall()]

    # --- Maschinen -----------------------------------------------------------------

    _MACHINE_COLUMNS = (
        "id, name, host, port, note, sort_order, image, removed, check_host, tool_slots, hourly_rate, pause_limit_min"
    )

    def ensure_machine(self, machine_id: str, name: str, host: str, port: int) -> None:
        """Maschine anlegen, falls es sie noch nicht gibt (bestehende Einträge bleiben unverändert)."""
        self._execute(
            "INSERT INTO machines(id, name, host, port) VALUES (?, ?, ?, ?) ON CONFLICT(id) DO NOTHING",
            (machine_id, name, host, port),
        )

    def machines(self, include_removed: bool = False) -> list[dict[str, Any]]:
        where = "" if include_removed else "WHERE removed = 0 "
        return self._query(f"SELECT {self._MACHINE_COLUMNS} FROM machines {where}ORDER BY sort_order, name, id")

    def machine(self, machine_id: str) -> dict[str, Any] | None:
        rows = self._query(f"SELECT {self._MACHINE_COLUMNS} FROM machines WHERE id = ?", (machine_id,))
        return rows[0] if rows else None

    def insert_machine(
        self,
        machine_id: str,
        name: str,
        host: str,
        port: int,
        note: str = "",
        sort_order: int = 0,
        check_host: str = "",
        tool_slots: int | None = None,
        hourly_rate: float | None = None,
        pause_limit_min: int = 2,
    ) -> None:
        self._execute(
            "INSERT INTO machines(id, name, host, port, note, sort_order, check_host, tool_slots, hourly_rate, "
            "pause_limit_min) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (machine_id, name, host, port, note, sort_order, check_host, tool_slots, hourly_rate, pause_limit_min),
        )

    def update_machine(
        self, machine_id: str, name: str, host: str, port: int, note: str, check_host: str = "",
        tool_slots: int | None = None, hourly_rate: float | None = None, pause_limit_min: int = 2,
    ) -> None:
        self._execute(
            "UPDATE machines SET name = ?, host = ?, port = ?, note = ?, check_host = ?, tool_slots = ?, "
            "hourly_rate = ?, pause_limit_min = ? WHERE id = ?",
            (name, host, port, note, check_host, tool_slots, hourly_rate, pause_limit_min, machine_id),
        )

    def set_machine_order(self, machine_ids: list[str]) -> None:
        with self.transaction():
            for index, machine_id in enumerate(machine_ids):
                self._execute("UPDATE machines SET sort_order = ? WHERE id = ?", (index * 10, machine_id))

    def set_machine_image(self, machine_id: str, image: str | None) -> None:
        self._execute("UPDATE machines SET image = ? WHERE id = ?", (image, machine_id))

    def remove_machine(self, machine_id: str) -> None:
        """Aus der Konfiguration entfernen; erfasste Daten bleiben erhalten."""
        self._execute("UPDATE machines SET removed = 1, image = NULL WHERE id = ?", (machine_id,))

    # --- Zustandsintervalle --------------------------------------------------------

    def open_interval(
        self,
        machine_id: str,
        state: str,
        pgm_state: str | None,
        exec_mode: str | None,
        program: str | None,
        run_id: int | None,
        started_at: float,
        last_seen: float,
        order_key: str | None = None,
    ) -> int:
        cur = self._execute(
            "INSERT INTO state_intervals(machine_id, state, pgm_state, exec_mode, program, run_id, started_at, "
            "last_seen, order_key) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (machine_id, state, pgm_state, exec_mode, program, run_id, started_at, last_seen, order_key),
        )
        return int(cur.lastrowid)

    def touch_interval(self, interval_id: int, t: float) -> None:
        self._execute("UPDATE state_intervals SET last_seen = ? WHERE id = ?", (t, interval_id))

    def close_interval(self, interval_id: int, t: float) -> None:
        self._execute("UPDATE state_intervals SET ended_at = ?, last_seen = ? WHERE id = ?", (t, t, interval_id))

    def close_stale_intervals(self, machine_id: str) -> int:
        """Nach Neustart/Absturz: offene Intervalle am letzten Lebenszeichen schließen."""
        cur = self._execute(
            "UPDATE state_intervals SET ended_at = last_seen WHERE machine_id = ? AND ended_at IS NULL", (machine_id,)
        )
        return cur.rowcount

    def machine_states_since(self, machine_id: str, t0: float) -> list[tuple[str, int | None, float, float]]:
        """(Zustand, Lauf, Beginn, Ende) einer Maschine seit ``t0``, älteste zuerst – für die
        Produktionszeit im Statusbalken."""
        with self._lock:
            return self._con.execute(
                f"SELECT i.state, i.run_id, i.started_at, {_END} FROM state_intervals i "
                f"WHERE i.machine_id = ? AND {_END} > ? ORDER BY i.started_at, i.id",
                (machine_id, t0),
            ).fetchall()

    def intervals(self, t0: float, t1: float, machine_id: str | None = None) -> list[dict[str, Any]]:
        """Alle Intervalle, die [t0, t1) überlappen; ``end`` ist das effektive Ende."""
        sql = (
            f"SELECT i.id, i.machine_id, i.state, i.pgm_state, i.exec_mode, i.program, i.run_id, "
            f"i.started_at AS start, {_END} AS end, i.ended_at IS NULL AS open "
            f"FROM state_intervals i WHERE i.started_at < ? AND {_END} > ?"
        )
        params: list[Any] = [t1, t0]
        if machine_id:
            sql += " AND i.machine_id = ?"
            params.append(machine_id)
        return self._query(sql + " ORDER BY i.machine_id, i.started_at", params)

    def interval_spans(self, t0: float, t1: float) -> list[dict[str, Any]]:
        """Wie ``intervals``, aber nur Maschine, Zustand, Beginn und Ende (Jahresansicht)."""
        return self._query(
            f"SELECT machine_id, state, started_at AS start, {_END} AS end FROM state_intervals i "
            f"WHERE i.started_at < ? AND {_END} > ?",
            (t1, t0),
        )

    def first_interval_at(self) -> float | None:
        rows = self._query("SELECT MIN(started_at) AS t FROM state_intervals")
        return rows[0]["t"] if rows else None

    # --- Programmdurchläufe --------------------------------------------------------

    def start_run(
        self, machine_id: str, program: str | None, t: float, start_observed: bool, order_key: str | None = None
    ) -> int:
        cur = self._execute(
            "INSERT INTO program_runs(machine_id, program, started_at, start_observed, order_key) VALUES (?, ?, ?, ?, ?)",
            (machine_id, program, t, int(start_observed), order_key),
        )
        return int(cur.lastrowid)

    def end_run(self, run_id: int, t: float, result: str) -> None:
        self._execute("UPDATE program_runs SET ended_at = ?, result = ? WHERE id = ?", (t, result, run_id))

    def reopen_run(self, run_id: int) -> None:
        self._execute("UPDATE program_runs SET ended_at = NULL, result = NULL WHERE id = ?", (run_id,))

    def set_run_result(self, run_id: int, result: str) -> None:
        self._execute("UPDATE program_runs SET result = ? WHERE id = ?", (result, run_id))

    def set_run_observed(self, run_id: int, observed: bool) -> None:
        self._execute("UPDATE program_runs SET start_observed = ? WHERE id = ?", (int(observed), run_id))

    def mark_run_error(self, run_id: int) -> None:
        self._execute("UPDATE program_runs SET had_error = 1 WHERE id = ?", (run_id,))

    def discard_run(self, run_id: int) -> None:
        """Lauf löschen; seine Zustandsabschnitte bleiben als Zeit ohne Lauf erhalten."""
        self._execute("UPDATE state_intervals SET run_id = NULL WHERE run_id = ?", (run_id,))
        self._execute("DELETE FROM run_progress WHERE run_id = ?", (run_id,))
        self._execute("DELETE FROM program_runs WHERE id = ?", (run_id,))

    _RUN_SELECT = (
        "SELECT r.id, r.machine_id, r.program, r.started_at, r.ended_at, r.result, r.had_error, r.start_observed, "
        "r.order_key, "
        f"COALESCE(SUM(CASE WHEN i.state = 'RUNNING' THEN {_END} - i.started_at END), 0) AS run_s, "
        f"COALESCE(SUM(CASE WHEN i.state IN ('STOPPED', 'ERROR') THEN {_END} - i.started_at END), 0) AS stop_s, "
        f"COALESCE(MAX({_END}), r.started_at) AS last_active "
        "FROM program_runs r LEFT JOIN state_intervals i ON i.run_id = r.id "
    )

    def run(self, run_id: int) -> dict[str, Any] | None:
        rows = self._query(self._RUN_SELECT + "WHERE r.id = ? GROUP BY r.id", (run_id,))
        return rows[0] if rows else None

    def open_run(self, machine_id: str) -> dict[str, Any] | None:
        rows = self._query(
            self._RUN_SELECT + "WHERE r.machine_id = ? AND r.ended_at IS NULL GROUP BY r.id ORDER BY r.id DESC LIMIT 1",
            (machine_id,),
        )
        return rows[0] if rows else None

    def runs(self, t0: float, t1: float, machine_id: str | None = None) -> list[dict[str, Any]]:
        """Läufe, die [t0, t1) überlappen, inkl. reiner Lauf- und Stoppzeit."""
        sql = self._RUN_SELECT + "WHERE r.started_at < ? AND COALESCE(r.ended_at, ?) > ?"
        params: list[Any] = [t1, t1, t0]
        if machine_id:
            sql += " AND r.machine_id = ?"
            params.append(machine_id)
        return self._query(sql + " GROUP BY r.id ORDER BY r.started_at", params)

    def reference_runs(self, machine_id: str, programs: list[str], limit: int) -> list[dict[str, Any]]:
        """Die letzten vollständig beobachteten, fertigen Läufe dieser Programmpfade (neueste zuerst)."""
        if not programs:
            return []
        marks = ", ".join("?" * len(programs))
        return self._query(
            self._RUN_SELECT
            + f"WHERE r.machine_id = ? AND r.program IN ({marks}) AND r.result = 'finished' AND r.start_observed = 1 "
            "GROUP BY r.id ORDER BY r.started_at DESC LIMIT ?",
            (machine_id, *programs, limit),
        )

    # --- Aufträge ------------------------------------------------------------------------

    def ensure_order(
        self, key: str, year: int, number: str, t: float, reopen: bool = False, kind: str = "order"
    ) -> str | None:
        """Auftrag (bzw. Felge, ``kind="rim"``) anlegen, falls neu. Liefert "created", "reopened" oder None."""
        cur = self._execute(
            "INSERT INTO orders(key, year, number, created_at, opened_at, kind) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(key) DO NOTHING",
            (key, year, number, t, t, kind),
        )
        if cur.rowcount:
            return "created"
        if reopen:
            cur = self._execute(
                "UPDATE orders SET status = 'open', closed_at = NULL, closed_auto = 0, opened_at = ? "
                "WHERE key = ? AND status = 'closed'",
                (t, key),
            )
            if cur.rowcount:
                return "reopened"
        return None

    _ORDER_COLUMNS = "key, year, number, title, status, created_at, closed_at, image, opened_at, closed_auto, kind"

    def orders(self, status: str = "all") -> list[dict[str, Any]]:
        where, params = ("", ()) if status == "all" else ("WHERE status = ? ", (status,))
        return self._query(f"SELECT {self._ORDER_COLUMNS} FROM orders {where}ORDER BY created_at DESC", params)

    def order(self, key: str) -> dict[str, Any] | None:
        rows = self._query(f"SELECT {self._ORDER_COLUMNS} FROM orders WHERE key = ?", (key,))
        return rows[0] if rows else None

    def update_order(self, key: str, title: str, status: str, t: float) -> None:
        """Bezeichnung und Status von Hand. Wieder geöffnet: Die 7 Tage bis zum automatischen
        Abschließen beginnen neu."""
        self._execute(
            "UPDATE orders SET title = ?, status = ?, "
            "closed_at = CASE WHEN ? = 'closed' THEN COALESCE(closed_at, ?) ELSE NULL END, "
            "opened_at = CASE WHEN ? = 'open' AND status = 'closed' THEN ? ELSE opened_at END, "
            "closed_auto = CASE WHEN ? = 'closed' THEN closed_auto ELSE 0 END WHERE key = ?",
            (title, status, status, t, status, t, status, key),
        )

    def idle_orders(self, before: float) -> list[str]:
        """Offene Aufträge ohne laufenden und ohne seit ``before`` beendeten Programmlauf, die auch
        nicht seit ``before`` (wieder) geöffnet wurden."""
        rows = self._query(
            "SELECT o.key FROM orders o WHERE o.status = 'open' AND COALESCE(o.opened_at, o.created_at) < ? "
            "AND NOT EXISTS (SELECT 1 FROM program_runs r WHERE r.order_key = o.key "
            "AND (r.ended_at IS NULL OR r.ended_at >= ?)) ORDER BY o.key",
            (before, before),
        )
        return [r["key"] for r in rows]

    def close_orders_auto(self, keys: list[str], t: float) -> None:
        with self.transaction():
            for key in keys:
                self._execute(
                    "UPDATE orders SET status = 'closed', closed_at = ?, closed_auto = 1 WHERE key = ? AND status = 'open'",
                    (t, key),
                )

    def delete_order(self, key: str) -> None:
        """Auftrag samt Planzeiten entfernen; seine Läufe vorher mit ``discard_run`` löschen.

        Die Zustandsabschnitte behalten den Auftragsschlüssel: Ohne Lauf zählen sie nirgends mit,
        und das Nachtragen beim Start (``orders.backfill``) legt den Auftrag so nicht wieder an."""
        with self.transaction():
            self._execute("DELETE FROM program_plans WHERE order_key = ?", (key,))
            self._execute("DELETE FROM setup_images WHERE order_key = ?", (key,))
            self._execute("DELETE FROM articles WHERE order_key = ?", (key,))
            self._execute("DELETE FROM orders WHERE key = ?", (key,))

    def set_order_image(self, key: str, image: str | None) -> None:
        self._execute("UPDATE orders SET image = ? WHERE key = ?", (image, key))

    # --- Bild je Aufspannung (Version "" = Grundversion; bei Felgen: Spannung) ------------------

    def setup_images(self, order_key: str) -> dict[tuple[str, int], str]:
        rows = self._query("SELECT version, setup, image FROM setup_images WHERE order_key = ?", (order_key,))
        return {(r["version"], r["setup"]): r["image"] for r in rows}

    def setup_image(self, order_key: str, version: str, setup: int) -> str | None:
        rows = self._query(
            "SELECT image FROM setup_images WHERE order_key = ? AND version = ? AND setup = ?", (order_key, version, setup)
        )
        return rows[0]["image"] if rows else None

    def set_setup_image(self, order_key: str, version: str, setup: int, image: str | None, t: float) -> None:
        """Bild setzen bzw. ersetzen; ``None`` entfernt den Eintrag."""
        if image is None:
            self._execute(
                "DELETE FROM setup_images WHERE order_key = ? AND version = ? AND setup = ?", (order_key, version, setup)
            )
            return
        self._execute(
            "INSERT INTO setup_images(order_key, version, setup, image, updated_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(order_key, version, setup) DO UPDATE SET image = excluded.image, updated_at = excluded.updated_at",
            (order_key, version, setup, image, t),
        )

    def programs_without_order(self) -> list[str]:
        with self._lock:
            rows = self._con.execute(
                "SELECT DISTINCT program FROM state_intervals WHERE order_key IS NULL AND program IS NOT NULL "
                "UNION SELECT DISTINCT program FROM program_runs WHERE order_key IS NULL AND program IS NOT NULL"
            ).fetchall()
        return [row[0] for row in rows]

    def assign_order(self, program: str, key: str) -> float:
        """Auftragsnummer für alle Daten eines Programms nachtragen; liefert den ersten Zeitpunkt."""
        with self.transaction():
            self._execute(
                "UPDATE state_intervals SET order_key = ? WHERE program = ? AND order_key IS NULL", (key, program)
            )
            self._execute("UPDATE program_runs SET order_key = ? WHERE program = ? AND order_key IS NULL", (key, program))
            rows = self._query("SELECT MIN(started_at) AS t FROM state_intervals WHERE program = ?", (program,))
        return rows[0]["t"] or 0.0

    def order_state_totals(self, states: tuple[str, ...]) -> list[dict[str, Any]]:
        marks = ", ".join("?" * len(states))
        return self._query(
            f"SELECT i.order_key, i.state, SUM({_END} - i.started_at) AS seconds, MIN(i.started_at) AS first, "
            f"MAX({_END}) AS last FROM state_intervals i WHERE i.order_key IS NOT NULL AND i.run_id IS NOT NULL "
            f"AND i.state IN ({marks}) GROUP BY i.order_key, i.state",
            states,
        )

    def order_run_counts(self) -> list[dict[str, Any]]:
        return self._query(
            # COALESCE: Läuft nur ein Lauf (result noch NULL), wäre die Summe sonst NULL statt 0
            "SELECT order_key, COUNT(*) AS runs, COALESCE(SUM(result = 'finished'), 0) AS finished FROM program_runs "
            "WHERE order_key IS NOT NULL GROUP BY order_key"
        )

    def order_program_finished(self) -> list[dict[str, Any]]:
        """Fertige Läufe je Auftrag und Programm (für die fertigen Teile in der Liste)."""
        return self._query(
            "SELECT order_key, program, COALESCE(SUM(result = 'finished'), 0) AS finished FROM program_runs "
            "WHERE order_key IS NOT NULL GROUP BY order_key, program"
        )

    def order_programs(self) -> list[dict[str, Any]]:
        return self._query(
            "SELECT order_key, machine_id, program FROM program_runs WHERE order_key IS NOT NULL "
            "GROUP BY order_key, machine_id, program"
        )

    def order_program_totals(self, key: str, states: tuple[str, ...]) -> list[dict[str, Any]]:
        marks = ", ".join("?" * len(states))
        return self._query(
            f"SELECT i.program, i.machine_id, i.state, SUM({_END} - i.started_at) AS seconds FROM state_intervals i "
            f"WHERE i.order_key = ? AND i.run_id IS NOT NULL AND i.state IN ({marks}) "
            "GROUP BY i.program, i.machine_id, i.state",
            (key, *states),
        )

    def order_intervals(self, key: str, states: tuple[str, ...]) -> list[dict[str, Any]]:
        marks = ", ".join("?" * len(states))
        return self._query(
            f"SELECT i.machine_id, i.state, i.program, i.started_at AS start, {_END} AS end FROM state_intervals i "
            f"WHERE i.order_key = ? AND i.run_id IS NOT NULL AND i.state IN ({marks}) ORDER BY i.started_at",
            (key, *states),
        )

    def order_runs(self, key: str) -> list[dict[str, Any]]:
        return self._query(self._RUN_SELECT + "WHERE r.order_key = ? GROUP BY r.id ORDER BY r.started_at", (key,))

    # --- Werkzeuge -------------------------------------------------------------------------
    # Je Maschine und T-Nummer. tool_usage hält die Abschnitte, in denen das Werkzeug bei laufendem
    # Programm in der Spindel war (ended_at wird bei jeder Abfrage fortgeschrieben). Die Einsatzzeit
    # ist die Summe dieser Abschnitte seit reset_at (Anlage bzw. letztes Zurücksetzen).
    # tool_calls hält jeden Aufruf (Wechsel in die Spindel); gezählt wird über die ganze Erfassung,
    # unabhängig vom Zurücksetzen – Grundlage der Statistik „meistverwendete Werkzeuge“. Ebenso
    # total_s: Einsatzzeit über die ganze Erfassung (Sortierung „Meiste Laufzeit“).

    _TOOL_SELECT = (
        "SELECT t.machine_id, t.number, t.name, t.note, t.limit_s, t.warn_s, t.reset_at, t.created_at, "
        "t.manufacturer, t.article_no, t.diameter, t.radius, "
        "(SELECT COUNT(*) FROM tool_calls c WHERE c.machine_id = t.machine_id AND c.number = t.number) AS calls, "
        "COALESCE((SELECT SUM(u.ended_at - MAX(u.started_at, t.reset_at)) FROM tool_usage u "
        "WHERE u.machine_id = t.machine_id AND u.number = t.number AND u.ended_at > t.reset_at), 0) AS used_s, "
        "COALESCE((SELECT SUM(u.ended_at - u.started_at) FROM tool_usage u "
        "WHERE u.machine_id = t.machine_id AND u.number = t.number), 0) AS total_s, "
        "(SELECT MAX(u.ended_at) FROM tool_usage u WHERE u.machine_id = t.machine_id AND u.number = t.number) "
        "AS last_used_at FROM tools t "
    )

    # Von Hand pflegbare Felder eines Werkzeugs
    TOOL_FIELDS = ("note", "limit_s", "warn_s", "manufacturer", "article_no", "diameter", "radius")

    def ensure_tool(
        self, machine_id: str, number: int, name: str, t: float, limit_s: float | None = None, warn_s: float | None = None
    ) -> bool:
        """Werkzeug anlegen, falls neu (True); sonst nur den Namen aus der Steuerung nachführen."""
        cur = self._execute(
            "INSERT INTO tools(machine_id, number, name, limit_s, warn_s, reset_at, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(machine_id, number) DO NOTHING",
            (machine_id, number, name, limit_s, warn_s, t, t),
        )
        if cur.rowcount:
            return True
        if name:
            self._execute(
                "UPDATE tools SET name = ? WHERE machine_id = ? AND number = ? AND name != ?",
                (name, machine_id, number, name),
            )
        return False

    def set_tool_names(self, machine_id: str, names: dict[int, str]) -> int:
        """Namen aus der Werkzeugtabelle der Steuerung übernehmen; liefert die Zahl der Änderungen."""
        changed = 0
        with self.transaction():
            for number, name in names.items():
                cur = self._execute(
                    "UPDATE tools SET name = ? WHERE machine_id = ? AND number = ? AND name != ?",
                    (name, machine_id, number, name),
                )
                changed += cur.rowcount
        return changed

    def insert_tool(self, machine_id: str, number: int, t: float, **fields: Any) -> bool:
        """Werkzeug von Hand anlegen; ``fields`` aus TOOL_FIELDS. False, wenn es schon existiert."""
        names = self._tool_fields(fields)
        columns = ", ".join(["machine_id", "number", "reset_at", "created_at", *names])
        marks = ", ".join("?" * (4 + len(names)))
        cur = self._execute(
            f"INSERT INTO tools({columns}) VALUES ({marks}) ON CONFLICT(machine_id, number) DO NOTHING",
            (machine_id, number, t, t, *(fields[name] for name in names)),
        )
        return bool(cur.rowcount)

    def _tool_fields(self, fields: dict[str, Any]) -> list[str]:
        if unknown := set(fields) - set(self.TOOL_FIELDS):
            raise ValueError(f"Unbekannte Werkzeugfelder: {sorted(unknown)}")
        return [name for name in self.TOOL_FIELDS if name in fields]

    def tools(self, machine_id: str | None = None) -> list[dict[str, Any]]:
        where, params = ("WHERE t.machine_id = ? ", (machine_id,)) if machine_id else ("", ())
        return self._query(self._TOOL_SELECT + where + "ORDER BY t.machine_id, t.number", params)

    def tool(self, machine_id: str, number: int) -> dict[str, Any] | None:
        rows = self._query(self._TOOL_SELECT + "WHERE t.machine_id = ? AND t.number = ?", (machine_id, number))
        return rows[0] if rows else None

    def update_tool(self, machine_id: str, number: int, **fields: Any) -> None:
        """Felder aus TOOL_FIELDS ändern (nur die übergebenen)."""
        names = self._tool_fields(fields)
        if not names:
            return
        assignments = ", ".join(f"{name} = ?" for name in names)
        self._execute(
            f"UPDATE tools SET {assignments} WHERE machine_id = ? AND number = ?",
            (*(fields[name] for name in names), machine_id, number),
        )

    def reset_tool(self, machine_id: str, number: int, t: float) -> float:
        """Einsatzzeit auf 0 setzen; der bisherige Stand kommt in die Historie. Liefert ihn zurück."""
        with self.transaction():
            tool = self.tool(machine_id, number)
            used = tool["used_s"] if tool else 0.0
            self._execute(
                "INSERT INTO tool_resets(machine_id, number, reset_at, used_s, limit_s) VALUES (?, ?, ?, ?, ?)",
                (machine_id, number, t, used, tool["limit_s"] if tool else None),
            )
            self._execute("UPDATE tools SET reset_at = ? WHERE machine_id = ? AND number = ?", (t, machine_id, number))
        return used

    def delete_tool(self, machine_id: str, number: int) -> None:
        """Eintrag und Historie entfernen; die Einsatzabschnitte bleiben (Grundlage der Auswertung)."""
        with self.transaction():
            self._execute("DELETE FROM tool_resets WHERE machine_id = ? AND number = ?", (machine_id, number))
            self._execute("DELETE FROM tools WHERE machine_id = ? AND number = ?", (machine_id, number))

    def tool_resets(self, machine_id: str, number: int) -> list[dict[str, Any]]:
        return self._query(
            "SELECT reset_at, used_s, limit_s FROM tool_resets WHERE machine_id = ? AND number = ? "
            "ORDER BY reset_at DESC",
            (machine_id, number),
        )

    def open_tool_usage(self, machine_id: str, number: int, t: float) -> int:
        cur = self._execute(
            "INSERT INTO tool_usage(machine_id, number, started_at, ended_at) VALUES (?, ?, ?, ?)",
            (machine_id, number, t, t),
        )
        return int(cur.lastrowid)

    def touch_tool_usage(self, usage_id: int, t: float) -> None:
        self._execute("UPDATE tool_usage SET ended_at = ? WHERE id = ?", (t, usage_id))

    def add_tool_call(self, machine_id: str, number: int, t: float, program: str | None = None) -> None:
        self._execute(
            "INSERT INTO tool_calls(machine_id, number, called_at, program) VALUES (?, ?, ?, ?)",
            (machine_id, number, t, program),
        )

    # --- Werkzeughersteller (Auswahlliste im Werkzeug-Dialog) ----------------------------
    # Werkzeuge speichern den Namen als Text; Umbenennen zieht die Werkzeuge mit, Entfernen nicht.

    def manufacturers(self) -> list[dict[str, Any]]:
        return self._query(
            "SELECT m.id, m.name, (SELECT COUNT(*) FROM tools t WHERE t.manufacturer = m.name) AS tools "
            "FROM manufacturers m ORDER BY m.name COLLATE NOCASE"
        )

    def manufacturer(self, manufacturer_id: int) -> dict[str, Any] | None:
        rows = self._query("SELECT id, name FROM manufacturers WHERE id = ?", (manufacturer_id,))
        return rows[0] if rows else None

    def add_manufacturer(self, name: str, t: float) -> int | None:
        """Neuer Hersteller; None, wenn es ihn schon gibt (Groß-/Kleinschreibung egal)."""
        cur = self._execute("INSERT OR IGNORE INTO manufacturers(name, created_at) VALUES (?, ?)", (name, t))
        return int(cur.lastrowid) if cur.rowcount else None

    def rename_manufacturer(self, manufacturer_id: int, name: str) -> bool:
        """Umbenennen, auch in allen Werkzeugen; False, wenn der neue Name schon vergeben ist."""
        with self.transaction():
            old = self.manufacturer(manufacturer_id)
            clash = self._query(
                "SELECT 1 FROM manufacturers WHERE name = ? AND id != ?", (name, manufacturer_id)
            )
            if old is None or clash:
                return False
            self._execute("UPDATE manufacturers SET name = ? WHERE id = ?", (name, manufacturer_id))
            self._execute("UPDATE tools SET manufacturer = ? WHERE manufacturer = ?", (name, old["name"]))
        return True

    def delete_manufacturer(self, manufacturer_id: int) -> None:
        self._execute("DELETE FROM manufacturers WHERE id = ?", (manufacturer_id,))

    # --- CAM-Planzeiten (Tebis-Doku oder von Hand) ---------------------------------------
    # Je Programmname (``nc_program.call_name``, gleich in welchem Ordner): geplante Laufzeit in s.

    def set_plan(
        self, name: str, program: str, order_key: str, planned_s: float, source: str, t: float,
        file: str | None = None, machine: str | None = None,
    ) -> None:
        self._execute(
            "INSERT INTO program_plans(name, program, order_key, planned_s, source, file, machine, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(name) DO UPDATE SET program = excluded.program, "
            "order_key = excluded.order_key, planned_s = excluded.planned_s, source = excluded.source, "
            "file = excluded.file, machine = excluded.machine, updated_at = excluded.updated_at",
            (name, program, order_key, planned_s, source, file, machine, t),
        )

    def delete_plan(self, name: str) -> bool:
        return self._execute("DELETE FROM program_plans WHERE name = ?", (name,)).rowcount > 0

    def plans_of_order(self, order_key: str) -> list[dict[str, Any]]:
        return self._query(
            "SELECT name, program, planned_s, source, file, machine, updated_at FROM program_plans "
            "WHERE order_key = ? ORDER BY name",
            (order_key,),
        )

    def plans(self) -> list[dict[str, Any]]:
        """Alle Planzeiten (für die Diagnose-Datei)."""
        return self._query(
            "SELECT name, program, order_key, planned_s, source, file, machine, updated_at FROM program_plans "
            "ORDER BY order_key, name"
        )

    def plan_s(self, name: str) -> float | None:
        rows = self._query("SELECT planned_s FROM program_plans WHERE name = ?", (name,))
        return rows[0]["planned_s"] if rows else None

    def set_order_title(self, key: str, title: str) -> None:
        self._execute("UPDATE orders SET title = ? WHERE key = ?", (title, key))

    def set_order_title_if_empty(self, key: str, title: str) -> bool:
        return self._execute("UPDATE orders SET title = ? WHERE key = ? AND title = ''", (title, key)).rowcount > 0

    # --- Artikel und Materialien ------------------------------------------------------------

    def materials(self) -> list[dict[str, Any]]:
        """Materialliste mit Dichte, Preis je kg und der Zahl der Artikel, die es verwenden."""
        return self._query(
            "SELECT m.id, m.name, m.density, m.price_per_kg, "
            "(SELECT COUNT(*) FROM articles a WHERE a.material_id = m.id) "
            "AS articles FROM materials m ORDER BY m.name COLLATE NOCASE"
        )

    def material(self, material_id: int) -> dict[str, Any] | None:
        rows = self._query("SELECT id, name, density, price_per_kg FROM materials WHERE id = ?", (material_id,))
        return rows[0] if rows else None

    def add_material(self, name: str, density: float | None, price_per_kg: float | None, t: float) -> int:
        return self._execute(
            "INSERT INTO materials(name, density, price_per_kg, created_at) VALUES (?, ?, ?, ?)",
            (name, density, price_per_kg, t),
        ).lastrowid

    def update_material(self, material_id: int, name: str, density: float | None, price_per_kg: float | None) -> bool:
        return self._execute(
            "UPDATE materials SET name = ?, density = ?, price_per_kg = ? WHERE id = ?",
            (name, density, price_per_kg, material_id),
        ).rowcount > 0

    def delete_material(self, material_id: int) -> bool:
        """Material entfernen; Artikel damit behalten ihre Maße, aber kein Material mehr."""
        with self.transaction():
            self._execute("UPDATE articles SET material_id = NULL WHERE material_id = ?", (material_id,))
            return self._execute("DELETE FROM materials WHERE id = ?", (material_id,)).rowcount > 0

    _ARTICLE_COLUMNS = (
        "key, order_key, version, material_id, shape, dim_a, dim_b, dim_c, price_ek, price_vk, note, manual, "
        "created_at, updated_at"
    )

    def articles(self) -> list[dict[str, Any]]:
        return self._query(f"SELECT {self._ARTICLE_COLUMNS} FROM articles ORDER BY order_key, version")

    def article(self, key: str) -> dict[str, Any] | None:
        rows = self._query(f"SELECT {self._ARTICLE_COLUMNS} FROM articles WHERE key = ?", (key,))
        return rows[0] if rows else None

    def ensure_article(self, key: str, order_key: str, version: str, t: float, manual: bool = False) -> bool:
        """Artikel anlegen, falls neu; True = neu angelegt."""
        return self._execute(
            "INSERT INTO articles(key, order_key, version, manual, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(key) DO NOTHING",
            (key, order_key, version, int(manual), t, t),
        ).rowcount > 0

    def update_article(self, key: str, fields: dict[str, Any], t: float) -> None:
        names = ("material_id", "shape", "dim_a", "dim_b", "dim_c", "price_ek", "price_vk", "note")
        assignments = ", ".join(f"{n} = ?" for n in names)
        self._execute(
            f"UPDATE articles SET {assignments}, updated_at = ? WHERE key = ?",
            (*(fields[n] for n in names), t, key),
        )

    def delete_article(self, key: str) -> bool:
        return self._execute("DELETE FROM articles WHERE key = ?", (key,)).rowcount > 0

    def order_versions(self) -> list[dict[str, Any]]:
        """Programme je Auftrag aus Läufen und Planzeiten (für den Abgleich der Artikel)."""
        return self._query(
            "SELECT DISTINCT order_key, program FROM program_runs WHERE order_key IS NOT NULL "
            "UNION SELECT DISTINCT order_key, program FROM program_plans"
        )

    def last_finished(self, order_key: str) -> list[dict[str, Any]]:
        """Ende des letzten fertigen Laufs je Programm eines Auftrags."""
        return self._query(
            "SELECT program, MAX(ended_at) AS last FROM program_runs WHERE order_key = ? AND result = 'finished' "
            "GROUP BY program",
            (order_key,),
        )

    def machine_run_time(self, order_key: str) -> list[dict[str, Any]]:
        """Laufzeit je Programm und Maschine eines Auftrags (für den gewichteten Stundensatz)."""
        return self._query(
            f"SELECT i.program, i.machine_id, SUM({_END} - i.started_at) AS seconds FROM state_intervals i "
            "WHERE i.order_key = ? AND i.run_id IS NOT NULL AND i.state = 'RUNNING' GROUP BY i.program, i.machine_id",
            (order_key,),
        )

    # --- Ø-Zeit zurücksetzen (Einfahren: Abbrüche, Neustarts) --------------------------------

    def program_resets(self) -> dict[str, float]:
        """Programmname (``call_name``) → Zeitpunkt: Läufe davor zählen nicht in die Ø-Zeiten."""
        return {r["name"]: r["reset_at"] for r in self._query("SELECT name, reset_at FROM program_resets")}

    def set_program_reset(self, name: str, t: float) -> None:
        self._execute(
            "INSERT INTO program_resets(name, reset_at) VALUES (?, ?) "
            "ON CONFLICT(name) DO UPDATE SET reset_at = excluded.reset_at",
            (name, t),
        )

    def delete_program_reset(self, name: str) -> bool:
        return self._execute("DELETE FROM program_resets WHERE name = ?", (name,)).rowcount > 0

    # --- Felgen-Designs (Namen zu den Ziffern 3–4 der Felgennummer) ------------------------

    def rim_designs(self) -> list[dict[str, Any]]:
        """Designs mit der Zahl der erfassten Felgen je Design."""
        return self._query(
            "SELECT d.code, d.name, (SELECT COUNT(*) FROM orders o WHERE o.kind = 'rim' "
            "AND substr(o.key, 3, 2) = printf('%02d', d.code)) AS rims FROM rim_designs d ORDER BY d.code"
        )

    def rim_design_names(self) -> dict[int, str]:
        return {r["code"]: r["name"] for r in self._query("SELECT code, name FROM rim_designs")}

    def set_rim_design(self, code: int, name: str) -> bool:
        """Design anlegen oder umbenennen; True, wenn es neu ist."""
        exists = self._query("SELECT 1 FROM rim_designs WHERE code = ?", (code,))
        self._execute(
            "INSERT INTO rim_designs(code, name) VALUES (?, ?) ON CONFLICT(code) DO UPDATE SET name = excluded.name",
            (code, name),
        )
        return not exists

    def delete_rim_design(self, code: int) -> bool:
        return self._execute("DELETE FROM rim_designs WHERE code = ?", (code,)).rowcount > 0

    # --- Satzverlauf (Grundlage der Restlaufzeit-Prognose) ------------------------------

    def add_progress(self, run_id: int, t_run: float, program: str | None, line_no: int) -> None:
        self._execute(
            "INSERT INTO run_progress(run_id, t_run, program, line_no) VALUES (?, ?, ?, ?)",
            (run_id, t_run, program, line_no),
        )

    def run_progress(self, run_id: int) -> list[tuple[float, str | None, int]]:
        with self._lock:
            rows = self._con.execute(
                "SELECT t_run, program, line_no FROM run_progress WHERE run_id = ? ORDER BY t_run", (run_id,)
            ).fetchall()
        return [(row[0], row[1], row[2]) for row in rows]

    def prune_progress(self, machine_id: str, program: str | None, keep: int) -> None:
        """Satzverlauf nur für die letzten ``keep`` Referenzläufe eines Programms aufheben."""
        self._execute(
            "DELETE FROM run_progress WHERE run_id IN ("
            " SELECT id FROM program_runs WHERE machine_id = ? AND program IS ? AND ended_at IS NOT NULL"
            " AND id NOT IN (SELECT id FROM program_runs WHERE machine_id = ? AND program IS ?"
            "  AND result = 'finished' AND start_observed = 1 ORDER BY started_at DESC LIMIT ?))",
            (machine_id, program, machine_id, program, keep),
        )

    # --- Programmdateien -------------------------------------------------------------

    def program_file(self, machine_id: str, path: str) -> dict[str, Any] | None:
        rows = self._query(
            "SELECT path, size, mtime, blocks, error, checked_at, calls, content FROM program_files "
            "WHERE machine_id = ? AND path = ?",
            (machine_id, path),
        )
        if not rows:
            return None
        row = rows[0]
        # Gespeichert zeilenweise; "" = ruft nichts auf, NULL = unbekannt (nicht gelesen)
        row["calls"] = tuple(row["calls"].split("\n")) if row["calls"] else (() if row["calls"] == "" else None)
        return row

    def save_program_file(
        self, machine_id: str, path: str, size: int | None, mtime: float | None, blocks: int | None,
        error: str | None, checked_at: float, calls: tuple[str, ...] | None = None, content: str | None = None,
    ) -> None:
        self._execute(
            "INSERT INTO program_files(machine_id, path, size, mtime, blocks, error, checked_at, calls, content) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(machine_id, path) DO UPDATE SET "
            "size = excluded.size, mtime = excluded.mtime, blocks = excluded.blocks, "
            "error = excluded.error, checked_at = excluded.checked_at, calls = excluded.calls, "
            "content = excluded.content",
            (
                machine_id, path, size, mtime, blocks, error, checked_at,
                None if calls is None else "\n".join(calls), content,
            ),
        )

    def touch_program_file(self, machine_id: str, path: str, checked_at: float) -> None:
        self._execute(
            "UPDATE program_files SET checked_at = ? WHERE machine_id = ? AND path = ?", (checked_at, machine_id, path)
        )

    def program_files(self) -> list[dict[str, Any]]:
        return self._query(
            "SELECT machine_id, path, size, mtime, blocks, error, checked_at, calls, content FROM program_files "
            "ORDER BY machine_id, checked_at DESC"
        )

    def run_programs(self, machine_id: str) -> list[str]:
        """Programme mit mindestens einem fertigen, vollständig beobachteten Lauf (für Zeitangaben)."""
        rows = self._query(
            "SELECT DISTINCT program FROM program_runs WHERE machine_id = ? AND program IS NOT NULL "
            "AND result = 'finished' AND start_observed = 1",
            (machine_id,),
        )
        return [r["program"] for r in rows]

    def program_blocks(self) -> dict[tuple[str, str], int]:
        rows = self._query("SELECT machine_id, path, blocks FROM program_files WHERE blocks IS NOT NULL")
        return {(r["machine_id"], r["path"]): r["blocks"] for r in rows}

    # --- Ereignisse ----------------------------------------------------------------

    def add_event(self, machine_id: str, t: float, event_type: str, payload: dict[str, Any] | None = None) -> None:
        self._execute(
            "INSERT INTO events(machine_id, ts, type, payload) VALUES (?, ?, ?, ?)",
            (machine_id, t, event_type, json.dumps(payload or {}, ensure_ascii=False)),
        )

    def events_of_type(self, event_type: str) -> list[dict[str, Any]]:
        """Alle Ereignisse eines Typs, älteste zuerst (für einmaliges Nachtragen)."""
        rows = self._query(
            "SELECT machine_id, ts, payload FROM events WHERE type = ? ORDER BY ts, id", (event_type,)
        )
        for row in rows:
            row["payload"] = json.loads(row["payload"])
        return rows

    def run_resumed_at(self, machine_id: str, run_id: int, since: float) -> float | None:
        """Wann der Lauf zuletzt per Satzvorlauf fortgesetzt wurde (Ereignis ``run_resumed``), sonst None."""
        rows = self._query(
            "SELECT ts, payload FROM events WHERE machine_id = ? AND type = 'run_resumed' AND ts >= ? "
            "ORDER BY ts DESC, id DESC",
            (machine_id, since),
        )
        return next((row["ts"] for row in rows if json.loads(row["payload"]).get("run") == run_id), None)

    def pallet_fixes(self, machine_id: str, table: str, since: float) -> list[dict[str, Any]]:
        """Von Hand gesetzte Paletten eines Palettenprogramms (Ereignis ``pallet_set``) seit ``since``,
        älteste zuerst: Zeitpunkt, Zeile und ob ihr Programm da schon lief."""
        rows = self._query(
            "SELECT ts, payload FROM events WHERE machine_id = ? AND type = 'pallet_set' AND ts >= ? ORDER BY ts, id",
            (machine_id, since),
        )
        result = []
        for row in rows:
            payload = json.loads(row["payload"])
            if payload.get("table") == table and isinstance(payload.get("index"), int):
                result.append({"ts": row["ts"], "index": payload["index"], "running": bool(payload.get("running"))})
        return result

    def nc_errors(self, machine_id: str, t0: float, limit: int = 5000) -> list[dict[str, Any]]:
        """Meldungen der Steuerung (Ereignis ``nc_error``) seit ``t0``, neueste zuerst."""
        rows = self._query(
            "SELECT ts, payload FROM events WHERE machine_id = ? AND type = 'nc_error' AND ts >= ? "
            "ORDER BY ts DESC, id DESC LIMIT ?",
            (machine_id, t0, limit),
        )
        result = []
        for row in rows:
            payload = json.loads(row["payload"])
            result.append({"ts": row["ts"], "text": payload.get("text", ""), "program": payload.get("program")})
        return result

    def events(self, t0: float, t1: float, machine_id: str | None = None, limit: int = 500) -> list[dict[str, Any]]:
        sql = "SELECT id, machine_id, ts, type, payload FROM events WHERE ts >= ? AND ts < ?"
        params: list[Any] = [t0, t1]
        if machine_id:
            sql += " AND machine_id = ?"
            params.append(machine_id)
        rows = self._query(sql + " ORDER BY ts DESC LIMIT ?", [*params, limit])
        for row in rows:
            row["payload"] = json.loads(row["payload"])
        return rows

    # --- Planung: Meilensteine, Bearbeiter, Aufgaben ---------------------------------------
    # Meilensteine sind die Spalten des Boards (Reihenfolge sort_order); genau einer ist „fertig“.

    def milestones(self) -> list[dict[str, Any]]:
        return self._query(
            "SELECT m.id, m.name, m.sort_order, m.done, m.milling, "
            "(SELECT COUNT(*) FROM tasks t WHERE t.milestone_id = m.id) "
            "AS tasks FROM milestones m ORDER BY m.sort_order, m.id"
        )

    def milestone(self, milestone_id: int) -> dict[str, Any] | None:
        rows = self._query("SELECT id, name, sort_order, done, milling FROM milestones WHERE id = ?", (milestone_id,))
        return rows[0] if rows else None

    def add_milestone(self, name: str, done: bool) -> int | None:
        """Neuer Meilenstein am Ende; None, wenn der Name schon vergeben ist."""
        cur = self._execute(
            "INSERT OR IGNORE INTO milestones(name, sort_order, done) "
            "SELECT ?, COALESCE(MAX(sort_order), -10) + 10, ? FROM milestones",
            (name, int(done)),
        )
        return int(cur.lastrowid) if cur.rowcount else None

    def update_milestone(self, milestone_id: int, name: str, done: bool) -> bool:
        """False, wenn der neue Name schon vergeben ist."""
        if self._query("SELECT 1 FROM milestones WHERE name = ? AND id != ?", (name, milestone_id)):
            return False
        self._execute("UPDATE milestones SET name = ?, done = ? WHERE id = ?", (name, int(done), milestone_id))
        return True

    def set_milling_milestone(self, milestone_id: int | None) -> None:
        """Spalte für laufende Programme (höchstens eine; None = keine)."""
        with self.transaction():
            self._execute("UPDATE milestones SET milling = 0")
            if milestone_id is not None:
                self._execute("UPDATE milestones SET milling = 1 WHERE id = ?", (milestone_id,))

    def set_milestone_order(self, milestone_ids: list[int]) -> None:
        with self.transaction():
            for index, milestone_id in enumerate(milestone_ids):
                self._execute("UPDATE milestones SET sort_order = ? WHERE id = ?", (index * 10, milestone_id))

    def delete_milestone(self, milestone_id: int) -> None:
        self._execute("DELETE FROM milestones WHERE id = ?", (milestone_id,))

    def workers(self) -> list[dict[str, Any]]:
        return self._query(
            "SELECT w.id, w.name, (SELECT COUNT(*) FROM tasks t WHERE t.worker_id = w.id) AS tasks "
            "FROM workers w ORDER BY w.name COLLATE NOCASE"
        )

    def worker(self, worker_id: int) -> dict[str, Any] | None:
        rows = self._query("SELECT id, name FROM workers WHERE id = ?", (worker_id,))
        return rows[0] if rows else None

    def add_worker(self, name: str, t: float) -> int | None:
        """Neuer Bearbeiter; None, wenn es den Namen schon gibt (Groß-/Kleinschreibung egal)."""
        cur = self._execute("INSERT OR IGNORE INTO workers(name, created_at) VALUES (?, ?)", (name, t))
        return int(cur.lastrowid) if cur.rowcount else None

    def rename_worker(self, worker_id: int, name: str) -> bool:
        if self._query("SELECT 1 FROM workers WHERE name = ? AND id != ?", (name, worker_id)):
            return False
        self._execute("UPDATE workers SET name = ? WHERE id = ?", (name, worker_id))
        return True

    def delete_worker(self, worker_id: int) -> None:
        """Bearbeiter entfernen; seine Aufgaben und Änderungen bleiben, nur ohne Bearbeiter."""
        self._execute("DELETE FROM workers WHERE id = ?", (worker_id,))

    _TASK_SELECT = (
        "SELECT t.id, t.title, t.note, t.article_key, t.milestone_id, t.worker_id, w.name AS worker, "
        "t.priority, t.due_date, t.position, t.change_id, c.number AS change_number, c.status AS change_status, "
        "c.setup AS change_setup, "
        "t.created_at, t.updated_at, t.done_at, o.title AS order_title "
        "FROM tasks t LEFT JOIN workers w ON w.id = t.worker_id "
        "LEFT JOIN article_changes c ON c.id = t.change_id "
        "LEFT JOIN articles a ON a.key = t.article_key LEFT JOIN orders o ON o.key = a.order_key "
    )
    _TASK_FIELDS = ("title", "note", "article_key", "worker_id", "priority", "due_date")

    def tasks(self) -> list[dict[str, Any]]:
        return self._query(self._TASK_SELECT + "ORDER BY t.position, t.id")

    def task(self, task_id: int) -> dict[str, Any] | None:
        rows = self._query(self._TASK_SELECT + "WHERE t.id = ?", (task_id,))
        return rows[0] if rows else None

    def task_of_change(self, change_id: int) -> dict[str, Any] | None:
        rows = self._query(self._TASK_SELECT + "WHERE t.change_id = ? ORDER BY t.id LIMIT 1", (change_id,))
        return rows[0] if rows else None

    def insert_task(
        self, fields: dict[str, Any], milestone_id: int, position: int, t: float, change_id: int | None = None
    ) -> int:
        names = ", ".join(self._TASK_FIELDS)
        marks = ", ".join("?" for _ in self._TASK_FIELDS)
        return int(self._execute(
            f"INSERT INTO tasks({names}, milestone_id, position, change_id, created_at, updated_at) "
            f"VALUES ({marks}, ?, ?, ?, ?, ?)",
            (*(fields[n] for n in self._TASK_FIELDS), milestone_id, position, change_id, t, t),
        ).lastrowid)

    def update_task(self, task_id: int, fields: dict[str, Any], t: float) -> None:
        assignments = ", ".join(f"{n} = ?" for n in self._TASK_FIELDS)
        self._execute(
            f"UPDATE tasks SET {assignments}, updated_at = ? WHERE id = ?",
            (*(fields[n] for n in self._TASK_FIELDS), t, task_id),
        )

    def delete_task(self, task_id: int) -> bool:
        return self._execute("DELETE FROM tasks WHERE id = ?", (task_id,)).rowcount > 0

    def task_ids(self, milestone_id: int) -> list[int]:
        """Aufgaben einer Spalte in ihrer Reihenfolge (oben = wichtigste)."""
        rows = self._query("SELECT id FROM tasks WHERE milestone_id = ? ORDER BY position, id", (milestone_id,))
        return [r["id"] for r in rows]

    def place_tasks(self, milestone_id: int, task_ids: list[int], moved: int, done_at: float | None, t: float) -> None:
        """Spalte neu durchnummerieren (0, 10, 20 …); die verschobene Aufgabe ``moved`` bekommt dazu
        ``done_at`` (in der Fertig-Spalte) und ``updated_at``."""
        for index, task_id in enumerate(task_ids):
            self._execute(
                "UPDATE tasks SET milestone_id = ?, position = ? WHERE id = ?", (milestone_id, index * 10, task_id)
            )
        self._execute("UPDATE tasks SET done_at = ?, updated_at = ? WHERE id = ?", (done_at, t, moved))

    # --- Änderungsliste (A01, A02 … je Artikel) ----------------------------------------------

    _CHANGE_SELECT = (
        "SELECT c.id, c.article_key, c.number, c.description, c.worker_id, w.name AS worker, c.status, "
        "c.created_at, c.done_at, c.setup FROM article_changes c LEFT JOIN workers w ON w.id = c.worker_id "
    )

    def changes(self, article_key: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
        where, params = [], []
        if article_key is not None:
            where.append("c.article_key = ?")
            params.append(article_key)
        if status is not None:
            where.append("c.status = ?")
            params.append(status)
        sql = self._CHANGE_SELECT + (f"WHERE {' AND '.join(where)} " if where else "")
        return self._query(sql + "ORDER BY c.article_key, c.number DESC", params)

    def change(self, change_id: int) -> dict[str, Any] | None:
        rows = self._query(self._CHANGE_SELECT + "WHERE c.id = ?", (change_id,))
        return rows[0] if rows else None

    def insert_change(
        self, article_key: str, description: str, worker_id: int | None, t: float, setup: int | None = None
    ) -> int:
        """Nächster Änderungsstand des Artikels (höchste Nummer + 1)."""
        return int(self._execute(
            "INSERT INTO article_changes(article_key, number, description, worker_id, created_at, setup) "
            "SELECT ?, COALESCE(MAX(number), 0) + 1, ?, ?, ?, ? FROM article_changes WHERE article_key = ?",
            (article_key, description, worker_id, t, setup, article_key),
        ).lastrowid)

    def update_change(self, change_id: int, description: str, worker_id: int | None, setup: int | None) -> None:
        self._execute(
            "UPDATE article_changes SET description = ?, worker_id = ?, setup = ? WHERE id = ?",
            (description, worker_id, setup, change_id),
        )

    def order_program_names(self, order_key: str) -> list[str]:
        """Programme eines Auftrags: gelaufene und solche mit Planzeit (Spannungen einer Änderung)."""
        rows = self._query(
            "SELECT program FROM program_runs WHERE order_key = ? AND program IS NOT NULL "
            "UNION SELECT program FROM program_plans WHERE order_key = ?",
            (order_key, order_key),
        )
        return [r["program"] for r in rows]

    def set_change_status(self, change_id: int, status: str, done_at: float | None) -> None:
        self._execute("UPDATE article_changes SET status = ?, done_at = ? WHERE id = ?", (status, done_at, change_id))

    def delete_change(self, change_id: int) -> None:
        self._execute("DELETE FROM article_changes WHERE id = ?", (change_id,))

    def latest_changes(self) -> dict[str, dict[str, Any]]:
        """Je Artikel: letzter Änderungsstand und Zahl der offenen Änderungen (Artikelliste)."""
        rows = self._query(
            "SELECT article_key, MAX(number) AS number, SUM(status = 'open') AS open FROM article_changes "
            "GROUP BY article_key"
        )
        return {r["article_key"]: r for r in rows}

    def change_images(self, change_ids: list[int]) -> list[dict[str, Any]]:
        if not change_ids:
            return []
        marks = ", ".join("?" for _ in change_ids)
        return self._query(
            f"SELECT id, change_id, image, created_at FROM change_images WHERE change_id IN ({marks}) ORDER BY id",
            change_ids,
        )

    def change_image(self, image_id: int) -> dict[str, Any] | None:
        rows = self._query("SELECT id, change_id, image, created_at FROM change_images WHERE id = ?", (image_id,))
        return rows[0] if rows else None

    def add_change_image(self, change_id: int, image: str, t: float) -> int:
        return int(self._execute(
            "INSERT INTO change_images(change_id, image, created_at) VALUES (?, ?, ?)", (change_id, image, t)
        ).lastrowid)

    def delete_change_image(self, image_id: int) -> None:
        self._execute("DELETE FROM change_images WHERE id = ?", (image_id,))

    # --- Lohnaufträge: Auftrag des Kunden, der die NLC-Positionen first_pos … last_pos sammelt -----

    _CONTRACT_COLUMNS = "id, number, customer, title, first_pos, last_pos, planned_h, note, status, created_at, updated_at"

    def contract_orders(self) -> list[dict[str, Any]]:
        return self._query(f"SELECT {self._CONTRACT_COLUMNS} FROM contract_orders ORDER BY created_at DESC, id DESC")

    def contract_order(self, contract_id: int) -> dict[str, Any] | None:
        rows = self._query(f"SELECT {self._CONTRACT_COLUMNS} FROM contract_orders WHERE id = ?", (contract_id,))
        return rows[0] if rows else None

    def add_contract_order(self, fields: dict[str, Any], t: float) -> int:
        return int(self._execute(
            "INSERT INTO contract_orders(number, customer, title, first_pos, last_pos, planned_h, note, status, created_at, "
            "updated_at) VALUES (:number, :customer, :title, :first_pos, :last_pos, :planned_h, :note, :status, :t, :t)",
            {**fields, "t": t},
        ).lastrowid)

    def update_contract_order(self, contract_id: int, fields: dict[str, Any], t: float) -> None:
        self._execute(
            "UPDATE contract_orders SET number = :number, customer = :customer, title = :title, first_pos = :first_pos, "
            "last_pos = :last_pos, planned_h = :planned_h, note = :note, status = :status, updated_at = :t WHERE id = :id",
            {**fields, "t": t, "id": contract_id},
        )

    def delete_contract_order(self, contract_id: int) -> None:
        self._execute("DELETE FROM contract_orders WHERE id = ?", (contract_id,))

    def setup_marks(self, setup: int) -> dict[str, float]:
        """Von Hand als gelaufen markierte Spannung je Position (Auftragsschlüssel → Zeitpunkt)."""
        rows = self._query("SELECT order_key, done_at FROM contract_setup_marks WHERE setup = ?", (setup,))
        return {r["order_key"]: r["done_at"] for r in rows}

    def set_setup_marks(self, keys: list[str], setup: int, done: bool, t: float) -> None:
        with self.transaction():
            for key in keys:
                if done:
                    self._execute(
                        "INSERT OR IGNORE INTO contract_setup_marks(order_key, setup, done_at) VALUES (?, ?, ?)",
                        (key, setup, t),
                    )
                else:
                    self._execute("DELETE FROM contract_setup_marks WHERE order_key = ? AND setup = ?", (key, setup))

    # Paletten der Mehrfachspannung: einzelne Positionen laufen in Spannung 2 zusammen (eine Position
    # liegt auf höchstens einer Palette)
    def contract_pallets(self) -> list[dict[str, Any]]:
        """Paletten mit ihren Positionen (aufsteigend), sortiert nach der ersten Position."""
        pallets = {r["id"]: {**r, "positions": []} for r in self._query("SELECT id, created_at FROM contract_pallets")}
        for r in self._query("SELECT order_key, pallet_id FROM contract_pallet_positions"):
            if r["pallet_id"] in pallets:
                pallets[r["pallet_id"]]["positions"].append(r["order_key"])
        for p in pallets.values():
            p["positions"].sort(key=lambda k: (len(k), k))
        return sorted((p for p in pallets.values() if p["positions"]), key=lambda p: (len(p["positions"][0]), p["positions"][0]))

    def add_contract_pallet(self, keys: list[str], t: float) -> int:
        with self.transaction():
            pallet_id = int(self._execute("INSERT INTO contract_pallets(created_at) VALUES (?)", (t,)).lastrowid)
            self._con.executemany(
                "INSERT INTO contract_pallet_positions(order_key, pallet_id) VALUES (?, ?)", [(k, pallet_id) for k in keys]
            )
        return pallet_id

    def update_contract_pallet(self, pallet_id: int, keys: list[str], others: dict[int, list[str]]) -> None:
        """Positionen der Palette ersetzen; ``others``: andere Paletten mit ihren verbleibenden Positionen
        (Positionen herübergeholt). Bleiben dort weniger als 2, wird die andere Palette aufgelöst."""
        with self.transaction():
            for other_id, rest in others.items():
                self._execute("DELETE FROM contract_pallet_positions WHERE pallet_id = ?", (other_id,))
                if len(rest) < 2:
                    self._execute("DELETE FROM contract_pallets WHERE id = ?", (other_id,))
                else:
                    self._con.executemany(
                        "INSERT INTO contract_pallet_positions(order_key, pallet_id) VALUES (?, ?)", [(k, other_id) for k in rest]
                    )
            self._execute("DELETE FROM contract_pallet_positions WHERE pallet_id = ?", (pallet_id,))
            self._con.executemany(
                "INSERT INTO contract_pallet_positions(order_key, pallet_id) VALUES (?, ?)", [(k, pallet_id) for k in keys]
            )

    def delete_contract_pallet(self, pallet_id: int) -> bool:
        with self.transaction():
            self._execute("DELETE FROM contract_pallet_positions WHERE pallet_id = ?", (pallet_id,))
            return self._execute("DELETE FROM contract_pallets WHERE id = ?", (pallet_id,)).rowcount > 0

    def program_state_totals(self, keys: list[str], states: tuple[str, ...]) -> list[dict[str, Any]]:
        """Laufzeit je Auftrag, Programm, Maschine und Zustand (nur Programmläufe) für ``keys``."""
        if not keys:
            return []
        key_marks, state_marks = ", ".join("?" * len(keys)), ", ".join("?" * len(states))
        return self._query(
            f"SELECT i.order_key, i.program, i.machine_id, i.state, SUM({_END} - i.started_at) AS seconds, "
            f"MIN(i.started_at) AS first, MAX({_END}) AS last FROM state_intervals i "
            f"WHERE i.order_key IN ({key_marks}) AND i.run_id IS NOT NULL AND i.state IN ({state_marks}) "
            "GROUP BY i.order_key, i.program, i.machine_id, i.state",
            (*keys, *states),
        )
