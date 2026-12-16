"""SQLite is the single source of truth. Every public write is transactional."""

import json
import sqlite3
import time
from datetime import date
from decimal import Decimal
from pathlib import Path

from .dates import links
from .maths import formula
from .series import Trace

SCHEMA = """
CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS note (
    id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT NOT NULL, edited INTEGER NOT NULL,
    pinned INTEGER NOT NULL DEFAULT 0, deleted INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS link (
    note_id INTEGER NOT NULL REFERENCES note(id) ON DELETE CASCADE,
    day TEXT NOT NULL, PRIMARY KEY(note_id,day)
);
CREATE INDEX IF NOT EXISTS by_day ON link(day);
CREATE TABLE IF NOT EXISTS series (
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, unit TEXT NOT NULL,
    url TEXT NOT NULL, refreshed INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS point (
    parent INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
    day TEXT NOT NULL, amount TEXT NOT NULL, PRIMARY KEY(parent,day)
);
CREATE TABLE IF NOT EXISTS expression (
    id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tape (
    id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL, result TEXT NOT NULL, degrees INTEGER NOT NULL
);
PRAGMA user_version=1;
"""


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=3)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        if self.db.execute("PRAGMA user_version").fetchone()[0] > 1:
            self.db.close()
            raise ValueError("Update Orbit to open this newer database.")
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def backup(self, path):
        target = Path(path)
        if target.exists():
            raise ValueError("Choose a new file for this snapshot.")
        with target.open("xb"):
            pass
        dest = sqlite3.connect(target)
        try:
            self.db.backup(dest)
        finally:
            dest.close()

    def get(self, key, default=None):
        row = self.db.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO setting VALUES (?,?)", (key, json.dumps(value)))

    def _write_note(self, nid, body):
        now = time.time_ns()
        if nid is None:
            nid = self.db.execute("INSERT INTO note(body,edited) VALUES (?,?)", (body, now)).lastrowid
        else:
            self.db.execute("UPDATE note SET body=?,edited=? WHERE id=?", (body, now, nid))
            self.db.execute("DELETE FROM link WHERE note_id=?", (nid,))
        self.db.executemany(
            "INSERT INTO link VALUES (?,?)", [(nid, d.isoformat()) for d in links(body)]
        )
        return nid

    def save_note(self, nid, body):
        with self.db:
            return self._write_note(nid, body)

    def merge_notes(self, bodies):
        with self.db:
            seen = {r[0] for r in self.db.execute("SELECT body FROM note WHERE deleted=0")}
            added = 0
            for text in reversed(bodies):
                if text.strip() and text not in seen:
                    self._write_note(None, text)
                    seen.add(text)
                    added += 1
            return added

    def note(self, nid):
        return self.db.execute("SELECT * FROM note WHERE id=?", (nid,)).fetchone()

    def notes(self, search="", deleted=False):
        rows = self.db.execute(
            "SELECT * FROM note WHERE deleted=? ORDER BY pinned DESC, edited DESC", (int(deleted),)
        )
        term = search.casefold()
        return [r for r in rows if term in r["body"].casefold()]

    def flag(self, nid, key, enabled):
        if key not in {"deleted", "pinned"}:
            raise ValueError("Unknown flag")
        with self.db:
            self.db.execute(f"UPDATE note SET {key}=? WHERE id=?", (int(enabled), nid))

    def erase(self, nid):
        with self.db:
            self.db.execute("DELETE FROM note WHERE id=? AND deleted=1", (nid,))

    def marks(self):
        rows = self.db.execute("""SELECT day,count(*) FROM link JOIN note ON note.id=link.note_id
                                WHERE deleted=0 GROUP BY day""")
        return {date.fromisoformat(d): n for d, n in rows}

    def series(self):
        return list(self.db.execute("SELECT * FROM series ORDER BY id DESC"))

    def trace(self, sid):
        rows = self.db.execute("SELECT day,amount FROM point WHERE parent=? ORDER BY day", (sid,))
        return Trace((date.fromisoformat(d), Decimal(a)) for d, a in rows)

    def create_series(self, name, unit="", url="", points=()):
        if not name.strip() or len(name) > 64 or len(unit) > 24:
            raise ValueError("Choose a short name and unit.")
        with self.db:
            sid = self.db.execute(
                "INSERT INTO series(name,unit,url,refreshed) VALUES (?,?,?,?)",
                (name.strip(), unit.strip(), url, int(time.time()) if points else 0),
            ).lastrowid
            self._insert(sid, points)
        return sid

    def _insert(self, sid, points):
        self.db.executemany(
            "INSERT INTO point VALUES (?,?,?)", ((sid, d.isoformat(), str(v)) for d, v in points)
        )

    def replace_series(self, sid, points):
        if not points:
            raise ValueError("No observations to import.")
        with self.db:
            self.db.execute("DELETE FROM point WHERE parent=?", (sid,))
            self._insert(sid, points)
            self.db.execute("UPDATE series SET refreshed=? WHERE id=?", (int(time.time()), sid))

    def observe(self, sid, day, amount):
        with self.db:
            if self.db.execute("SELECT url FROM series WHERE id=?", (sid,)).fetchone()[0]:
                raise ValueError("Linked series are read-only.")
            if amount is None:
                self.db.execute("DELETE FROM point WHERE parent=? AND day=?", (sid, day.isoformat()))
            else:
                self.db.execute(
                    "INSERT OR REPLACE INTO point VALUES (?,?,?)", (sid, day.isoformat(), str(amount))
                )

    def remove_series(self, sid):
        with self.db:
            self.db.execute("DELETE FROM series WHERE id=?", (sid,))

    def formulas(self):
        return {
            i: json.loads(s)
            for i, s in self.db.execute("SELECT id,data FROM expression ORDER BY id DESC")
        }

    def save_formula(self, fid, data):
        valid = json.dumps(formula(data))
        with self.db:
            return self.db.execute(
                "INSERT OR REPLACE INTO expression VALUES (?,?)", (fid, valid)
            ).lastrowid

    def delete_formula(self, fid):
        with self.db:
            self.db.execute("DELETE FROM expression WHERE id=?", (fid,))

    def calculate(self, text, result, degrees):
        with self.db:
            self.db.execute(
                "INSERT INTO tape(text,result,degrees) VALUES (?,?,?)", (text, result, int(degrees))
            )
            self.db.execute("DELETE FROM tape WHERE id <= (SELECT max(id)-100 FROM tape)")

    def tape(self):
        return list(self.db.execute("SELECT * FROM tape ORDER BY id DESC"))

    def clear_tape(self):
        with self.db:
            self.db.execute("DELETE FROM tape")
