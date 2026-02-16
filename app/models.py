from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class EntryType(str, Enum):
    PASSWORD = "password"
    NOTE = "note"


@dataclass(slots=True)
class Folder:
    id: int
    name: str
    created_at: datetime


@dataclass(slots=True)
class Entry:
    id: int
    folder_id: Optional[int]
    type: EntryType
    title: str
    username: str
    password: str
    url: str
    ip: str
    notes: str
    totp_secret: str
    tags: str
    created_at: datetime
    updated_at: datetime
