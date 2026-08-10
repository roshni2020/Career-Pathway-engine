# ── migrate_to_postgres.py ────────────────────────────────────────────────
# One-time migration: copies existing data from the old SQLite database
# (career_helper.db) into the Postgres database configured via DATABASE_URL.
#
# Run once, after `docker compose up -d` and before using the app against
# Postgres for the first time:
#
#   .venv\Scripts\python.exe migrate_to_postgres.py
#
# Safe to re-run — skips any table that already has rows in Postgres.
# ──────────────────────────────────────────────────────────────────────────

import os
import sys
import sqlite3
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import text
from api.db import engine, SessionLocal, init_db, User, Analysis, SkillProfile, ChecklistItem

SQLITE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "career_helper.db")


def _parse_dt(value):
    return None if value is None else datetime.fromisoformat(value)


def _fetch_all(table):
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {table}")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def _reset_sequence(db, table, id_col="id"):
    """Postgres auto-increment sequences don't know about manually-assigned IDs
    from the migration — without this, the next INSERT could collide."""
    db.execute(text(
        f"SELECT setval(pg_get_serial_sequence('{table}', '{id_col}'), "
        f"COALESCE((SELECT MAX({id_col}) FROM {table}), 1))"
    ))


def migrate():
    if not os.path.exists(SQLITE_PATH):
        print(f"No {SQLITE_PATH} found — nothing to migrate.")
        return

    if engine.dialect.name != "postgresql":
        print(f"DATABASE_URL isn't pointing at Postgres (dialect: {engine.dialect.name}). Aborting.")
        return

    print("Ensuring tables exist in Postgres...")
    init_db()

    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            rows = _fetch_all("users")
            for r in rows:
                db.add(User(
                    id=r["id"], email=r["email"], name=r["name"],
                    password_hash=r["password_hash"],
                    created_at=_parse_dt(r["created_at"]),
                    is_active=bool(r["is_active"]),
                ))
            db.commit()
            print(f"  users: migrated {len(rows)} row(s)")
        else:
            print("  users: already has data, skipped")

        if db.query(Analysis).count() == 0:
            rows = _fetch_all("analyses")
            for r in rows:
                db.add(Analysis(
                    id=r["id"], user_id=r["user_id"], target_role=r["target_role"],
                    skills_json=r["skills_json"], match_score=r["match_score"],
                    result_json=r["result_json"], created_at=_parse_dt(r["created_at"]),
                ))
            db.commit()
            print(f"  analyses: migrated {len(rows)} row(s)")
        else:
            print("  analyses: already has data, skipped")

        if db.query(SkillProfile).count() == 0:
            rows = _fetch_all("skill_profiles")
            for r in rows:
                db.add(SkillProfile(
                    id=r["id"], user_id=r["user_id"], skills_json=r["skills_json"],
                    source=r["source"], created_at=_parse_dt(r["created_at"]),
                ))
            db.commit()
            print(f"  skill_profiles: migrated {len(rows)} row(s)")
        else:
            print("  skill_profiles: already has data, skipped")

        if db.query(ChecklistItem).count() == 0:
            rows = _fetch_all("checklist_items")
            for r in rows:
                db.add(ChecklistItem(
                    id=r["id"], user_id=r["user_id"], skill=r["skill"],
                    target_role=r["target_role"], completed=bool(r["completed"]),
                    created_at=_parse_dt(r["created_at"]), updated_at=_parse_dt(r["updated_at"]),
                ))
            db.commit()
            print(f"  checklist_items: migrated {len(rows)} row(s)")
        else:
            print("  checklist_items: already has data, skipped")

        for table in ["users", "analyses", "skill_profiles", "checklist_items"]:
            _reset_sequence(db, table)
        db.commit()

        print("\nMigration complete.")
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
