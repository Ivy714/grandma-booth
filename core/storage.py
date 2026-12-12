"""
SQLite 遊戲紀錄與排行榜存取模組（唯一寫入端，Node-RED 僅讀取）。
對外提供 integration.py 與 docs/interface.md 約定的函式：
    save_play(result, partner, photo_file)
    get_top_scores(limit=5)
"""
import sqlite3
from datetime import datetime
from pathlib import Path

from config import PROJECT_DIR

DEFAULT_DB_PATH = PROJECT_DIR / "data" / "grandma_booth.db"


def _connect(db_path=None):
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_schema(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS plays (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nickname TEXT NOT NULL,
            max_level INTEGER NOT NULL,
            passed INTEGER NOT NULL DEFAULT 0,
            fail_level INTEGER,
            duration_sec REAL NOT NULL DEFAULT 0.0,
            partner TEXT,
            photo_file TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def _extract_fields(result):
    if result is None:
        return ("玩家", 0, 0, None, 0.0)
    if isinstance(result, dict):
        nickname = result.get("nickname") or "玩家"
        max_level = int(result.get("max_level") or 0)
        passed = 1 if result.get("passed") else 0
        fail_level = result.get("fail_level")
        duration_sec = round(float(result.get("duration_sec") or 0.0), 2)
        return (nickname, max_level, passed, fail_level, duration_sec)
    nickname = getattr(result, "nickname", None) or "玩家"
    max_level = int(getattr(result, "max_level", 0) or 0)
    passed = 1 if getattr(result, "passed", False) else 0
    fail_level = getattr(result, "fail_level", None)
    duration_sec = round(float(getattr(result, "duration_sec", 0.0) or 0.0), 2)
    return (nickname, max_level, passed, fail_level, duration_sec)


def save_play(result, partner, photo_file, db_path=None):
    """將一輪遊戲結果與紀念卡檔名寫入 SQLite plays 資料表。"""
    nickname, max_level, passed, fail_level, duration_sec = _extract_fields(result)
    created_at = datetime.now().isoformat(timespec="seconds")
    conn = _connect(db_path)
    try:
        _ensure_schema(conn)
        cur = conn.execute(
            """
            INSERT INTO plays (
                nickname, max_level, passed, fail_level,
                duration_sec, partner, photo_file, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(nickname).strip() or "玩家",
                max_level,
                passed,
                int(fail_level) if fail_level is not None else None,
                duration_sec,
                partner,
                photo_file,
                created_at,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def get_top_scores(limit=5, db_path=None):
    """讀取排行榜前 N 名（優先通關、再比最高關卡、再比秒數越短越好）。"""
    conn = _connect(db_path)
    try:
        _ensure_schema(conn)
        rows = conn.execute(
            """
            SELECT id, nickname, max_level, passed, fail_level,
                   duration_sec, partner, photo_file, created_at
            FROM plays
            ORDER BY passed DESC, max_level DESC, duration_sec ASC, id ASC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
    finally:
        conn.close()
    out = []
    for row in rows:
        item = dict(row)
        item["passed"] = bool(item["passed"])
        out.append(item)
    return out