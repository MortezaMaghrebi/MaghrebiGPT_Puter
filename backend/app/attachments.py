"""Attachment handling: classification, local storage, text extraction and
conversion into Puter chat content blocks."""

from __future__ import annotations

import base64
import csv
import io
import json
import mimetypes
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import puter, stl
from .config import (
    MAX_INLINE_IMAGE_BYTES,
    MAX_STT_BYTES,
    MAX_TEXT_CHARS,
    UPLOAD_DIR,
)

IMAGE_EXT = {"png", "jpg", "jpeg", "webp", "gif", "bmp"}
PDF_EXT = {"pdf"}
DOCX_EXT = {"docx"}
SHEET_EXT = {"xlsx", "xlsm", "csv", "tsv"}
AUDIO_EXT = {"mp3", "wav", "m4a", "ogg", "oga", "flac", "aac", "opus"}
VIDEO_EXT = {"mp4", "webm", "mov", "mkv"}
TEXT_EXT = {
    "txt", "md", "markdown", "json", "jsonl", "py", "js", "jsx", "ts", "tsx", "html", "htm",
    "css", "scss", "xml", "yaml", "yml", "toml", "ini", "cfg", "log", "sh", "bat", "ps1",
    "sql", "c", "h", "cpp", "hpp", "cs", "java", "go", "rs", "php", "rb", "swift", "kt",
    "lua", "r", "pl", "vue", "svelte", "env", "dockerfile", "makefile",
}

_UNSAFE = re.compile(r"[\\/:*?\"<>|\x00-\x1f]")


def safe_name(name: str, fallback: str = "file") -> str:
    cleaned = _UNSAFE.sub("_", (name or "").strip()).strip(". ")
    return (cleaned or fallback)[:120]


def extension(name: str) -> str:
    suffix = Path(name or "").suffix.lower().lstrip(".")
    return suffix


def classify(name: str, mime: str | None) -> str:
    ext = extension(name)
    mime = (mime or "").lower()
    if ext == "stl" or mime == "model/stl":
        return "stl"
    if ext in IMAGE_EXT or mime.startswith("image/"):
        return "image"
    if ext in PDF_EXT or mime == "application/pdf":
        return "pdf"
    if ext in DOCX_EXT:
        return "docx"
    if ext in SHEET_EXT:
        return "sheet"
    if ext in AUDIO_EXT or mime.startswith("audio/"):
        return "audio"
    if ext in VIDEO_EXT or mime.startswith("video/"):
        return "video"
    if ext in TEXT_EXT or mime.startswith("text/") or mime in ("application/json", "application/xml"):
        return "text"
    return "other"


def _decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def _clip(text: str) -> str:
    if len(text) <= MAX_TEXT_CHARS:
        return text
    return f"{text[:MAX_TEXT_CHARS]}\n...[ادامه متن حذف شد: {len(text) - MAX_TEXT_CHARS} کاراکتر]"


def _rows_to_csv(rows: list[list[str]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerows(rows)
    return buffer.getvalue()


def _extract_docx(data: bytes) -> str:
    from docx import Document

    document = Document(io.BytesIO(data))
    parts: list[str] = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            parts.append(paragraph.text)
    for table in document.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip().replace("\n", " ") for cell in row.cells))
    return "\n".join(parts)


def _extract_xlsx(data: bytes) -> tuple[str, dict | None]:
    from openpyxl import load_workbook

    workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    sections: list[str] = []
    preview: dict | None = None
    try:
        for sheet in workbook.worksheets:
            rows = [
                ["" if value is None else str(value) for value in row]
                for row in sheet.iter_rows(values_only=True)
            ]
            rows = [row for row in rows if any(cell.strip() for cell in row)]
            if not rows:
                continue
            sections.append(f"## Sheet: {sheet.title}\n{_rows_to_csv(rows)}")
            if preview is None:
                width = min(len(rows[0]), 8)
                preview = {
                    "type": "table",
                    "sheet": sheet.title,
                    "columns": rows[0][:width],
                    "rows": [row[:width] for row in rows[1:16]],
                    "totalRows": len(rows) - 1,
                }
    finally:
        workbook.close()
    return "\n\n".join(sections), preview


def _extract_csv(text: str) -> tuple[str, dict | None]:
    rows: list[list[str]] = []
    try:
        header = text[:4096].split("\n")[0]
        delimiter = "\t" if "\t" in header and "," not in header else ","
        rows = [row for row in csv.reader(io.StringIO(text), delimiter=delimiter)]
    except csv.Error:
        rows = []
    preview = None
    if rows:
        width = min(len(rows[0]), 8)
        preview = {
            "type": "table",
            "columns": rows[0][:width],
            "rows": [row[:width] for row in rows[1:16]],
            "totalRows": len(rows) - 1,
        }
    return text, preview


def _extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    pages = []
    for page in reader.pages[:60]:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            continue
    return "\n\n".join(part for part in pages if part.strip())


def raw_path(attachment_id: str) -> Path:
    return UPLOAD_DIR / attachment_id / "raw"


def _meta_path(attachment_id: str) -> Path:
    return UPLOAD_DIR / attachment_id / "meta.json"


def load_meta(attachment_id: str) -> dict | None:
    if not re.fullmatch(r"[0-9a-f]{32}", attachment_id or ""):
        return None
    path = _meta_path(attachment_id)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def update_meta(attachment_id: str, **fields: Any) -> dict | None:
    meta = load_meta(attachment_id)
    if meta is None:
        return None
    meta.update(fields)
    _meta_path(attachment_id).write_text(
        json.dumps(meta, ensure_ascii=False), encoding="utf-8"
    )
    return meta


def save_upload(name: str, data: bytes, mime: str | None) -> dict:
    attachment_id = uuid.uuid4().hex
    kind = classify(name, mime)
    if not mime:
        mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    directory = UPLOAD_DIR / attachment_id
    directory.mkdir(parents=True, exist_ok=True)
    raw_path(attachment_id).write_bytes(data)

    text: str | None = None
    preview: dict | None = None
    warning: str | None = None

    if kind == "stl":
        mime = "model/stl"
        try:
            text = stl.inspect(data)
            preview = {"type": "stl", "url": f"/api/files/{attachment_id}/raw"}
        except ValueError:
            warning = "ساختار فایل STL معتبر نیست."
    elif kind == "docx":
        try:
            text = _clip(_extract_docx(data))
            preview = {"type": "text", "text": text[:1500]}
        except Exception as error:
            warning = f"متن فایل Word استخراج نشد: {error}"
    elif kind == "sheet":
        try:
            if extension(name) in ("csv", "tsv"):
                raw_text = _decode(data)
                text, preview = _extract_csv(raw_text)
                text = _clip(text)
            else:
                text, preview = _extract_xlsx(data)
                text = _clip(text)
        except Exception as error:
            warning = f"متن فایل جدولی استخراج نشد: {error}"
    elif kind == "text":
        text = _clip(_decode(data))
        preview = {"type": "text", "text": text[:1500]}
    elif kind == "pdf":
        try:
            extracted = _extract_pdf(data)
            text = _clip(extracted) if extracted.strip() else None
            preview = {"type": "text", "text": (text or "")[:1200]} if text else None
        except Exception:
            text = None
    elif kind == "image":
        preview = {"type": "image", "url": f"/api/files/{attachment_id}/raw"}
    elif kind == "audio":
        preview = {"type": "audio", "url": f"/api/files/{attachment_id}/raw"}
    elif kind == "video":
        preview = {"type": "video", "url": f"/api/files/{attachment_id}/raw"}
    else:
        decoded = _decode(data)
        if decoded and "\x00" not in decoded[:2000]:
            kind = "text"
            text = _clip(decoded)
            preview = {"type": "text", "text": text[:1500]}
        else:
            warning = "این نوع فایل پشتیبانی نمی‌شود."

    meta = {
        "id": attachment_id,
        "name": safe_name(name),
        "size": len(data),
        "mime": mime,
        "kind": kind,
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "text": text,
        "transcript": None,
        "preview": preview,
        "warning": warning,
        "puterPath": None,
    }
    _meta_path(attachment_id).write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return meta


def public_meta(meta: dict) -> dict:
    """The attachment as the browser needs it (no extracted text body)."""
    return {
        "id": meta["id"],
        "name": meta["name"],
        "size": meta["size"],
        "mime": meta["mime"],
        "kind": meta["kind"],
        "preview": meta.get("preview"),
        "warning": meta.get("warning"),
        "transcript": meta.get("transcript"),
    }


def data_uri(meta: dict) -> str:
    data = raw_path(meta["id"]).read_bytes()
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{meta['mime']};base64,{encoded}"


async def ensure_remote(meta: dict, token: str) -> str:
    if meta.get("puterPath"):
        return meta["puterPath"]
    data = raw_path(meta["id"]).read_bytes()
    remote_name = f"{meta['id'][:8]}-{meta['name']}"
    path = await puter.upload_to_fs(token, remote_name, data, meta["mime"])
    update_meta(meta["id"], puterPath=path)
    meta["puterPath"] = path
    return path


async def transcribe(meta: dict, token: str) -> str:
    if meta.get("transcript"):
        return meta["transcript"]
    data = raw_path(meta["id"]).read_bytes()
    if len(data) > MAX_STT_BYTES:
        raise puter.PuterError("فایل صوتی بزرگ‌تر از ۲۵ مگابایت است.", 400, "input_too_large")
    args = {"file": f"data:{meta['mime']};base64,{base64.b64encode(data).decode('ascii')}"}
    result = await puter.driver_json(
        token, "puter-speech2txt", "ai-speech2txt", "transcribe", args
    )
    if isinstance(result, dict):
        text = result.get("text") or ""
    else:
        text = str(result or "")
    if not text.strip():
        raise puter.PuterError("متنی از فایل صوتی استخراج نشد.", 502, "empty_transcript")
    update_meta(meta["id"], transcript=text)
    meta["transcript"] = text
    return text


def _text_block(label: str, body: str) -> dict:
    return {"type": "text", "text": f"--- {label} ---\n{body}\n--- end of {label} ---"}


async def build_content(
    text: str, attachments: list[dict], token: str
) -> tuple[str | list[dict], list[str]]:
    """Turn the user's message and attachments into Puter message content."""
    if not attachments:
        return text, []

    blocks: list[dict] = []
    warnings: list[str] = []

    for meta in attachments:
        kind = meta["kind"]
        label = f"file: {meta['name']}"
        try:
            if kind == "image":
                if meta["size"] <= MAX_INLINE_IMAGE_BYTES:
                    url = data_uri(meta)
                else:
                    try:
                        url = await ensure_remote(meta, token)
                    except puter.PuterError as error:
                        warnings.append(f"آپلود «{meta['name']}» روی Puter ناموفق بود: {error.message}")
                        url = data_uri(meta)
                blocks.append({"type": "image_url", "image_url": {"url": url}})
            elif kind == "pdf":
                try:
                    path = await ensure_remote(meta, token)
                    blocks.append({"type": "file", "puter_path": path})
                except puter.PuterError as error:
                    warnings.append(f"آپلود PDF «{meta['name']}» ناموفق بود: {error.message}")
                    if meta.get("text"):
                        blocks.append(_text_block(label, meta["text"]))
                    else:
                        blocks.append(_text_block(label, "[PDF could not be read]"))
            elif kind == "video":
                path = await ensure_remote(meta, token)
                blocks.append({"type": "video_url", "video_url": {"url": path}})
            elif kind == "audio":
                transcript = await transcribe(meta, token)
                blocks.append(_text_block(f"audio transcript: {meta['name']}", transcript))
            elif meta.get("text"):
                blocks.append(_text_block(label, meta["text"]))
            else:
                warnings.append(f"محتوای «{meta['name']}» قابل استخراج نبود.")
        except puter.PuterError as error:
            warnings.append(f"«{meta['name']}»: {error.message}")

    if text.strip():
        blocks.append({"type": "text", "text": text})
    if not blocks:
        return text, warnings
    return blocks, warnings
