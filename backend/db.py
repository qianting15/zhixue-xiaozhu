# -*- coding: utf-8 -*-
"""SQLite 连接与表结构初始化。"""
import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB = BASE_DIR / "data" / "zhixue.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  course TEXT DEFAULT '',
  filetype TEXT NOT NULL,
  size INTEGER DEFAULT 0,
  chunk_count INTEGER DEFAULT 0,
  hash TEXT DEFAULT '',
  raw_text TEXT DEFAULT '',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  seq INTEGER NOT NULL,
  text TEXT NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(tokens, tokenize='unicode61');
CREATE TABLE IF NOT EXISTS qa_sessions(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT DEFAULT '',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS qa_messages(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER NOT NULL REFERENCES qa_sessions(id) ON DELETE CASCADE,
  role TEXT NOT NULL,
  content TEXT NOT NULL,
  citations_json TEXT DEFAULT '[]',
  mode TEXT DEFAULT '',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quizzes(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  document_id INTEGER,
  title TEXT NOT NULL,
  source TEXT DEFAULT 'llm',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
  type TEXT NOT NULL,
  stem TEXT NOT NULL,
  options_json TEXT DEFAULT '[]',
  answer TEXT NOT NULL,
  explanation TEXT DEFAULT '',
  knowledge_tag TEXT DEFAULT '',
  origin_id INTEGER DEFAULT NULL
);
CREATE TABLE IF NOT EXISTS attempts(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  question_id INTEGER NOT NULL,
  user_answer TEXT DEFAULT '',
  is_correct INTEGER NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS wrong_questions(
  question_id INTEGER PRIMARY KEY,
  wrong_count INTEGER DEFAULT 1,
  resolved INTEGER DEFAULT 0,
  streak_ok INTEGER DEFAULT 0,
  review_stage INTEGER DEFAULT 0,
  next_review_at TEXT DEFAULT '',
  last_wrong_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings(
  key TEXT PRIMARY KEY,
  value TEXT DEFAULT ''
);
"""


def db_path() -> Path:
    env = os.environ.get("ZHIXUE_DB")
    return Path(env) if env else DEFAULT_DB


def get_conn(path: str | Path | None = None) -> sqlite3.Connection:
    p = Path(path) if path else db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    # 旧版本数据库平滑升级：缺少的列按需补齐
    additions = {
        "documents": [("hash", "TEXT DEFAULT ''"), ("raw_text", "TEXT DEFAULT ''")],
        "questions": [("origin_id", "INTEGER DEFAULT NULL")],
        "wrong_questions": [
            ("streak_ok", "INTEGER DEFAULT 0"),
            ("review_stage", "INTEGER DEFAULT 0"),
            ("next_review_at", "TEXT DEFAULT ''"),
        ],
    }
    for table, cols in additions.items():
        existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        for name, ddl in cols:
            if name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")
    conn.commit()


def clear_learning_data(conn: sqlite3.Connection) -> None:
    """清空全部学习数据（资料、问答、自测、错题、统计），保留大模型设置。"""
    for table in ("attempts", "wrong_questions", "questions", "quizzes", "qa_messages",
                  "qa_sessions", "chunks_fts", "chunks", "documents"):
        conn.execute(f"DELETE FROM {table}")
    try:
        conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('documents','chunks','qa_sessions','qa_messages','quizzes','questions','attempts')")
    except sqlite3.OperationalError:
        pass
    conn.commit()


def backup_bytes(conn: sqlite3.Connection) -> bytes:
    """用 SQLite 在线备份 API 导出一份完整数据库文件。"""
    import tempfile
    fd, tmp = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        dst = sqlite3.connect(tmp)
        try:
            conn.backup(dst)
        finally:
            dst.close()
        with open(tmp, "rb") as f:
            return f.read()
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
