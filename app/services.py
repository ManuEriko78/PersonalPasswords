from __future__ import annotations

import csv
import json
import random
import string
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable

from app.models import EntryType
from app.repository import VaultRepository


class PasswordGenerator:
    def generate(
        self,
        length: int,
        use_upper: bool = True,
        use_lower: bool = True,
        use_digits: bool = True,
        use_symbols: bool = True,
        exclude_ambiguous: bool = False,
    ) -> str:
        pools = []
        if use_upper:
            pools.append(string.ascii_uppercase)
        if use_lower:
            pools.append(string.ascii_lowercase)
        if use_digits:
            pools.append(string.digits)
        if use_symbols:
            pools.append("!@#$%^&*()-_=+[]{}:;,.?")

        if not pools:
            raise ValueError("Debe seleccionar al menos un conjunto de caracteres")

        chars = "".join(pools)
        if exclude_ambiguous:
            ambiguous = set("O0Il1|`'")
            chars = "".join(c for c in chars if c not in ambiguous)

        if not chars:
            raise ValueError("No quedan caracteres tras excluir ambiguos")

        return "".join(random.SystemRandom().choice(chars) for _ in range(length))


class ImportExportService:
    def __init__(self, repo: VaultRepository) -> None:
        self.repo = repo

    def export_entries(self, path: Path, fmt: str, folder_id: int | None = None) -> None:
        entries = self.repo.list_entries(folder_id=folder_id)
        data = [
            {
                "id": e.id,
                "folder_id": e.folder_id,
                "type": e.type.value,
                "title": e.title,
                "username": e.username,
                "password": e.password,
                "url": e.url,
                "ip": e.ip,
                "notes": e.notes,
                "totp_secret": e.totp_secret,
                "tags": e.tags,
            }
            for e in entries
        ]
        if fmt == "json":
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        elif fmt == "csv":
            if not data:
                data = [
                    {k: "" for k in ["id", "folder_id", "type", "title", "username", "password", "url", "ip", "notes", "totp_secret", "tags"]}
                ]
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(data[0].keys()))
                writer.writeheader()
                writer.writerows(data)
        elif fmt == "xml":
            root = ET.Element("entries")
            for item in data:
                node = ET.SubElement(root, "entry")
                for k, v in item.items():
                    child = ET.SubElement(node, k)
                    child.text = "" if v is None else str(v)
            tree = ET.ElementTree(root)
            tree.write(path, encoding="utf-8", xml_declaration=True)
        else:
            raise ValueError(f"Formato no soportado: {fmt}")

    def import_entries(self, path: Path, fmt: str, folder_id: int | None = None) -> int:
        raw = self._load(path, fmt)
        imported = 0
        for item in raw:
            entry_type = EntryType(item.get("type", "password"))
            title = (item.get("title") or "").strip()
            if not title:
                continue
            username = (item.get("username") or "").strip()
            password = item.get("password") or ""
            notes = item.get("notes") or ""

            if entry_type == EntryType.PASSWORD and (not username or not password):
                continue

            self.repo.upsert_entry(
                None,
                entry_type,
                title,
                username,
                password,
                item.get("url") or "",
                item.get("ip") or "",
                notes,
                item.get("totp_secret") or "",
                item.get("tags") or "",
                folder_id if folder_id is not None else self._parse_folder_id(item.get("folder_id")),
            )
            imported += 1
        return imported

    @staticmethod
    def _parse_folder_id(raw: object) -> int | None:
        if raw in (None, "", "None"):
            return None
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None

    def _load(self, path: Path, fmt: str) -> Iterable[dict[str, object]]:
        if fmt == "json":
            return json.loads(path.read_text(encoding="utf-8"))
        if fmt == "csv":
            with path.open("r", encoding="utf-8") as f:
                return list(csv.DictReader(f))
        if fmt == "xml":
            root = ET.parse(path).getroot()
            out: list[dict[str, object]] = []
            for entry in root.findall("entry"):
                out.append({child.tag: child.text or "" for child in entry})
            return out
        raise ValueError(f"Formato no soportado: {fmt}")
