from pathlib import Path

from app.crypto import new_kdf_config
from app.database import Database
from app.models import EntryType
from app.repository import VaultRepository


def test_repo_crud(tmp_path: Path) -> None:
    db = Database(tmp_path / "vault.db")
    db.init_schema()
    repo = VaultRepository(db)

    repo.initialize_vault("master-pass-123", new_kdf_config())
    fid = repo.create_folder("Trabajo")

    eid = repo.upsert_entry(
        None,
        EntryType.PASSWORD,
        "Github",
        "user",
        "secret",
        "https://github.com",
        "",
        "nota",
        "",
        "dev",
        fid,
    )

    e = repo.get_entry(eid)
    assert e.password == "secret"
    assert e.notes == "nota"

    repo.delete_entry(eid)
    assert repo.list_entries(folder_id=fid) == []
