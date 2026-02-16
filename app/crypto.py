from __future__ import annotations

import base64
import hashlib
import json
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

try:
    from argon2.low_level import Type, hash_secret_raw

    HAS_ARGON2 = True
except Exception:
    HAS_ARGON2 = False


@dataclass(slots=True)
class KdfConfig:
    method: str
    salt: bytes
    time_cost: int = 3
    memory_cost: int = 65536
    parallelism: int = 2
    iterations: int = 300000

    def to_meta(self) -> dict[str, str]:
        return {
            "kdf_method": self.method,
            "kdf_salt": base64.b64encode(self.salt).decode("utf-8"),
            "kdf_time_cost": str(self.time_cost),
            "kdf_memory_cost": str(self.memory_cost),
            "kdf_parallelism": str(self.parallelism),
            "kdf_iterations": str(self.iterations),
        }

    @classmethod
    def from_meta(cls, meta: dict[str, str]) -> "KdfConfig":
        return cls(
            method=meta["kdf_method"],
            salt=base64.b64decode(meta["kdf_salt"]),
            time_cost=int(meta.get("kdf_time_cost", "3")),
            memory_cost=int(meta.get("kdf_memory_cost", "65536")),
            parallelism=int(meta.get("kdf_parallelism", "2")),
            iterations=int(meta.get("kdf_iterations", "300000")),
        )


def new_kdf_config() -> KdfConfig:
    return KdfConfig(method="argon2id" if HAS_ARGON2 else "pbkdf2", salt=os.urandom(16))


def derive_key(master_password: str, kdf_config: KdfConfig) -> bytes:
    password_bytes = master_password.encode("utf-8")
    if kdf_config.method == "argon2id" and HAS_ARGON2:
        return hash_secret_raw(
            secret=password_bytes,
            salt=kdf_config.salt,
            time_cost=kdf_config.time_cost,
            memory_cost=kdf_config.memory_cost,
            parallelism=kdf_config.parallelism,
            hash_len=32,
            type=Type.ID,
        )

    return hashlib.pbkdf2_hmac(
        "sha256", password_bytes, kdf_config.salt, kdf_config.iterations, dklen=32
    )


def encrypt_text(key: bytes, plaintext: str) -> str:
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    payload = {"nonce": base64.b64encode(nonce).decode(), "ct": base64.b64encode(ciphertext).decode()}
    return base64.b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")


def decrypt_text(key: bytes, payload_b64: str) -> str:
    payload = json.loads(base64.b64decode(payload_b64).decode("utf-8"))
    nonce = base64.b64decode(payload["nonce"])
    ciphertext = base64.b64decode(payload["ct"])
    aesgcm = AESGCM(key)
    plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext.decode("utf-8")


def build_verifier(key: bytes) -> str:
    return encrypt_text(key, "vault-ok")


def verify_master_key(key: bytes, verifier: str) -> bool:
    try:
        return decrypt_text(key, verifier) == "vault-ok"
    except Exception:
        return False
