from __future__ import annotations

from pathlib import Path

APP_NAME = "Personal Passwords"
APP_DIR = Path.home() / ".personal_passwords"
DB_PATH = APP_DIR / "vault.db"
CLIPBOARD_CLEAR_SECONDS = 20

APP_DIR.mkdir(parents=True, exist_ok=True)
