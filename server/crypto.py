"""Encrypts camera passwords / verification codes at rest (Fernet, key derived from SECRET_KEY)."""
from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken


class Vault:
    def __init__(self, secret_key: str):
        if not secret_key or len(secret_key) < 16:
            raise ValueError("SECRET_KEY kamida 16 belgidan iborat bo'lishi kerak")
        key = base64.urlsafe_b64encode(hashlib.sha256(secret_key.encode()).digest())
        self._f = Fernet(key)

    def encrypt(self, text: str | None) -> str | None:
        return None if text is None else self._f.encrypt(text.encode()).decode()

    def decrypt(self, token: str | None) -> str | None:
        if token is None:
            return None
        try:
            return self._f.decrypt(token.encode()).decode()
        except InvalidToken as e:
            raise ValueError("Shifrni ochib bo'lmadi (SECRET_KEY o'zgarganmi?)") from e
