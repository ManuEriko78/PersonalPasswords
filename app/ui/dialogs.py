from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from app.crypto import KdfConfig, new_kdf_config
from app.services import PasswordGenerator


class OnboardingDialog(QDialog):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Crear vault")
        self.password: str | None = None
        self.kdf_config: KdfConfig | None = None

        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_edit = QLineEdit()
        self.confirm_edit.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow("Contraseña maestra", self.pass_edit)
        form.addRow("Confirmar", self.confirm_edit)

        self.status = QLabel("")

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.status)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        p = self.pass_edit.text()
        c = self.confirm_edit.text()
        if len(p) < 10:
            self.status.setText("Usa al menos 10 caracteres.")
            return
        if p != c:
            self.status.setText("Las contraseñas no coinciden.")
            return
        self.password = p
        self.kdf_config = new_kdf_config()
        self.accept()


class UnlockDialog(QDialog):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Desbloquear vault")
        self.password: str | None = None

        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow("Contraseña maestra", self.pass_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        self.password = self.pass_edit.text()
        self.accept()


class FolderDialog(QDialog):
    def __init__(self, title: str, initial_name: str = "") -> None:
        super().__init__()
        self.setWindowTitle(title)
        self.folder_name: str | None = None

        self.name_edit = QLineEdit(initial_name)
        form = QFormLayout()
        form.addRow("Nombre", self.name_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Validación", "El nombre es obligatorio")
            return
        self.folder_name = name
        self.accept()


class PasswordGeneratorDialog(QDialog):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Generador de contraseñas")
        self.generated_password: str = ""
        self.generator = PasswordGenerator()

        self.length = QSpinBox()
        self.length.setRange(8, 64)
        self.length.setValue(16)

        self.upper = QCheckBox("Mayúsculas")
        self.upper.setChecked(True)
        self.lower = QCheckBox("Minúsculas")
        self.lower.setChecked(True)
        self.digits = QCheckBox("Números")
        self.digits.setChecked(True)
        self.symbols = QCheckBox("Símbolos")
        self.symbols.setChecked(True)
        self.ambiguous = QCheckBox("Excluir ambiguos")

        self.preview = QLineEdit()
        self.preview.setReadOnly(True)

        gen_btn = QPushButton("Generar")
        gen_btn.clicked.connect(self._generate)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        form = QFormLayout()
        form.addRow("Longitud", self.length)
        form.addRow(self.upper)
        form.addRow(self.lower)
        form.addRow(self.digits)
        form.addRow(self.symbols)
        form.addRow(self.ambiguous)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(gen_btn)
        layout.addWidget(self.preview)
        layout.addWidget(buttons)

        self._generate()

    def _generate(self) -> None:
        try:
            self.generated_password = self.generator.generate(
                self.length.value(),
                self.upper.isChecked(),
                self.lower.isChecked(),
                self.digits.isChecked(),
                self.symbols.isChecked(),
                self.ambiguous.isChecked(),
            )
            self.preview.setText(self.generated_password)
        except ValueError as exc:
            QMessageBox.warning(self, "Generador", str(exc))


class FileFormatDialog(QDialog):
    def __init__(self, title: str, save: bool) -> None:
        super().__init__()
        self.setWindowTitle(title)
        self.path: Path | None = None
        self.format: str | None = None
        self._save = save

        self.path_edit = QLineEdit()
        browse_btn = QPushButton("Seleccionar")
        browse_btn.clicked.connect(self._browse)

        row = QHBoxLayout()
        row.addWidget(self.path_edit)
        row.addWidget(browse_btn)

        self.format_edit = QLineEdit("json")

        form = QFormLayout()
        form.addRow("Archivo", row)
        form.addRow("Formato (csv/json/xml)", self.format_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _browse(self) -> None:
        if self._save:
            file_name, _ = QFileDialog.getSaveFileName(self, "Archivo", "", "All files (*)")
        else:
            file_name, _ = QFileDialog.getOpenFileName(self, "Archivo", "", "All files (*)")
        if file_name:
            self.path_edit.setText(file_name)

    def _on_accept(self) -> None:
        value = self.path_edit.text().strip()
        fmt = self.format_edit.text().strip().lower()
        if not value or fmt not in {"csv", "json", "xml"}:
            QMessageBox.warning(self, "Validación", "Ruta y formato válido son obligatorios")
            return
        self.path = Path(value)
        self.format = fmt
        self.accept()
