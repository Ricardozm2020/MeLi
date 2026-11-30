import base64
import os
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_NONCE = 12
_VERSION = b"\x01"


class Cipher:
    """AES-256-GCM for individual fields.

    Each value gets a fresh random nonce. ``aad`` binds a ciphertext to its
    context (for example the row id), so a value copied into another row
    fails to decrypt instead of silently moving data around.
    """

    def __init__(self, key: bytes) -> None:
        if len(key) != 32:
            raise ValueError("data key must be 32 bytes")
        self._aead = AESGCM(key)

    def encrypt(self, plaintext: str, aad: str = "") -> bytes:
        nonce = os.urandom(_NONCE)
        return _VERSION + nonce + self._aead.encrypt(nonce, plaintext.encode(), aad.encode())

    def decrypt(self, blob: bytes, aad: str = "") -> str:
        if blob[:1] != _VERSION:
            raise ValueError("unknown ciphertext version")
        nonce, ct = blob[1 : 1 + _NONCE], blob[1 + _NONCE :]
        return self._aead.decrypt(nonce, ct, aad.encode()).decode()


def load_or_create_key(data_dir: Path, key_b64: str | None = None) -> bytes:
    """Return the data key.

    Preferred: passed in (from the OS keychain via the desktop app).
    Fallback for development: a key file readable only by the current user.
    """
    if key_b64:
        return base64.b64decode(key_b64)
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / "data.key"
    if path.exists():
        return base64.b64decode(path.read_bytes())
    key = AESGCM.generate_key(bit_length=256)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(base64.b64encode(key))
    return key
