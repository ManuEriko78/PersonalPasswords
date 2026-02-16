from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.crypto import KdfConfig, build_verifier, decrypt_text, derive_key, encrypt_text, verify_master_key
from app.database import Database
from app.models import Entry, EntryType, Folder


class VaultRepository:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.key: bytes | None = None

    def is_initialized(self) -> bool:
        row = self.db.conn.execute("SELECT COUNT(*) AS c FROM app_meta").fetchone()
        return bool(row["c"])

    def initialize_vault(self, master_password: str, kdf_config: KdfConfig) -> None:
        key = derive_key(master_password, kdf_config)
        verifier = build_verifier(key)
        cur = self.db.conn.cursor()
        for m_key, value in kdf_config.to_meta().items():
            cur.execute("INSERT OR REPLACE INTO app_meta(key, value) VALUES(?, ?)", (m_key, value))
        cur.execute("INSERT OR REPLACE INTO app_meta(key, value) VALUES('master_verifier', ?)", (verifier,))
        self.db.conn.commit()
        self.key = key

    def unlock(self, master_password: str) -> bool:
        rows = self.db.conn.execute("SELECT key, value FROM app_meta").fetchall()
        meta = {row["key"]: row["value"] for row in rows}
        if not meta:
            return False
        kdf_config = KdfConfig.from_meta(meta)
        key = derive_key(master_password, kdf_config)
        if verify_master_key(key, meta["master_verifier"]):
            self.key = key
            return True
        return False

    def lock(self) -> None:
        self.key = None

    def _require_key(self) -> bytes:
        if not self.key:
            raise RuntimeError("Vault is locked")
        return self.key

    def list_folders(self) -> list[Folder]:
        rows = self.db.conn.execute("SELECT * FROM folders ORDER BY name COLLATE NOCASE").fetchall()
        return [Folder(id=r["id"], name=r["name"], created_at=datetime.fromisoformat(r["created_at"])) for r in rows]

    def create_folder(self, name: str) -> int:
        cur = self.db.conn.execute("INSERT INTO folders(name) VALUES(?)", (name.strip(),))
        self.db.conn.commit()
        return int(cur.lastrowid)

    def rename_folder(self, folder_id: int, new_name: str) -> None:
        self.db.conn.execute("UPDATE folders SET name = ? WHERE id = ?", (new_name.strip(), folder_id))
        self.db.conn.commit()

    def delete_folder(self, folder_id: int) -> None:
        self.db.conn.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
        self.db.conn.commit()

    def _row_to_entry(self, row) -> Entry:
        key = self._require_key()
        return Entry(
            id=row["id"],
            folder_id=row["folder_id"],
            type=EntryType(row["type"]),
            title=row["title"],
            username=row["username"],
            password=decrypt_text(key, row["password_enc"]) if row["password_enc"] else "",
            url=row["url"],
            ip=row["ip"],
            notes=decrypt_text(key, row["notes_enc"]) if row["notes_enc"] else "",
            totp_secret=decrypt_text(key, row["totp_secret_enc"]) if row["totp_secret_enc"] else "",
            tags=row["tags"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def list_entries(self, folder_id: Optional[int] = None, search: str = "") -> list[Entry]:
        query = "SELECT * FROM entries"
        params: list[object] = []
        clauses = []

        if folder_id is None:
            pass
        elif folder_id == -1:
            clauses.append("folder_id IS NULL")
        else:
            clauses.append("folder_id = ?")
            params.append(folder_id)

        if search.strip():
            clauses.append("(title LIKE ? OR username LIKE ? OR url LIKE ? OR tags LIKE ?)")
            needle = f"%{search.strip()}%"
            params.extend([needle, needle, needle, needle])

        if clauses:
            query += " WHERE " + " AND ".join(clauses)

        query += " ORDER BY updated_at DESC, title COLLATE NOCASE"
        rows = self.db.conn.execute(query, tuple(params)).fetchall()
        return [self._row_to_entry(r) for r in rows]

    def get_entry(self, entry_id: int) -> Entry:
        row = self.db.conn.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()
        if row is None:
            raise KeyError(entry_id)
        return self._row_to_entry(row)

    def upsert_entry(
        self,
        entry_id: Optional[int],
        entry_type: EntryType,
        title: str,
        username: str,
        password: str,
        url: str,
        ip: str,
        notes: str,
        totp_secret: str,
        tags: str,
        folder_id: Optional[int],
    ) -> int:
        key = self._require_key()
        password_enc = encrypt_text(key, password) if password else ""
        notes_enc = encrypt_text(key, notes) if notes else ""
        totp_enc = encrypt_text(key, totp_secret) if totp_secret else ""

        if entry_id is None:
            cur = self.db.conn.execute(
                """
                INSERT INTO entries(folder_id, type, title, username, password_enc, url, ip, notes_enc, totp_secret_enc, tags)
                VALUES(?,?,?,?,?,?,?,?,?,?)
                """,
                (folder_id, entry_type.value, title, username, password_enc, url, ip, notes_enc, totp_enc, tags),
            )
            self.db.conn.commit()
            return int(cur.lastrowid)

        self.db.conn.execute(
            """
            UPDATE entries
            SET folder_id = ?, type = ?, title = ?, username = ?, password_enc = ?, url = ?, ip = ?,
                notes_enc = ?, totp_secret_enc = ?, tags = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (folder_id, entry_type.value, title, username, password_enc, url, ip, notes_enc, totp_enc, tags, entry_id),
        )
        self.db.conn.commit()
        return entry_id

    def delete_entry(self, entry_id: int) -> None:
        self.db.conn.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        self.db.conn.commit()

    def duplicate_entry(self, entry_id: int) -> int:
        e = self.get_entry(entry_id)
        return self.upsert_entry(
            None,
            e.type,
            f"{e.title} (copia)",
            e.username,
            e.password,
            e.url,
            e.ip,
            e.notes,
            e.totp_secret,
            e.tags,
            e.folder_id,
        )
