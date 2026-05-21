import hashlib
import json
import os
from base64 import b64encode
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from curl_cffi import requests as curl_requests
from dotenv import load_dotenv

load_dotenv()

REQUEST_BODY_SECRET_KEY = os.getenv(
    "REQUEST_BODY_SECRET_KEY",
    "ShopeeServerRequestAPI-Fixed-Shared-Key-2026",
)
TARGET_URL = os.getenv("TEST_API_URL", "http://localhost:3001/api/shopee/post-video")


def create_key(secret: str) -> bytes:
    return hashlib.sha256(secret.encode("utf-8")).digest()


def encrypt_payload(payload: dict[str, Any]) -> dict[str, str]:
    key = create_key(REQUEST_BODY_SECRET_KEY)
    aesgcm = AESGCM(key)
    iv = os.urandom(12)
    encrypted = aesgcm.encrypt(iv, json.dumps(payload).encode("utf-8"), None)
    ciphertext = encrypted[:-16]
    auth_tag = encrypted[-16:]
    return {
        "encryptedData": b64encode(ciphertext).decode("utf-8"),
        "iv": b64encode(iv).decode("utf-8"),
        "authTag": b64encode(auth_tag).decode("utf-8"),
    }


def main() -> None:
    payload = {
        "proxy": "http://username:password@127.0.0.1:8000",
        "cookie": "SPC_U=1474222834; SPC_CLIENTID=test-client-id",
        "caption": "Video first time",
        "hashtags": [],
        "links": [],
        "username": "",
        "country": "ph",
        "video": {
            "url": "https://down-sp-ph.vod.susercontent.com/api/v4/11110124/example.mp4",
            "video_id": "ph-11110124-example",
            "cover": "https://down-ph.img.susercontent.com/ph-11110124-example",
            "size": 8853018,
            "duration": 35034,
            "watermark_cover_url": "ph-11110124-example",
        },
    }
    encrypted_body = encrypt_payload(payload)
    response = curl_requests.post(TARGET_URL, json=encrypted_body, timeout=30.0)
    print("Response status:", response.status_code)
    print("Response body:", response.text)


if __name__ == "__main__":
    main()
