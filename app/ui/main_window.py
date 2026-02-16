from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QSplitter,
    QVBoxLayout,
    QWidget,
    QApplication,
)

from app.config import APP_NAME, CLIPBOARD_CLEAR_SECONDS
from app.models import EntryType
from app.repository import VaultRepository
from app.services import ImportExportService
from app.ui.dialogs import FileFormatDialog, FolderDialog, PasswordGeneratorDialog


class MainWindow(QMainWindow):
    def __init__(self, repo: VaultRepository) -> None:
        super().__init__()
        self.repo = repo
        self.io = ImportExportService(repo)
        self.current_folder_filter: Optional[int] = None
        self.current_entry_id: Optional[int] = None
        self.setWindowTitle(APP_NAME)
        self.resize(1200, 760)

        root = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(self._build_left_panel())
        root.addWidget(self._build_right_panel())
        root.setSizes([320, 880])
        self.setCentralWidget(root)

        self.refresh_folders()
        self.refresh_entries()

    def _build_left_panel(self) -> QWidget:
        panel = QWidget()
        lay = QVBoxLayout(panel)

        lay.addWidget(QLabel("Carpetas"))
        self.folder_list = QListWidget()
        self.folder_list.itemClicked.connect(self._select_folder)
        lay.addWidget(self.folder_list)

        row = QHBoxLayout()
        add_btn = QPushButton("Nueva")
        add_btn.clicked.connect(self._create_folder)
        ren_btn = QPushButton("Renombrar")
        ren_btn.clicked.connect(self._rename_folder)
        del_btn = QPushButton("Eliminar")
        del_btn.clicked.connect(self._delete_folder)
        row.addWidget(add_btn)
        row.addWidget(ren_btn)
        row.addWidget(del_btn)
        lay.addLayout(row)

        lay.addWidget(QLabel("Acciones"))
        new_pass = QPushButton("Nueva contraseña")
        new_pass.clicked.connect(lambda: self._new_entry(EntryType.PASSWORD))
        new_note = QPushButton("Nueva nota")
        new_note.clicked.connect(lambda: self._new_entry(EntryType.NOTE))
        generator = QPushButton("Generador")
        generator.clicked.connect(self._open_generator)
        imp_btn = QPushButton("Importar")
        imp_btn.clicked.connect(self._import_entries)
        exp_btn = QPushButton("Exportar")
        exp_btn.clicked.connect(self._export_entries)
        lock_btn = QPushButton("Bloquear vault")
        lock_btn.clicked.connect(self._lock_vault)

        for btn in (new_pass, new_note, generator, imp_btn, exp_btn, lock_btn):
            lay.addWidget(btn)

        return panel

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        lay = QVBoxLayout(panel)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Buscar título, usuario, URL o tags")
        self.search_edit.textChanged.connect(self.refresh_entries)

        self.entries_list = QListWidget()
        self.entries_list.itemClicked.connect(self._select_entry)

        self.empty_label = QLabel("Selecciona o crea una entrada")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.type_combo = QComboBox()
        self.type_combo.addItems([EntryType.PASSWORD.value, EntryType.NOTE.value])

        self.title_edit = QLineEdit()
        self.username_edit = QLineEdit()
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.show_password = QCheckBox("Mostrar")
        self.show_password.stateChanged.connect(self._toggle_password)
        self.url_edit = QLineEdit()
        self.ip_edit = QLineEdit()
        self.notes_edit = QPlainTextEdit()
        self.totp_edit = QLineEdit()
        self.tags_edit = QLineEdit()

        copy_user = QPushButton("Copiar usuario")
        copy_user.clicked.connect(lambda: self._copy_clipboard(self.username_edit.text()))
        copy_pass = QPushButton("Copiar contraseña")
        copy_pass.clicked.connect(lambda: self._copy_clipboard(self.password_edit.text()))

        form = QFormLayout()
        form.addRow("Tipo", self.type_combo)
        form.addRow("Título*", self.title_edit)
        form.addRow("Usuario*", self.username_edit)

        pass_row = QHBoxLayout()
        pass_row.addWidget(self.password_edit)
        pass_row.addWidget(self.show_password)
        form.addRow("Contraseña*", pass_row)
        form.addRow("URL", self.url_edit)
        form.addRow("IP", self.ip_edit)
        form.addRow("Notas", self.notes_edit)
        form.addRow("2FA secret", self.totp_edit)
        form.addRow("Tags", self.tags_edit)

        buttons = QHBoxLayout()
        save_btn = QPushButton("Guardar cambios")
        save_btn.clicked.connect(self._save_entry)
        del_btn = QPushButton("Eliminar")
        del_btn.clicked.connect(self._delete_entry)
        dup_btn = QPushButton("Duplicar")
        dup_btn.clicked.connect(self._duplicate_entry)

        buttons.addWidget(save_btn)
        buttons.addWidget(del_btn)
        buttons.addWidget(dup_btn)
        buttons.addWidget(copy_user)
        buttons.addWidget(copy_pass)

        lay.addWidget(self.search_edit)
        lay.addWidget(self.entries_list)
        lay.addWidget(self.empty_label)
        lay.addLayout(form)
        lay.addLayout(buttons)

        return panel

    def refresh_folders(self) -> None:
        self.folder_list.clear()
        all_item = QListWidgetItem("Todas")
        all_item.setData(Qt.ItemDataRole.UserRole, None)
        self.folder_list.addItem(all_item)

        none_item = QListWidgetItem("Sin carpeta")
        none_item.setData(Qt.ItemDataRole.UserRole, -1)
        self.folder_list.addItem(none_item)

        for folder in self.repo.list_folders():
            item = QListWidgetItem(folder.name)
            item.setData(Qt.ItemDataRole.UserRole, folder.id)
            self.folder_list.addItem(item)

    def refresh_entries(self) -> None:
        self.entries_list.clear()
        items = self.repo.list_entries(folder_id=self.current_folder_filter, search=self.search_edit.text())
        for e in items:
            item = QListWidgetItem(f"[{e.type.value}] {e.title}")
            item.setData(Qt.ItemDataRole.UserRole, e.id)
            self.entries_list.addItem(item)

    def _select_folder(self, item: QListWidgetItem) -> None:
        self.current_folder_filter = item.data(Qt.ItemDataRole.UserRole)
        self.refresh_entries()

    def _create_folder(self) -> None:
        dlg = FolderDialog("Nueva carpeta")
        if dlg.exec() and dlg.folder_name:
            self.repo.create_folder(dlg.folder_name)
            self.refresh_folders()

    def _rename_folder(self) -> None:
        item = self.folder_list.currentItem()
        if not item:
            return
        folder_id = item.data(Qt.ItemDataRole.UserRole)
        if folder_id in (None, -1):
            return
        dlg = FolderDialog("Renombrar carpeta", item.text())
        if dlg.exec() and dlg.folder_name:
            self.repo.rename_folder(folder_id, dlg.folder_name)
            self.refresh_folders()

    def _delete_folder(self) -> None:
        item = self.folder_list.currentItem()
        if not item:
            return
        folder_id = item.data(Qt.ItemDataRole.UserRole)
        if folder_id in (None, -1):
            return
        if QMessageBox.question(self, "Confirmar", "¿Eliminar carpeta? Las entradas pasarán a 'Sin carpeta'.") != QMessageBox.StandardButton.Yes:
            return
        self.repo.delete_folder(folder_id)
        self.current_folder_filter = None
        self.refresh_folders()
        self.refresh_entries()

    def _new_entry(self, entry_type: EntryType) -> None:
        self.current_entry_id = None
        self.type_combo.setCurrentText(entry_type.value)
        self.title_edit.clear()
        self.username_edit.clear()
        self.password_edit.clear()
        self.url_edit.clear()
        self.ip_edit.clear()
        self.notes_edit.clear()
        self.totp_edit.clear()
        self.tags_edit.clear()
        self.empty_label.setText("Creando nueva entrada")

    def _select_entry(self, item: QListWidgetItem) -> None:
        entry_id = item.data(Qt.ItemDataRole.UserRole)
        entry = self.repo.get_entry(entry_id)
        self.current_entry_id = entry.id
        self.type_combo.setCurrentText(entry.type.value)
        self.title_edit.setText(entry.title)
        self.username_edit.setText(entry.username)
        self.password_edit.setText(entry.password)
        self.url_edit.setText(entry.url)
        self.ip_edit.setText(entry.ip)
        self.notes_edit.setPlainText(entry.notes)
        self.totp_edit.setText(entry.totp_secret)
        self.tags_edit.setText(entry.tags)
        self.empty_label.setText(f"Editando: {entry.title}")

    def _save_entry(self) -> None:
        entry_type = EntryType(self.type_combo.currentText())
        title = self.title_edit.text().strip()
        username = self.username_edit.text().strip()
        password = self.password_edit.text()

        if not title:
            QMessageBox.warning(self, "Validación", "Título obligatorio")
            return
        if entry_type == EntryType.PASSWORD and (not username or not password):
            QMessageBox.warning(self, "Validación", "Usuario y contraseña obligatorios para tipo password")
            return

        folder = self.current_folder_filter
        if folder == -1:
            folder = None

        self.current_entry_id = self.repo.upsert_entry(
            self.current_entry_id,
            entry_type,
            title,
            username,
            password,
            self.url_edit.text().strip(),
            self.ip_edit.text().strip(),
            self.notes_edit.toPlainText(),
            self.totp_edit.text().strip(),
            self.tags_edit.text().strip(),
            folder,
        )
        self.refresh_entries()
        QMessageBox.information(self, "OK", "Entrada guardada")

    def _delete_entry(self) -> None:
        if not self.current_entry_id:
            return
        if QMessageBox.question(self, "Confirmar", "¿Eliminar entrada?") != QMessageBox.StandardButton.Yes:
            return
        self.repo.delete_entry(self.current_entry_id)
        self.current_entry_id = None
        self.refresh_entries()
        self._new_entry(EntryType.PASSWORD)

    def _duplicate_entry(self) -> None:
        if not self.current_entry_id:
            return
        self.repo.duplicate_entry(self.current_entry_id)
        self.refresh_entries()

    def _toggle_password(self) -> None:
        self.password_edit.setEchoMode(
            QLineEdit.EchoMode.Normal if self.show_password.isChecked() else QLineEdit.EchoMode.Password
        )

    def _copy_clipboard(self, text: str) -> None:
        if not text:
            return
        cb = QApplication.clipboard()
        cb.setText(text)
        self.statusBar().showMessage(f"Copiado ✅. Se limpiará en {CLIPBOARD_CLEAR_SECONDS}s", 2500)

        def clear_clipboard() -> None:
            if cb.text() == text:
                cb.clear(mode=cb.Mode.Clipboard)

        QTimer.singleShot(CLIPBOARD_CLEAR_SECONDS * 1000, clear_clipboard)

    def _open_generator(self) -> None:
        dlg = PasswordGeneratorDialog()
        if dlg.exec():
            self.password_edit.setText(dlg.generated_password)

    def _import_entries(self) -> None:
        dlg = FileFormatDialog("Importar", save=False)
        if dlg.exec() and dlg.path and dlg.format:
            count = self.io.import_entries(dlg.path, dlg.format, None if self.current_folder_filter in (None, -1) else self.current_folder_filter)
            self.refresh_entries()
            QMessageBox.information(self, "Importar", f"Importadas {count} entradas")

    def _export_entries(self) -> None:
        dlg = FileFormatDialog("Exportar", save=True)
        if dlg.exec() and dlg.path and dlg.format:
            QMessageBox.warning(self, "Aviso", "La exportación se realiza en texto claro. Maneja el archivo con cuidado.")
            self.io.export_entries(dlg.path, dlg.format, self.current_folder_filter)
            QMessageBox.information(self, "Exportar", "Exportación completada")

    def _lock_vault(self) -> None:
        self.repo.lock()
        self.close()
