import hashlib
import json
import logging
import os
from base64 import b64decode
from datetime import datetime, timezone
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
import uvicorn

from shopee_service import build_post_video_task_metadata
from task_manager import create_task, get_task

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(message)s",
)

REQUEST_BODY_SECRET_KEY = os.getenv(
    "REQUEST_BODY_SECRET_KEY",
    "ShopeeServerRequestAPI-Fixed-Shared-Key-2026",
)

app = FastAPI(title="Server SAPI Python", version="1.0.0")


def create_key(secret: str) -> bytes:
    return hashlib.sha256(secret.encode("utf-8")).digest()


def decrypt_payload(payload: dict[str, Any]) -> dict[str, Any]:
    encrypted_data = payload.get("encryptedData")
    iv = payload.get("iv")
    auth_tag = payload.get("authTag")

    if not encrypted_data or not iv or not auth_tag:
        raise HTTPException(
            status_code=400,
            detail="Encrypted body must include encryptedData, iv and authTag",
        )

    key = create_key(REQUEST_BODY_SECRET_KEY)
    aesgcm = AESGCM(key)
    ciphertext = b64decode(encrypted_data) + b64decode(auth_tag)
    plaintext = aesgcm.decrypt(b64decode(iv), ciphertext, None)
    return json.loads(plaintext.decode("utf-8"))


async def decrypt_request_body(request: Request) -> dict[str, Any]:
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Request body must be valid JSON") from exc

    try:
        return decrypt_payload(body)
    except HTTPException:
        raise
    except Exception as exc:
        logging.exception("Error decrypting request body")
        raise HTTPException(
            status_code=400,
            detail="Invalid or unreadable encrypted request body",
        ) from exc


@app.middleware("http")
async def log_requests(request: Request, call_next):
    logging.info("%s %s", request.method, request.url.path)
    return await call_next(request)


@app.get("/")
def root():
    return {"message": "API is running successfully"}


@app.get("/api/health")
def health():
    return {
        "success": True,
        "message": "Server is healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/shopee/post-video")
def post_video(payload: dict[str, Any] = Depends(decrypt_request_body)):
    task = create_task(
        task_type="post_video",
        payload=payload,
        metadata=build_post_video_task_metadata(payload),
    )
    return JSONResponse(
        status_code=202,
        content={
            "success": True,
            "message": "Task tao bai dang da duoc khoi tao",
            "task": task,
        },
    )


@app.get("/api/shopee/post-video/tasks/{task_id}")
def get_post_video_task(task_id: str):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task khong ton tai")
    return {"success": True, "task": task}


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": exc.detail},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception):
    logging.exception("Unhandled server error")
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": str(exc) or "Internal server error"},
    )


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "3002")),
        reload=False,
    )
