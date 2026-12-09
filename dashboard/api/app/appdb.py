"""app.db read-write (05 3): dibuat saat start."""
import sqlite3
from pathlib import Path

from . import settings

DDL = """
CREATE TABLE IF NOT EXISTS triage (
  id INTEGER PRIMARY KEY,
  model_id TEXT NOT NULL, row_id INTEGER NOT NULL,
  verdict TEXT NOT NULL CHECK (verdict IN ('true_alarm','false_alarm','unsure')),
  role TEXT NOT NULL CHECK (role IN ('operator','analyst')),
  note TEXT CHECK (note IS NULL OR length(note) <= 500),
  created_at TEXT NOT NULL
) STRICT;
CREATE UNIQUE INDEX IF NOT EXISTS ux_triage ON triage(model_id, row_id, role);
CREATE TABLE IF NOT EXISTS signoffs (
  id INTEGER PRIMARY KEY,
  config_key TEXT NOT NULL,
  budget REAL NOT NULL,
  verdict_at_signoff TEXT NOT NULL CHECK (verdict_at_signoff IN ('ready','validate','not_ready')),
  decision TEXT NOT NULL CHECK (decision IN ('approve_pilot','validate_locally','reject')),
  role TEXT NOT NULL CHECK (role = 'manager'),
  note TEXT CHECK (note IS NULL OR length(note) <= 500),
  created_at TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS uploads (
  id TEXT PRIMARY KEY,
  filename TEXT NOT NULL,
  size_bytes INTEGER NOT NULL, rows INTEGER, sha256 TEXT,
  model_id TEXT NOT NULL,
  is_sample INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL CHECK (status IN ('queued','running','done','failed')),
  step TEXT NOT NULL CHECK (step IN ('received','schema','checks','predict','done')),
  error TEXT,
  report TEXT,
  ip_hash TEXT NOT NULL,
  created_at TEXT NOT NULL, finished_at TEXT
) STRICT;
CREATE TABLE IF NOT EXISTS ai_log (
  id INTEGER PRIMARY KEY,
  page TEXT NOT NULL, source TEXT NOT NULL CHECK (source IN ('openai','template')),
  reason TEXT,
  q_hash TEXT, q_len INTEGER, latency_ms INTEGER, tokens_in INTEGER, tokens_out INTEGER,
  created_at TEXT NOT NULL
) STRICT;
"""


def conn() -> sqlite3.Connection:
    c = sqlite3.connect(settings.get().app_db, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


def init() -> None:
    c = conn()
    try:
        c.executescript(DDL)
        c.commit()
    finally:
        c.close()


def persistent() -> bool:
    return Path(settings.get().app_db).parent.as_posix() == "/data"
