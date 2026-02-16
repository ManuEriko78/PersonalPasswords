from app.crypto import build_verifier, decrypt_text, derive_key, encrypt_text, new_kdf_config, verify_master_key


def test_encrypt_decrypt_roundtrip() -> None:
    cfg = new_kdf_config()
    key = derive_key("master-pass-123", cfg)
    enc = encrypt_text(key, "hola")
    assert decrypt_text(key, enc) == "hola"


def test_verifier() -> None:
    cfg = new_kdf_config()
    key = derive_key("master-pass-123", cfg)
    verifier = build_verifier(key)
    assert verify_master_key(key, verifier)
