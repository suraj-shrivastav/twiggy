"""Keyed digests for credentials and authenticated encryption for private columns."""

import hashlib
import hmac
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.settings import Settings


def _key(value: str) -> bytes:
    return hashlib.sha256(value.encode()).digest()


@dataclass(frozen=True, repr=False)
class Secrets:
    session: bytes
    csrf: bytes
    token: bytes
    data: bytes
    ip: bytes
    version: int

    @classmethod
    def from_settings(cls, settings: Settings) -> "Secrets":
        values = [
            settings.session_secret,
            settings.csrf_secret,
            settings.token_digest_secret,
            settings.data_encryption_key,
            settings.rate_limit_ip_secret,
        ]
        keys = []
        for value in values:
            if value is None or len(value.get_secret_value()) < 32:
                raise RuntimeError("application secrets must be set and at least 32 characters")
            keys.append(_key(value.get_secret_value()))
        session, csrf, token, data, ip = keys
        return cls(session, csrf, token, data, ip, settings.data_encryption_key_version)

    def seal(self, plaintext: bytes) -> bytes:
        nonce = os.urandom(12)
        return bytes([self.version]) + nonce + AESGCM(self.data).encrypt(nonce, plaintext, None)

    def unseal(self, sealed: bytes) -> bytes:
        if sealed[0] != self.version:
            raise ValueError("unknown key version")
        return AESGCM(self.data).decrypt(sealed[1:13], sealed[13:], None)


def digest(key: bytes, value: str) -> str:
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()
