"""
We implement:
1) AES-GCM (recommended): authenticated encryption (confidentiality + integrity).
2) AES-CBC: encryption only (no integrity) -> easier to misuse.
3) Fernet: uses AES-CBC + HMAC (integrity) with a safe token format.
"""
import os
import base64
from dataclasses import dataclass
from typing import Literal

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import padding, hashes, hmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.fernet import Fernet

CryptoMethod = Literal["AES_GCM", "AES_CBC", "FERNET"]


@dataclass
class CryptoKeys:
    aes_key_32: bytes      # 32 bytes = AES-256
    fernet_key: bytes      # urlsafe base64 key (32-byte raw inside)


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def load_or_create_keys(keys_dir: str = "keys") -> CryptoKeys:
    """
    Creates keys on first run and reuses them later.
    (In real systems, store keys in a secure secret manager.)
    """
    _ensure_dir(keys_dir)

    aes_path = os.path.join(keys_dir, "aes_key_32.bin")
    fernet_path = os.path.join(keys_dir, "fernet.key")

    if not os.path.exists(aes_path):
        with open(aes_path, "wb") as f:
            f.write(os.urandom(32))  # AES-256 key

    if not os.path.exists(fernet_path):
        with open(fernet_path, "wb") as f:
            f.write(Fernet.generate_key())

    with open(aes_path, "rb") as f:
        aes_key = f.read()

    with open(fernet_path, "rb") as f:
        fernet_key = f.read()

    if len(aes_key) != 32:
        raise ValueError("AES key must be 32 bytes (AES-256).")

    return CryptoKeys(aes_key_32=aes_key, fernet_key=fernet_key)


# ---------------------------
# AES-GCM (recommended)
# ---------------------------
def encrypt_aes_gcm(data: bytes, aes_key_32: bytes) -> str:
    nonce = os.urandom(12)  # typical 12 bytes for GCM
    aesgcm = AESGCM(aes_key_32)
    ciphertext = aesgcm.encrypt(nonce, data, associated_data=None)
    token = nonce + ciphertext
    return base64.b64encode(token).decode("utf-8")


def decrypt_aes_gcm(token_b64: str, aes_key_32: bytes) -> bytes:
    raw = base64.b64decode(token_b64.encode("utf-8"))
    nonce = raw[:12]
    ciphertext = raw[12:]
    aesgcm = AESGCM(aes_key_32)
    return aesgcm.decrypt(nonce, ciphertext, associated_data=None)

def encrypt_aes_cbc(data: bytes, aes_key_32: bytes, add_hmac: bool = False) -> str:
    iv = os.urandom(16)  # block size
    padder = padding.PKCS7(128).padder()
    padded = padder.update(data) + padder.finalize()

    cipher = Cipher(algorithms.AES(aes_key_32), modes.CBC(iv))
    enc = cipher.encryptor()
    ct = enc.update(padded) + enc.finalize()

    payload = iv + ct

    if add_hmac:
        h = hmac.HMAC(aes_key_32, hashes.SHA256())
        h.update(payload)
        tag = h.finalize()
        payload = payload + tag

    return base64.b64encode(payload).decode("utf-8")


def decrypt_aes_cbc(token_b64: str, aes_key_32: bytes, add_hmac: bool = False) -> bytes:
    raw = base64.b64decode(token_b64.encode("utf-8"))

    if add_hmac:
        payload, tag = raw[:-32], raw[-32:]
        h = hmac.HMAC(aes_key_32, hashes.SHA256())
        h.update(payload)
        h.verify(tag)  # raises if tampered
        raw = payload

    iv = raw[:16]
    ct = raw[16:]

    cipher = Cipher(algorithms.AES(aes_key_32), modes.CBC(iv))
    dec = cipher.decryptor()
    padded = dec.update(ct) + dec.finalize()

    unpadder = padding.PKCS7(128).unpadder()
    return unpadder.update(padded) + unpadder.finalize()


# ---------------------------
# Fernet (AES-CBC + HMAC)
# ---------------------------
def encrypt_fernet(data: bytes, fernet_key: bytes) -> str:
    f = Fernet(fernet_key)
    return f.encrypt(data).decode("utf-8")


def decrypt_fernet(token: str, fernet_key: bytes) -> bytes:
    f = Fernet(fernet_key)
    return f.decrypt(token.encode("utf-8"))


# ---------------------------
# Unified helpers
# ---------------------------
def encrypt_bytes(method: CryptoMethod, data: bytes, keys: CryptoKeys) -> str:
    if method == "AES_GCM":
        return encrypt_aes_gcm(data, keys.aes_key_32)
    if method == "AES_CBC":
        # CBC without integrity is risky; kept because the exercise asks for it.
        return encrypt_aes_cbc(data, keys.aes_key_32, add_hmac=False)
    if method == "FERNET":
        return encrypt_fernet(data, keys.fernet_key)
    raise ValueError(f"Unknown method: {method}")


def decrypt_bytes(method: CryptoMethod, token: str, keys: CryptoKeys) -> bytes:
    if method == "AES_GCM":
        return decrypt_aes_gcm(token, keys.aes_key_32)
    if method == "AES_CBC":
        return decrypt_aes_cbc(token, keys.aes_key_32, add_hmac=False)
    if method == "FERNET":
        return decrypt_fernet(token, keys.fernet_key)
    raise ValueError(f"Unknown method: {method}")
