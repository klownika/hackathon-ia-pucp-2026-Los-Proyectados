"""Caché persistente de emisiones WRF. SQLite publica cada emisión completa en una transacción."""

import json
import sqlite3
import zlib
from contextlib import closing, contextmanager
from pathlib import Path


def encode(value):
    """Serializa a JSON compacto, UTF-8 y sin NaN."""
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


class Store:
    """Acceso a la caché SQLite de emisiones y sus frames."""

    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def _connect(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.row_factory = sqlite3.Row
            yield db

    def initialize(self):
        """Crea el directorio y el esquema si no existen."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS emissions (
                    id INTEGER PRIMARY KEY,
                    mode TEXT NOT NULL CHECK (mode IN ('live', 'demo')),
                    issued_at_utc TEXT NOT NULL,
                    stored_at_utc TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    zones TEXT NOT NULL,
                    UNIQUE (mode, issued_at_utc)
                );
                CREATE TABLE IF NOT EXISTS frames (
                    emission_id INTEGER NOT NULL REFERENCES emissions(id) ON DELETE CASCADE,
                    lead_hours INTEGER NOT NULL,
                    payload BLOB NOT NULL,
                    PRIMARY KEY (emission_id, lead_hours)
                );
            """)

    def publish(self, mode, summary, frames, zones):
        """Inserta o reemplaza una emisión completa en una sola transacción."""
        summary_json, zones_json = encode(summary), encode(zones)
        frame_rows = [
            (frame["lead_hours"], zlib.compress(encode(frame).encode("utf-8"), level=3))
            for frame in frames
        ]
        with self._connect() as conn:
            with conn as db:  # transacción: commit o rollback
                emission_id = db.execute("""
                    INSERT INTO emissions (mode, issued_at_utc, stored_at_utc, summary, zones)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT (mode, issued_at_utc) DO UPDATE SET
                        stored_at_utc = excluded.stored_at_utc,
                        summary = excluded.summary,
                        zones = excluded.zones
                    RETURNING id
                """, (
                    mode, summary["issued_at_utc"], summary["stored_at_utc"],
                    summary_json, zones_json,
                )).fetchone()["id"]
                db.execute("DELETE FROM frames WHERE emission_id = ?", (emission_id,))
                db.executemany(
                    "INSERT INTO frames VALUES (?, ?, ?)",
                    ((emission_id, lead, payload) for lead, payload in frame_rows),
                )
        return emission_id

    def health(self):
        """Verifica que la base responde."""
        with self._connect() as db:
            db.execute("SELECT id FROM emissions LIMIT 1").fetchone()

    def list(self, mode, limit=20, offset=0):
        """Lista resúmenes de emisiones, más recientes primero."""
        with self._connect() as db:
            rows = db.execute("""
                SELECT id, summary FROM emissions WHERE mode = ?
                ORDER BY issued_at_utc DESC LIMIT ? OFFSET ?
            """, (mode, limit, offset)).fetchall()
        return [dict(json.loads(row["summary"]), id=row["id"]) for row in rows]

    def emission(self, mode, emission_id):
        """Devuelve el resumen de una emisión o None."""
        with self._connect() as db:
            row = db.execute(
                "SELECT summary FROM emissions WHERE mode = ? AND id = ?", (mode, emission_id)
            ).fetchone()
        return dict(json.loads(row["summary"]), id=emission_id) if row else None

    def frame(self, mode, emission_id, lead_hours):
        """Devuelve (frame, resumen) para un lead time o None."""
        with self._connect() as db:
            row = db.execute("""
                SELECT frames.payload, emissions.summary
                FROM frames JOIN emissions ON id = emission_id
                WHERE mode = ? AND emission_id = ? AND lead_hours = ?
            """, (mode, emission_id, lead_hours)).fetchone()
        if row is None:
            return None
        return json.loads(zlib.decompress(row["payload"])), json.loads(row["summary"])

    def zones(self, mode, emission_id):
        """Devuelve las zonas de una emisión o None."""
        with self._connect() as db:
            row = db.execute(
                "SELECT zones FROM emissions WHERE mode = ? AND id = ?", (mode, emission_id)
            ).fetchone()
        return json.loads(row["zones"]) if row else None
