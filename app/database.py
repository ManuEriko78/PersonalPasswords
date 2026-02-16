from __future__ import annotations

import sqlite3
from pathlib import Path


class Database:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row

    def init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS folders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                folder_id INTEGER NULL,
                type TEXT NOT NULL CHECK(type in ('password','note')),
                title TEXT NOT NULL,
                username TEXT NOT NULL DEFAULT '',
                password_enc TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL DEFAULT '',
                ip TEXT NOT NULL DEFAULT '',
                notes_enc TEXT NOT NULL DEFAULT '',
                totp_secret_enc TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(folder_id) REFERENCES folders(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS app_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_entries_folder ON entries(folder_id);
            CREATE INDEX IF NOT EXISTS idx_entries_title ON entries(title);
            CREATE INDEX IF NOT EXISTS idx_entries_username ON entries(username);
            CREATE INDEX IF NOT EXISTS idx_entries_url ON entries(url);
            CREATE INDEX IF NOT EXISTS idx_entries_tags ON entries(tags);
            """
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()
