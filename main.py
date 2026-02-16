from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from app.config import DB_PATH
from app.database import Database
from app.repository import VaultRepository
from app.ui.dialogs import OnboardingDialog, UnlockDialog
from app.ui.main_window import MainWindow


def run() -> int:
    app = QApplication(sys.argv)
    db = Database(DB_PATH)
    db.init_schema()
    repo = VaultRepository(db)

    if not repo.is_initialized():
        onboard = OnboardingDialog()
        if not onboard.exec() or not onboard.password or not onboard.kdf_config:
            return 0
        repo.initialize_vault(onboard.password, onboard.kdf_config)
    else:
        unlock = UnlockDialog()
        if not unlock.exec() or not unlock.password:
            return 0
        if not repo.unlock(unlock.password):
            QMessageBox.critical(None, "Error", "Contraseña maestra inválida")
            return 1

    window = MainWindow(repo)
    window.show()
    code = app.exec()
    db.close()
    return code


if __name__ == "__main__":
    raise SystemExit(run())
