"""FastAPI app: Puter proxy, attachment pipeline, tool loop and the chat stream."""

from __future__ import annotations

import json
import mimetypes
from typing import Any, AsyncIterator, Literal
from urllib.parse import quote

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import attachments, exporters, puter, tools
from .config import (
    FRONTEND_DIST,
    MAX_TOOL_ITERATIONS,
    MAX_UPLOAD_BYTES,
)

# The Windows registry maps `.js` to `text/plain`, which browsers refuse for module scripts.
for suffix, mime in (
    (".js", "text/javascript"),
    (".mjs", "text/javascript"),
    (".css", "text/css"),
    (".json", "application/json"),
    (".svg", "image/svg+xml"),
    (".woff2", "font/woff2"),
):
    mimetypes.add_type(mime, suffix)

app = FastAPI(title="MaghrebiGPT", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class MessageIn(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str = ""
    attachments: list[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    model: str
    messages: list[MessageIn]
    system: str | None = None
    temperature: float | None = None
    maxTokens: int | None = None
    tools: list[str] = Field(default_factory=list)
    webSearch: bool = False


class ImageRequest(BaseModel):
    prompt: str
    ratio: str | None = None
    quality: str | None = None
    model: str | None = None


class TtsRequest(BaseModel):
    text: str
    language: str | None = None
    voice: str | None = None
    provider: str | None = None
    model: str | None = None


class SttRequest(BaseModel):
    attachmentId: str


def token_from_header(authorization: str | None = Header(default=None)) -> str:
    if not authorization:
        raise HTTPException(401, {"message": "توکن Puter وارد نشده است.", "code": "token_required"})
    value = authorization[7:] if authorization.lower().startswith("bearer ") else authorization
    value = value.strip()
    if not value:
        raise HTTPException(401, {"message": "توکن Puter وارد نشده است.", "code": "token_required"})
    return value


def optional_token(authorization: str | None = Header(default=None)) -> str | None:
    if not authorization:
        return None
    value = authorization[7:] if authorization.lower().startswith("bearer ") else authorization
    return value.strip() or None


def _fail(error: puter.PuterError) -> HTTPException:
    status = error.status if 400 <= error.status < 600 else 502
    return HTTPException(status, {"message": error.message, "code": error.code})


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@app.get("/api/health")
async def health() -> dict:
    return {"ok": True}


@app.get("/api/models")
async def models(token: str = Depends(token_from_header)) -> dict:
    try:
        return {"models": await puter.list_models(token)}
    except puter.PuterError as error:
        raise _fail(error) from error


@app.post("/api/files")
async def upload(
    files: list[UploadFile] = File(...),
    token: str | None = Depends(optional_token),
) -> dict:
    results = []
    for upload_file in files:
        data = await upload_file.read()
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, {"message": "حجم فایل بیش از حد مجاز است.", "code": "input_too_large"})
        meta = attachments.save_upload(
            upload_file.filename or "file", data, upload_file.content_type
        )
        if token and meta["kind"] == "audio":
            try:
                await attachments.transcribe(meta, token)
            except puter.PuterError:
                pass
        results.append(attachments.public_meta(meta))
    return {"attachments": results}


@app.get("/api/files/{attachment_id}")
async def attachment_meta(attachment_id: str) -> dict:
    meta = attachments.load_meta(attachment_id)
    if meta is None:
        raise HTTPException(404, {"message": "پیوست یافت نشد.", "code": "not_found"})
    return attachments.public_meta(meta)


@app.get("/api/files/{attachment_id}/raw")
async def attachment_raw(attachment_id: str) -> Response:
    meta = attachments.load_meta(attachment_id)
    if meta is None:
        raise HTTPException(404, {"message": "پیوست یافت نشد.", "code": "not_found"})
    return Response(
        content=attachments.raw_path(attachment_id).read_bytes(),
        media_type=meta["mime"],
        headers={"Cache-Control": "private, max-age=3600"},
    )


@app.get("/api/assets/{asset_id}/{filename}")
async def asset(asset_id: str, filename: str, download: bool = False) -> Response:
    found = exporters.load_output(asset_id)
    if found is None:
        raise HTTPException(404, {"message": "فایل یافت نشد.", "code": "not_found"})
    name, data, mime = found
    headers = {"Cache-Control": "private, max-age=3600"}
    if download:
        headers["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(name)}"
    return Response(content=data, media_type=mime, headers=headers)


@app.post("/api/ai/image")
async def ai_image(request: ImageRequest, token: str = Depends(token_from_header)) -> dict:
    result = await tools.execute("generate_image", request.model_dump(exclude_none=True), token)
    if not result["ok"]:
        raise HTTPException(502, {"message": result["summary"], "code": "generation_failed"})
    return {"asset": result["assets"][0]}


@app.post("/api/ai/tts")
async def ai_tts(request: TtsRequest, token: str = Depends(token_from_header)) -> dict:
    result = await tools.execute("text_to_speech", request.model_dump(exclude_none=True), token)
    if not result["ok"]:
        raise HTTPException(502, {"message": result["summary"], "code": "generation_failed"})
    return {"asset": result["assets"][0]}


@app.post("/api/ai/stt")
async def ai_stt(request: SttRequest, token: str = Depends(token_from_header)) -> dict:
    meta = attachments.load_meta(request.attachmentId)
    if meta is None or meta["kind"] != "audio":
        raise HTTPException(404, {"message": "فایل صوتی یافت نشد.", "code": "not_found"})
    try:
        return {"text": await attachments.transcribe(meta, token)}
    except puter.PuterError as error:
        raise _fail(error) from error


async def _build_messages(request: ChatRequest, token: str) -> tuple[list[dict], list[str]]:
    messages: list[dict] = []
    warnings: list[str] = []

    system_parts = [
        part
        for part in ((request.system or "").strip(), tools.system_prompt(request.tools, request.webSearch))
        if part
    ]
    if system_parts:
        messages.append({"role": "system", "content": "\n\n".join(system_parts)})

    for message in request.messages:
        if message.role == "assistant":
            if message.content.strip():
                messages.append({"role": "assistant", "content": message.content})
            continue
        if message.role == "system":
            if message.content.strip():
                messages.append({"role": "system", "content": message.content})
            continue
        metas = []
        for attachment_id in message.attachments:
            meta = attachments.load_meta(attachment_id)
            if meta is None:
                warnings.append("یکی از پیوست‌های پیام دیگر در دسترس نیست.")
            else:
                metas.append(meta)
        content, attachment_warnings = await attachments.build_content(
            message.content, metas, token
        )
        warnings.extend(attachment_warnings)
        messages.append({"role": "user", "content": content})

    return messages, warnings


def _accumulate_usage(total: dict, chunk: dict) -> None:
    details = chunk.get("usageDetails") or {}
    if isinstance(details, dict):
        for key in ("inputTokens", "outputTokens", "reasoningTokens", "cacheReadTokens"):
            value = details.get(key)
            if isinstance(value, (int, float)):
                total[key] = total.get(key, 0) + value
    usage = chunk.get("usage") or {}
    if isinstance(usage, dict) and isinstance(usage.get("cost"), (int, float)):
        total["cost"] = total.get("cost", 0) + usage["cost"]


def _save_stream_image(image: Any) -> dict | None:
    url = None
    if isinstance(image, dict):
        inner = image.get("image_url")
        url = inner.get("url") if isinstance(inner, dict) else inner
        url = url or image.get("url")
    if not isinstance(url, str) or not url:
        return None
    decoded = puter.decode_data_uri(url)
    if not decoded:
        return None
    data, mime = decoded
    extension = tools.IMAGE_MIME_EXT.get(mime, "png")
    return exporters.save_output(f"model-image.{extension}", data, mime, "image")


async def _chat_stream(request: ChatRequest, token: str) -> AsyncIterator[str]:
    yield _sse({"type": "start", "model": request.model})
    try:
        messages, warnings = await _build_messages(request, token)
        for warning in warnings:
            yield _sse({"type": "warning", "message": warning})

        enabled = [name for name in request.tools if name in tools.TOOL_SCHEMAS]
        schemas: list[dict] = [tools.TOOL_SCHEMAS[name] for name in enabled]
        if request.webSearch:
            schemas.append({"type": "web_search"})

        usage_total: dict[str, Any] = {}

        for iteration in range(MAX_TOOL_ITERATIONS):
            args: dict[str, Any] = {
                "model": request.model,
                "messages": messages,
                "stream": True,
            }
            if request.temperature is not None:
                args["temperature"] = request.temperature
            if request.maxTokens:
                args["max_tokens"] = request.maxTokens
            if schemas:
                args["tools"] = schemas
                args["tool_choice"] = "auto"

            text_parts: list[str] = []
            calls: list[dict] = []
            pending: dict[str, dict] = {}

            async for chunk in puter.stream_chat(token, args):
                kind = chunk.get("type")
                if kind == "text":
                    text = chunk.get("text") or ""
                    if text:
                        text_parts.append(text)
                        yield _sse({"type": "text", "text": text})
                elif kind == "reasoning":
                    reasoning = chunk.get("reasoning") or ""
                    if reasoning:
                        yield _sse({"type": "reasoning", "text": reasoning})
                elif kind == "image":
                    asset = _save_stream_image(chunk.get("image"))
                    if asset:
                        yield _sse({"type": "asset", "asset": asset})
                elif kind == "tool_use_start":
                    call_id = str(chunk.get("id") or f"call_{len(calls) + len(pending)}")
                    pending[call_id] = {
                        "id": call_id,
                        "name": chunk.get("name"),
                        "partial": "",
                    }
                    yield _sse(
                        {"type": "tool_call", "id": call_id, "name": chunk.get("name"), "args": None}
                    )
                elif kind == "tool_input_delta":
                    call_id = str(chunk.get("id") or "")
                    entry = pending.setdefault(
                        call_id, {"id": call_id, "name": chunk.get("name"), "partial": ""}
                    )
                    entry["partial"] += chunk.get("partialJson") or ""
                elif kind == "tool_use":
                    call_id = str(chunk.get("id") or f"call_{len(calls)}")
                    pending.pop(call_id, None)
                    call = {
                        "id": call_id,
                        "name": chunk.get("name"),
                        "input": chunk.get("input") if isinstance(chunk.get("input"), dict) else {},
                    }
                    calls.append(call)
                    yield _sse(
                        {"type": "tool_call", "id": call_id, "name": call["name"], "args": call["input"]}
                    )
                elif kind == "usage":
                    _accumulate_usage(usage_total, chunk)
                    yield _sse(
                        {
                            "type": "usage",
                            "usage": chunk.get("usage"),
                            "usageDetails": chunk.get("usageDetails"),
                            "finishReason": chunk.get("finish_reason"),
                        }
                    )
                elif kind == "error":
                    raise puter.PuterError(
                        chunk.get("message") or "خطای سرویس گفتگو.",
                        chunk.get("status") or 502,
                        chunk.get("code"),
                    )

            for entry in pending.values():
                try:
                    parsed = json.loads(entry["partial"] or "{}")
                except json.JSONDecodeError:
                    parsed = {}
                call = {"id": entry["id"], "name": entry["name"], "input": parsed}
                calls.append(call)
                yield _sse(
                    {"type": "tool_call", "id": call["id"], "name": call["name"], "args": parsed}
                )

            if not calls:
                break

            messages.append(
                {
                    "role": "assistant",
                    "content": "".join(text_parts) or None,
                    "tool_calls": [
                        {
                            "id": call["id"],
                            "type": "function",
                            "function": {
                                "name": call["name"],
                                "arguments": json.dumps(call["input"], ensure_ascii=False),
                            },
                        }
                        for call in calls
                    ],
                }
            )

            for call in calls:
                result = await tools.execute(call["name"], call["input"], token)
                for asset in result.get("assets", []):
                    yield _sse({"type": "asset", "asset": asset})
                yield _sse(
                    {
                        "type": "tool_result",
                        "id": call["id"],
                        "name": call["name"],
                        "ok": result["ok"],
                        "summary": result["summary"],
                    }
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": json.dumps(
                            {
                                "ok": result["ok"],
                                "summary": result["summary"],
                                "files": [asset["name"] for asset in result.get("assets", [])],
                            },
                            ensure_ascii=False,
                        ),
                    }
                )

            if iteration == MAX_TOOL_ITERATIONS - 1:
                yield _sse({"type": "warning", "message": "حداکثر تعداد فراخوانی ابزار انجام شد."})

        if usage_total:
            yield _sse({"type": "usage_total", "usage": usage_total})
        yield _sse({"type": "done"})
    except puter.PuterError as error:
        yield _sse({"type": "error", "message": error.message, "code": error.code})
    except Exception as error:  # noqa: BLE001 - the stream must always terminate cleanly
        yield _sse({"type": "error", "message": str(error) or "خطای داخلی سرور."})


@app.post("/api/chat")
async def chat(request: ChatRequest, token: str = Depends(token_from_header)) -> StreamingResponse:
    return StreamingResponse(
        _chat_stream(request, token),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
else:

    @app.get("/")
    async def missing_frontend() -> dict:
        return {
            "message": "رابط کاربری ساخته نشده است. ابتدا `npm run build` را در پوشه frontend اجرا کنید."
        }
