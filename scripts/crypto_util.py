"""AES-256-GCM helpers shared by sync and setup scripts.

Format of an encrypted file: JSON {"v":1,"iv":<b64>,"ct":<b64>}.
ct includes the 16-byte GCM tag at the end, which is what WebCrypto expects.
The key is 32 random bytes, encoded base64url without padding.
"""
import base64
import json
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def b64url_decode(s: str) -> bytes:
    s = s.strip()
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def new_key() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).rstrip(b"=").decode()


def encrypt(obj, key: str) -> str:
    iv = os.urandom(12)
    ct = AESGCM(b64url_decode(key)).encrypt(iv, json.dumps(obj, separators=(",", ":")).encode(), None)
    return json.dumps({"v": 1, "iv": base64.b64encode(iv).decode(), "ct": base64.b64encode(ct).decode()})


def decrypt(text: str, key: str):
    d = json.loads(text)
    pt = AESGCM(b64url_decode(key)).decrypt(base64.b64decode(d["iv"]), base64.b64decode(d["ct"]), None)
    return json.loads(pt)
