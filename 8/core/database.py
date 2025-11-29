from typing import Any, Dict, List, Optional
import sqlite3
import time


class Database:
    def __init__(self, path: str = "quest_master.db") -> None:
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS quests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE NOT NULL,
            difficulty TEXT CHECK(difficulty IN ('Легкий','Средний','Сложный','Эпический')),
            reward INTEGER,
            description TEXT,
            deadline TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS quest_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quest_id INTEGER,
            title TEXT,
            difficulty TEXT,
            reward INTEGER,
            description TEXT,
            created_at TIMESTAMP,
            FOREIGN KEY (quest_id) REFERENCES quests(id)
        );
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quest_id INTEGER NOT NULL,
            x REAL NOT NULL,
            y REAL NOT NULL,
            kind TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (quest_id) REFERENCES quests(id)
        );
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        cur.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('xp', '0')")
        self.conn.commit()

    def ensure_current_quest(self, data: Dict[str, Any]) -> Optional[int]:
        title = data.get("title")
        difficulty = data.get("difficulty")
        reward = data.get("reward")
        description = data.get("description")
        deadline = data.get("deadline")

        if not title:
            return None

        cur = self.conn.cursor()
        cur.execute("SELECT id FROM quests WHERE title = ?", (title,))
        row = cur.fetchone()
        if row:
            cur.execute("""
            UPDATE quests SET difficulty=?, reward=?, description=?, deadline=?
            WHERE id=?
            """, (difficulty, reward, description, deadline, row["id"]))
            self.conn.commit()
            return int(row["id"])

        cur.execute("""
        INSERT INTO quests(title, difficulty, reward, description, deadline)
        VALUES(?,?,?,?,?)
        """, (title, difficulty, reward, description, deadline))
        self.conn.commit()
        return int(cur.lastrowid)

    def insert_version_snapshot(self, quest_id: int, data: Dict[str, Any]) -> None:
        cur = self.conn.cursor()
        cur.execute("""
        INSERT INTO quest_versions(quest_id, title, difficulty, reward, description, created_at)
        VALUES(?,?,?,?,?,?)
        """, (
            quest_id,
            data.get("title"),
            data.get("difficulty"),
            data.get("reward"),
            data.get("description"),
            time.strftime("%Y-%m-%d %H:%M:%S")
        ))
        self.conn.commit()

    def get_current_quest(self) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM quests ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        return dict(row) if row else None

    def list_quests(self) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM quests ORDER BY id DESC")
        return [dict(r) for r in cur.fetchall()]

    def get_all_quests(self) -> List[Dict[str, Any]]:
        """Алиас для list_quests, чтобы совпадало с вызовами в MainWindow"""
        return self.list_quests()

    def count_quests(self) -> int:
        """Подсчёт количества квестов в базе"""
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) AS c FROM quests")
        row = cur.fetchone()
        return int(row["c"]) if row else 0

    def insert_location(self, quest_id: int, x: float, y: float, kind: str) -> int:
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO locations(quest_id, x, y, kind) VALUES(?,?,?,?)",
            (quest_id, x, y, kind)
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def get_xp(self) -> int:
        cur = self.conn.cursor()
        cur.execute("SELECT value FROM meta WHERE key='xp'")
        row = cur.fetchone()
        return int(row["value"]) if row else 0

    def set_xp(self, xp: int) -> None:
        cur = self.conn.cursor()
        cur.execute("UPDATE meta SET value=? WHERE key='xp'", (str(xp),))
        self.conn.commit()

    def has_achievement(self, title: str) -> bool:
        cur = self.conn.cursor()
        cur.execute("SELECT 1 FROM achievements WHERE title=?", (title,))
        return cur.fetchone() is not None

    def add_achievement(self, title: str) -> None:
        if not self.has_achievement(title):
            cur = self.conn.cursor()
            cur.execute("INSERT INTO achievements(title) VALUES(?)", (title,))
            self.conn.commit()

    def list_achievements(self) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM achievements ORDER BY id DESC")
        return [dict(r) for r in cur.fetchall()]

    def get_quest(self, quest_id: int) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM quests WHERE id = ?", (quest_id,))
        row = cur.fetchone()
        return dict(row) if row else None