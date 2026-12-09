"""Builders for the downloadable files the assistant can produce."""

from __future__ import annotations

import csv
import io
import json
import re
import uuid
import zipfile
from urllib.parse import quote

from .attachments import safe_name
from .config import OUTPUT_DIR

MIME_BY_FORMAT = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
    "txt": "text/plain",
    "md": "text/markdown",
    "html": "text/html",
    "json": "application/json",
    "zip": "application/zip",
}

TEXT_FORMATS = {
    "txt", "md", "markdown", "json", "py", "js", "ts", "tsx", "jsx", "html", "htm", "css",
    "xml", "yaml", "yml", "sql", "sh", "c", "cpp", "java", "go", "rs", "php", "rb",
}

_RTL = re.compile(r"[\u0591-\u07FF\uFB1D-\uFDFD\uFE70-\uFEFF]")


def save_output(filename: str, data: bytes, mime: str, kind: str = "file") -> dict:
    asset_id = uuid.uuid4().hex
    name = safe_name(filename, "output")
    directory = OUTPUT_DIR / asset_id
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_bytes(data)
    asset = {
        "id": asset_id,
        "name": name,
        "size": len(data),
        "mime": mime,
        "kind": kind,
        "url": f"/api/assets/{asset_id}/{quote(name)}",
    }
    (directory / "meta.json").write_text(json.dumps(asset, ensure_ascii=False), encoding="utf-8")
    return asset


def load_output(asset_id: str) -> tuple[str, bytes, str] | None:
    if not re.fullmatch(r"[0-9a-f]{32}", asset_id or ""):
        return None
    directory = OUTPUT_DIR / asset_id
    meta_path = directory / "meta.json"
    if not meta_path.is_file():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    target = directory / str(meta.get("name") or "")
    if not target.is_file():
        return None
    return target.name, target.read_bytes(), str(meta.get("mime") or "application/octet-stream")


def _clean_inline(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", text)
    return text.replace("`", "")


def _apply_rtl(paragraph, text: str) -> None:
    if not _RTL.search(text):
        return
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement

    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paragraph._p.get_or_add_pPr().append(OxmlElement("w:bidi"))


def build_docx(content: str, title: str | None = None) -> bytes:
    from docx import Document
    from docx.shared import Pt

    document = Document()
    if title:
        heading = document.add_heading(_clean_inline(title), level=0)
        _apply_rtl(heading, title)

    lines = content.replace("\r\n", "\n").split("\n")
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()

        if stripped.startswith("```"):
            block: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                block.append(lines[index])
                index += 1
            index += 1
            if block:
                paragraph = document.add_paragraph()
                run = paragraph.add_run("\n".join(block))
                run.font.name = "Consolas"
                run.font.size = Pt(9)
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            table_lines: list[str] = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            rows = [
                [cell.strip() for cell in line.strip("|").split("|")]
                for line in table_lines
            ]
            rows = [row for row in rows if not all(set(cell) <= set("-: ") for cell in row)]
            if rows:
                table = document.add_table(rows=len(rows), cols=max(len(row) for row in rows))
                for row_index, row in enumerate(rows):
                    for column_index, cell in enumerate(row):
                        table.cell(row_index, column_index).text = _clean_inline(cell)
            continue

        index += 1
        if not stripped:
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        bullet_match = re.match(r"^[-*+]\s+(.*)$", stripped)
        numbered_match = re.match(r"^\d+[.)]\s+(.*)$", stripped)

        if heading_match:
            text = _clean_inline(heading_match.group(2))
            paragraph = document.add_heading(text, level=min(len(heading_match.group(1)), 4))
        elif bullet_match:
            text = _clean_inline(bullet_match.group(1))
            paragraph = document.add_paragraph(text, style="List Bullet")
        elif numbered_match:
            text = _clean_inline(numbered_match.group(1))
            paragraph = document.add_paragraph(text, style="List Number")
        else:
            text = _clean_inline(stripped.lstrip("> ").strip())
            paragraph = document.add_paragraph(text)
        _apply_rtl(paragraph, text)

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def build_xlsx(csv_text: str, sheet_name: str = "Sheet1") -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    rows = [row for row in csv.reader(io.StringIO(csv_text.replace("\r\n", "\n")))]
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = (sheet_name or "Sheet1")[:31]
    for row in rows:
        sheet.append(row)
    if rows:
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        sheet.freeze_panes = "A2"
        for index, column in enumerate(sheet.columns, start=1):
            width = max((len(str(cell.value or "")) for cell in column[:200]), default=8)
            sheet.column_dimensions[get_column_letter(index)].width = min(max(width + 2, 8), 60)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def build_zip(files: list[dict]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for item in files:
            if not isinstance(item, dict):
                continue
            name = safe_name(str(item.get("filename") or "file.txt"))
            content = item.get("content")
            if not isinstance(content, str):
                content = json_dumps(content)
            archive.writestr(name, content.encode("utf-8"))
    return buffer.getvalue()


def json_dumps(value) -> str:
    import json

    return json.dumps(value, ensure_ascii=False, indent=2)


def build_text(content: str, fmt: str) -> bytes:
    if fmt == "csv":
        # A BOM keeps Excel from mangling non-ASCII text.
        return content.encode("utf-8-sig")
    return content.encode("utf-8")
