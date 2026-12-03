import sqlite3, os, datetime
from pathlib import Path

_default = Path(__file__).resolve().parent.parent / "data" / "leadforge.db"
DB_PATH = Path(os.environ.get("LEADFORGE_DB", str(_default)))

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    website TEXT,
    contact TEXT,
    channel TEXT,
    need TEXT,
    offer TEXT,
    est_value_usd REAL DEFAULT 0,
    stage TEXT DEFAULT 'new',
    score INTEGER DEFAULT 0,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS outreach (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    status TEXT DEFAULT 'draft',
    created_at TEXT NOT NULL,
    FOREIGN KEY(lead_id) REFERENCES leads(id)
);
"""

def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00","Z")

def score_lead(need: str, est_value_usd: float, stage: str) -> int:
    score = 20
    need_l = (need or "").lower()
    keywords = ["automation", "chatbot", "crm", "lead", "support", "workflow", "ai", "n8n", "zapier"]
    score += min(30, sum(4 for k in keywords if k in need_l))
    if est_value_usd >= 2000: score += 25
    elif est_value_usd >= 500: score += 15
    elif est_value_usd > 0: score += 8
    stage_bonus = {"new": 0, "qualified": 10, "contacted": 5, "proposal": 15, "won": 25, "lost": -10}
    score += stage_bonus.get(stage, 0)
    return max(0, min(100, score))
