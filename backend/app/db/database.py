import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from app.core.config import settings


SCHEMA = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    source_type TEXT NOT NULL,
    file_path TEXT NOT NULL,
    status TEXT NOT NULL,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    embedding TEXT NOT NULL,
    page INTEGER DEFAULT 1,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    query TEXT NOT NULL,
    mode TEXT NOT NULL,
    answer TEXT NOT NULL,
    confidence INTEGER NOT NULL,
    status TEXT NOT NULL,
    retrieved_count INTEGER NOT NULL,
    report_path TEXT,
    execution_time_ms REAL DEFAULT 0.0,
    retrieval_latency_ms REAL DEFAULT 0.0,
    citation_coverage_pct REAL DEFAULT 0.0,
    sources_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS run_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    source TEXT NOT NULL,
    source_type TEXT NOT NULL,
    relevance INTEGER NOT NULL,
    excerpt TEXT NOT NULL,
    document_id INTEGER,
    FOREIGN KEY(run_id) REFERENCES runs(id)
);

CREATE TABLE IF NOT EXISTS workflow_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    node TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    detail TEXT NOT NULL,
    score TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(run_id) REFERENCES runs(id)
);
"""


def init_db() -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(settings.database_path) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript(SCHEMA)
        
        # Check and migrate chunks table
        cursor = conn.execute("PRAGMA table_info(chunks)")
        chunk_cols = [row["name"] for row in cursor.fetchall()]
        if "page" not in chunk_cols:
            conn.execute("ALTER TABLE chunks ADD COLUMN page INTEGER DEFAULT 1")
            
        # Check and migrate runs table
        cursor = conn.execute("PRAGMA table_info(runs)")
        run_cols = [row["name"] for row in cursor.fetchall()]
        if "execution_time_ms" not in run_cols:
            conn.execute("ALTER TABLE runs ADD COLUMN execution_time_ms REAL DEFAULT 0.0")
        if "retrieval_latency_ms" not in run_cols:
            conn.execute("ALTER TABLE runs ADD COLUMN retrieval_latency_ms REAL DEFAULT 0.0")
        if "citation_coverage_pct" not in run_cols:
            conn.execute("ALTER TABLE runs ADD COLUMN citation_coverage_pct REAL DEFAULT 0.0")
        if "sources_count" not in run_cols:
            conn.execute("ALTER TABLE runs ADD COLUMN sources_count INTEGER DEFAULT 0")
            
        conn.commit()


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    init_db()
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


