"""Async client for the Puter REST API (https://api.puter.com)."""

from __future__ import annotations

import base64
import json
import uuid
from typing import Any, AsyncIterator

import httpx

from .config import PUTER_API, PUTER_UPLOAD_DIR, REQUEST_TIMEOUT

DRIVER_CONTENT_TYPE = "text/plain;actually=json"


class PuterError(Exception):
    def __init__(self, message: str, status: int = 502, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


def _error_from(payload: Any, status: int) -> PuterError:
    if isinstance(payload, dict):
        message = payload.get("message") or payload.get("error")
        if isinstance(message, dict):
            message = message.get("message") or message.get("error")
        code = payload.get("code")
        if not message:
            message = json.dumps(payload, ensure_ascii=False)[:400]
        return PuterError(str(message), status, code)
    text = str(payload).strip()
    return PuterError(text[:400] or f"HTTP {status}", status)


def _unwrap(data: Any) -> Any:
    """Return the driver payload from a `{ success, result }` envelope."""
    if isinstance(data, dict):
        if data.get("success") is False:
            raise _error_from(data.get("error") or data, 502)
        if "result" in data:
            return data["result"]
    return data


async def list_models(token: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.get(f"{PUTER_API}/puterai/chat/models/details", headers=_auth(token))
        if response.status_code in (404, 501):
            models = await driver_json(token, "puter-chat-completion", "ai-chat", "models", {})
        elif response.status_code >= 400:
            raise _error_from(_safe_json(response), response.status_code)
        else:
            models = _unwrap(response.json()).get("models")
    if not isinstance(models, list):
        raise PuterError("پاسخ نامعتبر از فهرست مدل‌ها.", 502, "invalid_response")
    return models


def _safe_json(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return response.text


async def driver_call(
    token: str, interface: str, driver: str, method: str, args: dict
) -> tuple[str, bytes]:
    """Call a Puter driver and return `(content_type, body)` verbatim."""
    body = {"interface": interface, "driver": driver, "method": method, "args": args}
    headers = {**_auth(token), "Content-Type": DRIVER_CONTENT_TYPE}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.post(
            f"{PUTER_API}/drivers/call", content=json.dumps(body), headers=headers
        )
        if response.status_code >= 400:
            raise _error_from(_safe_json(response), response.status_code)
        return response.headers.get("content-type", ""), response.content


async def driver_json(
    token: str, interface: str, driver: str, method: str, args: dict
) -> Any:
    content_type, raw = await driver_call(token, interface, driver, method, args)
    if "json" in content_type or raw[:1] in (b"{", b"["):
        return _unwrap(json.loads(raw))
    raise PuterError("پاسخ غیرمنتظره از سرویس.", 502, "invalid_response")


async def _fetch_url(url: str) -> tuple[bytes, str]:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT, follow_redirects=True) as client:
        response = await client.get(url)
        if response.status_code >= 400:
            raise _error_from(_safe_json(response), response.status_code)
        return response.content, response.headers.get("content-type", "")


def decode_data_uri(value: str) -> tuple[bytes, str] | None:
    if not value.startswith("data:"):
        return None
    header, _, payload = value.partition(",")
    mime = header[5:].split(";")[0] or "application/octet-stream"
    if ";base64" in header:
        return base64.b64decode(payload), mime
    return payload.encode("utf-8"), mime


async def driver_binary(
    token: str, interface: str, driver: str, method: str, args: dict
) -> tuple[bytes, str]:
    """Call a driver that returns media. Handles raw bytes, JSON envelopes,
    data URIs and temporary hosted URLs."""
    content_type, raw = await driver_call(token, interface, driver, method, args)
    mime = content_type.split(";")[0] or "application/octet-stream"
    if "json" in content_type or raw[:1] in (b"{", b"["):
        payload = _unwrap(json.loads(raw))
        candidates: list[Any] = []
        if isinstance(payload, str):
            candidates.append(payload)
        elif isinstance(payload, dict):
            for key in ("url", "src", "image", "audio", "data", "base64", "b64_json", "image_url"):
                if key in payload:
                    value = payload[key]
                    if isinstance(value, dict):
                        value = value.get("url") or value.get("data")
                    candidates.append(value)
        for candidate in candidates:
            if not isinstance(candidate, str) or not candidate:
                continue
            decoded = decode_data_uri(candidate)
            if decoded:
                return decoded
            if candidate.startswith(("http://", "https://")):
                return await _fetch_url(candidate)
        raise PuterError("پاسخ رسانه‌ای قابل خواندن نبود.", 502, "invalid_response")
    return raw, mime


def _chunks_from_envelope(raw: bytes) -> list[dict]:
    """Convert a non-streamed chat response into the streaming chunk shape."""
    payload = _unwrap(json.loads(raw))
    if isinstance(payload, str):
        return [{"type": "text", "text": payload}]
    if not isinstance(payload, dict):
        raise PuterError("پاسخ نامعتبر از سرویس گفتگو.", 502, "invalid_response")
    message = payload.get("message") or {}
    chunks: list[dict] = []
    reasoning = message.get("reasoning")
    if isinstance(reasoning, str) and reasoning:
        chunks.append({"type": "reasoning", "reasoning": reasoning})
    content = message.get("content")
    if isinstance(content, list):
        content = "".join(
            block.get("text", "") for block in content if isinstance(block, dict)
        )
    if isinstance(content, str) and content:
        chunks.append({"type": "text", "text": content})
    for image in message.get("images") or []:
        chunks.append({"type": "image", "image": image})
    for call in message.get("tool_calls") or []:
        function = call.get("function") or {}
        try:
            arguments = json.loads(function.get("arguments") or "{}")
        except json.JSONDecodeError:
            arguments = {}
        chunks.append(
            {
                "type": "tool_use",
                "id": call.get("id"),
                "name": function.get("name"),
                "input": arguments,
            }
        )
    chunks.append(
        {
            "type": "usage",
            "usage": payload.get("usage"),
            "usageDetails": payload.get("usageDetails"),
            "finish_reason": payload.get("finish_reason"),
        }
    )
    return chunks


async def stream_chat(token: str, args: dict) -> AsyncIterator[dict]:
    """Yield chat chunks from `puter-chat-completion`. Streams NDJSON when the
    backend honours `stream: true`, otherwise normalizes a single JSON body."""
    body = {
        "interface": "puter-chat-completion",
        "driver": "ai-chat",
        "method": "complete",
        "args": args,
    }
    headers = {**_auth(token), "Content-Type": DRIVER_CONTENT_TYPE}
    timeout = httpx.Timeout(REQUEST_TIMEOUT, connect=30, read=REQUEST_TIMEOUT)
    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream(
            "POST", f"{PUTER_API}/drivers/call", content=json.dumps(body), headers=headers
        ) as response:
            if response.status_code >= 400:
                raw = await response.aread()
                try:
                    payload = json.loads(raw)
                except ValueError:
                    payload = raw.decode("utf-8", "replace")
                raise _error_from(payload, response.status_code)
            content_type = response.headers.get("content-type", "")
            if "ndjson" in content_type:
                async for line in response.aiter_lines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError:
                        continue
            else:
                for chunk in _chunks_from_envelope(await response.aread()):
                    yield chunk


async def upload_to_fs(
    token: str,
    filename: str,
    data: bytes,
    content_type: str,
    dir_path: str = PUTER_UPLOAD_DIR,
) -> str:
    """Upload a file to the user's Puter filesystem and return its path."""
    operation_id = str(uuid.uuid4())
    operation = {
        "op": "write",
        "dedupe_name": True,
        "overwrite": True,
        "create_missing_ancestors": True,
        "operation_id": operation_id,
        "path": dir_path,
        "name": filename,
        "item_upload_id": 0,
    }
    files = [
        ("operation_id", (None, operation_id)),
        ("operation", (None, json.dumps(operation))),
        ("fileinfo", (None, json.dumps({"name": filename, "type": content_type, "size": len(data)}))),
        ("file", (filename, data, content_type)),
    ]
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.post(f"{PUTER_API}/batch", headers=_auth(token), files=files)
        if response.status_code >= 400:
            raise _error_from(_safe_json(response), response.status_code)
        payload = response.json()

    results = payload.get("results") if isinstance(payload, dict) else None
    if not results:
        raise PuterError("آپلود فایل روی Puter ناموفق بود.", 502, "upload_failed")
    first = results[0]
    if isinstance(first, dict) and (
        first.get("error") or (isinstance(first.get("status"), int) and first["status"] != 200)
    ):
        raise _error_from(first, 502)
    return first.get("path") or f"{dir_path}/{filename}"
