from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from agent.memory.promotion_rules import promote_style, promote_outcome


class MemoryStore:
    def __init__(self, path: str):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.execute("create table if not exists edits (tenant text, before text, after text)")
            db.execute("create table if not exists outcomes (tenant text, category text, status text)")
            db.execute("create table if not exists memory (tenant text, kind text, key text, value text, primary key(tenant,kind,key))")

    def db(self): return sqlite3.connect(self.path)

    def record_edit(self, tenant: str, before: str, after: str):
        with self.db() as db:
            db.execute("insert into edits values (?,?,?)", (tenant, before, after))
            rows = db.execute("select before,after from edits where tenant=?", (tenant,)).fetchall()
            for rule in promote_style([{"before": a, "after": b} for a, b in rows]):
                db.execute("insert or replace into memory values (?,?,?,?)",
                           (tenant, "style", rule, json.dumps(True)))

    def record_outcome(self, tenant: str, category: str, status: str):
        with self.db() as db:
            db.execute("insert into outcomes values (?,?,?)", (tenant, category, status))
            rows = db.execute("select category,status from outcomes where tenant=?", (tenant,)).fetchall()
            for cat, rate in promote_outcome([{"category": a, "status": b} for a, b in rows]).items():
                db.execute("insert or replace into memory values (?,?,?,?)",
                           (tenant, "outcome", cat, json.dumps(rate)))

    def list(self, tenant: str):
        with self.db() as db:
            return [{"kind": kind, "key": key, "value": json.loads(value)} for kind, key, value
                    in db.execute("select kind,key,value from memory where tenant=?", (tenant,))]

    def delete(self, tenant: str, kind: str, key: str):
        with self.db() as db:
            db.execute("delete from memory where tenant=? and kind=? and key=?", (tenant,kind,key))
