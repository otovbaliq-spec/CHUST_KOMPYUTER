import sqlite3

from .config import DATA_DIR

_conn = sqlite3.connect(DATA_DIR / "bot.db", check_same_thread=False)
_conn.executescript(
    """
CREATE TABLE IF NOT EXISTS chats(
    id INTEGER, kind TEXT, title TEXT, PRIMARY KEY (id, kind));
CREATE TABLE IF NOT EXISTS settings(
    key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS posts(
    num INTEGER PRIMARY KEY, src_chat INTEGER, src_msg INTEGER,
    old_price REAL, new_price REAL, UNIQUE (src_chat, src_msg));
"""
)
_conn.commit()


# ---- sozlamalar (markup, phone, link) ----
def get_setting(key: str, default: str = "") -> str:
    row = _conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(key: str, value) -> None:
    _conn.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, str(value)))
    _conn.commit()


# ---- guruh/kanallar: kind = src | dst | log ----
def list_chats(kind: str) -> list[tuple[int, str]]:
    return _conn.execute("SELECT id, title FROM chats WHERE kind=?", (kind,)).fetchall()


def add_chat(kind: str, chat_id: int, title: str, single: bool = False) -> None:
    if single:
        _conn.execute("DELETE FROM chats WHERE kind=?", (kind,))
    _conn.execute("INSERT OR REPLACE INTO chats VALUES (?, ?, ?)", (chat_id, kind, title))
    _conn.commit()


def remove_chat(kind: str, chat_id: int) -> None:
    _conn.execute("DELETE FROM chats WHERE kind=? AND id=?", (kind, chat_id))
    _conn.commit()


def is_source(chat_id: int) -> bool:
    return _conn.execute(
        "SELECT 1 FROM chats WHERE kind='src' AND id=?", (chat_id,)
    ).fetchone() is not None


# ---- postlar ----
def post_exists(src_chat: int, src_msg: int) -> bool:
    return _conn.execute(
        "SELECT 1 FROM posts WHERE src_chat=? AND src_msg=?", (src_chat, src_msg)
    ).fetchone() is not None


def last_number() -> int:
    return _conn.execute("SELECT COALESCE(MAX(num), 0) FROM posts").fetchone()[0]


def save_post(num: int, src_chat: int, src_msg: int, old_price: float, new_price: float) -> None:
    _conn.execute(
        "INSERT INTO posts VALUES (?, ?, ?, ?, ?)",
        (num, src_chat, src_msg, old_price, new_price),
    )
    _conn.commit()
