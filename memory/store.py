import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "aris.db"


class Memory:
    def __init__(self):
        DB_PATH.parent.mkdir(exist_ok=True)
        self.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                post_type TEXT,
                theme TEXT,
                platform_uri TEXT,
                platform_cid TEXT,
                posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform_uri TEXT UNIQUE,
                platform_cid TEXT,
                type TEXT,
                author TEXT,
                content TEXT,
                responded INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS character_state (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        self.conn.commit()
        self._init_character_state()

    def _init_character_state(self):
        defaults = {
            "total_posts": "0",
            "total_interactions": "0",
            "dominant_theme": "identity",
            "days_alive": "0",
        }
        for key, value in defaults.items():
            self.conn.execute(
                "INSERT OR IGNORE INTO character_state (key, value) VALUES (?, ?)",
                (key, value),
            )
        self.conn.commit()

    def save_post(self, content: str, post_type: str, theme: str, platform_uri: str = None, platform_cid: str = None) -> int:
        cursor = self.conn.execute(
            "INSERT INTO posts (content, post_type, theme, platform_uri, platform_cid) VALUES (?, ?, ?, ?, ?)",
            (content, post_type, theme, platform_uri, platform_cid),
        )
        self.conn.commit()
        self._increment_state("total_posts")
        return cursor.lastrowid

    def get_recent_posts(self, limit: int = 10) -> list:
        rows = self.conn.execute(
            "SELECT content, post_type, theme, posted_at FROM posts ORDER BY posted_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def save_interaction(self, platform_uri: str, platform_cid: str, interaction_type: str, author: str, content: str):
        try:
            self.conn.execute(
                "INSERT OR IGNORE INTO interactions (platform_uri, platform_cid, type, author, content) VALUES (?, ?, ?, ?, ?)",
                (platform_uri, platform_cid, interaction_type, author, content),
            )
            self.conn.commit()
        except sqlite3.IntegrityError:
            pass

    def get_unresponded_mentions(self) -> list:
        rows = self.conn.execute(
            "SELECT * FROM interactions WHERE responded = 0 AND type = 'mention' ORDER BY created_at ASC"
        ).fetchall()
        return [dict(row) for row in rows]

    def mark_responded(self, platform_uri: str):
        self.conn.execute(
            "UPDATE interactions SET responded = 1 WHERE platform_uri = ?",
            (platform_uri,),
        )
        self.conn.commit()

    def get_state(self, key: str) -> str | None:
        row = self.conn.execute(
            "SELECT value FROM character_state WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else None

    def set_state(self, key: str, value: str):
        self.conn.execute(
            "INSERT OR REPLACE INTO character_state (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
            (key, value),
        )
        self.conn.commit()

    def _increment_state(self, key: str):
        current = int(self.get_state(key) or "0")
        self.set_state(key, str(current + 1))
