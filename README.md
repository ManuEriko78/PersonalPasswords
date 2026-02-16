# Personal Passwords (Offline Desktop Vault)

Aplicación de escritorio offline en Python para gestionar contraseñas y notas, con almacenamiento local cifrado.

## Stack
- Python 3.11+
- UI: PySide6 (Qt)
- DB: SQLite
- Cifrado: Argon2id (fallback PBKDF2) + AES-256-GCM

## Funciones incluidas (MVP)
- Onboarding y desbloqueo con contraseña maestra.
- Carpetas (crear, renombrar, eliminar).
- CRUD de entradas tipo `password` y `note`.
- Cifrado de campos sensibles (`password`, `notes`, `totp_secret`).
- Generador de contraseñas (8-64, sets configurables).
- Import/Export en CSV, JSON y XML.
- Búsqueda por título/usuario/url/tags.
- Copiado a clipboard con timeout automático.

## Instalación y ejecución
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Seguridad
- No se guarda la contraseña maestra.
- Se almacena `salt` y parámetros KDF en `app_meta`.
- Se deriva clave de 256 bits por sesión desbloqueada.
- Verificación por descifrado de verificador (`master_verifier`).

## Build para Windows (.exe)
Recomendado:
```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name PersonalPasswords main.py
```
El ejecutable quedará en `dist/PersonalPasswords.exe`.

Alternativas:
- Nuitka (mejor ofuscación/rendimiento potencial).
- Briefcase (workflow nativo multiplataforma).
