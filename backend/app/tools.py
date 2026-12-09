"""Tools the model can call: file creation, image generation and speech."""

from __future__ import annotations

import re
from typing import Any, Awaitable, Callable

from . import exporters, puter, stl
from .config import DEFAULT_IMAGE_MODEL, MAX_TTS_CHARS

IMAGE_MIME_EXT = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/webp": "webp",
    "image/gif": "gif",
}
AUDIO_MIME_EXT = {
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/ogg": "ogg",
    "audio/opus": "opus",
    "audio/aac": "aac",
    "audio/flac": "flac",
}

CREATE_FILE_FORMATS = [
    "docx", "xlsx", "csv", "txt", "md", "html", "json", "py", "js", "ts", "tsx",
    "css", "sql", "xml", "yaml",
]

TOOL_SCHEMAS: dict[str, dict] = {
    "create_stl": {
        "type": "function",
        "function": {
            "name": "create_stl",
            "description": "Export binary STL. Supply loft profiles, a closed outward-oriented indexed mesh, or a basic shape. Use millimetres.",
            "parameters": {
                "type": "object",
                "properties": {
                    "shape": {"type": "string", "enum": ["box", "cylinder", "tube"]},
                    "height": {"type": "number"},
                    "width": {"type": "number", "description": "Box X size"},
                    "depth": {"type": "number", "description": "Box Y size"},
                    "diameter": {"type": "number", "description": "Outer diameter"},
                    "innerDiameter": {"type": "number", "description": "Tube bore diameter"},
                    "segments": {"type": "integer", "minimum": 12, "maximum": 256},
                    "filename": {"type": "string"},
                    "profiles": {
                        "type": "array",
                        "description": "Loft: 2+ elliptical sections in increasing Z order. Each is [z, centerX, centerY, radiusX, radiusY, rotationDegrees].",
                        "items": {"type": "array", "items": {"type": "number"}},
                    },
                    "mesh": {
                        "type": "object",
                        "properties": {
                            "vertices": {"type": "array", "items": {"type": "array", "items": {"type": "number"}}},
                            "faces": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}}},
                        },
                        "required": ["vertices", "faces"],
                    },
                },
            },
        },
    },
    "create_file": {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": (
                "Create a downloadable file and attach it to the answer. Use it whenever the user "
                "asks for a file, document, report, spreadsheet or export. `content` is the complete "
                "file body in plain text or Markdown; for `xlsx` and `csv` it must be CSV text "
                "(comma separated, first row is the header)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "File name without extension, e.g. 'sales-report'.",
                    },
                    "format": {
                        "type": "string",
                        "enum": CREATE_FILE_FORMATS,
                        "description": "Output file format.",
                    },
                    "title": {
                        "type": "string",
                        "description": "Optional document title (docx) or sheet name (xlsx).",
                    },
                    "content": {
                        "type": "string",
                        "description": "The full content of the file.",
                    },
                },
                "required": ["filename", "format", "content"],
            },
        },
    },
    "create_zip": {
        "type": "function",
        "function": {
            "name": "create_zip",
            "description": "Bundle several text files into a single downloadable zip archive.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string", "description": "Archive name without extension."},
                    "files": {
                        "type": "array",
                        "description": "The files to include.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "filename": {"type": "string"},
                                "content": {"type": "string"},
                            },
                            "required": ["filename", "content"],
                        },
                    },
                },
                "required": ["filename", "files"],
            },
        },
    },
    "generate_image": {
        "type": "function",
        "function": {
            "name": "generate_image",
            "description": (
                "Generate an image from a description and attach it to the answer. "
                "Write the prompt in English for the best result."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "What the image should show."},
                    "ratio": {
                        "type": "string",
                        "description": "Aspect ratio such as '1:1', '16:9' or '3:4'.",
                    },
                    "quality": {
                        "type": "string",
                        "description": "Optional quality tier, e.g. 'low', 'medium' or 'high'.",
                    },
                    "model": {
                        "type": "string",
                        "description": "Optional image model id. Defaults to gpt-image-2.6-flare.",
                    },
                },
                "required": ["prompt"],
            },
        },
    },
    "text_to_speech": {
        "type": "function",
        "function": {
            "name": "text_to_speech",
            "description": (
                "Convert text into a spoken audio file and attach it to the answer. "
                "The text is limited to 3000 characters."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "The text to speak."},
                    "language": {
                        "type": "string",
                        "description": "Language code, e.g. 'fa-IR' or 'en-US'. Defaults to the text language.",
                    },
                    "voice": {"type": "string", "description": "Optional voice id."},
                    "provider": {
                        "type": "string",
                        "description": "Optional provider: aws-polly, openai, elevenlabs, gemini, xai, speechify.",
                    },
                    "model": {"type": "string", "description": "Optional TTS model id."},
                },
                "required": ["text"],
            },
        },
    },
}

TOOL_PROMPTS = {
    "create_file": (
        "- create_file: build a downloadable file (docx, xlsx, csv, txt, md, html, json and source "
        "code). Call it as soon as the user asks for a file, a document, a report or an export, and "
        "put the complete content in the `content` argument. For xlsx/csv send CSV text."
    ),
    "create_zip": "- create_zip: bundle several text files into one zip archive.",
    "generate_image": (
        "- generate_image: draw or illustrate something. Use it whenever the user asks for a picture, "
        "illustration, logo, mockup or photo."
    ),
    "text_to_speech": (
        "- text_to_speech: produce an audio file of the given text. Use it when the user asks to hear "
        "something read aloud or wants an audio file."
    ),
}


def system_prompt(enabled: list[str], web_search: bool) -> str:
    lines = [TOOL_PROMPTS[name] for name in enabled if name in TOOL_PROMPTS]
    if not lines and not web_search:
        return ""
    parts = [
        "You are MaghrebiGPT, an assistant that can produce real files and media, not only text.",
        "Available tools:",
        *lines,
    ]
    if web_search:
        parts.append("- web_search: look up current information when the answer depends on it.")
    parts.append(
        "Rules: answer in the language the user writes in; call a tool instead of describing what "
        "the file would contain; after a tool call, briefly tell the user what was produced."
    )
    return "\n".join(parts)


class ToolError(Exception):
    pass


def _slug(value: str, fallback: str) -> str:
    slug = re.sub(r"[^0-9A-Za-z\u0600-\u06FF_-]+", "-", value or "").strip("-")
    return slug[:48] or fallback


async def _create_file(args: dict, token: str) -> dict:
    fmt = str(args.get("format") or "txt").strip().lower().lstrip(".")
    fmt = {"markdown": "md", "htm": "html", "text": "txt"}.get(fmt, fmt)
    content = args.get("content")
    if not isinstance(content, str):
        content = exporters.json_dumps(content)
    title = args.get("title") if isinstance(args.get("title"), str) else None

    if fmt not in CREATE_FILE_FORMATS:
        raise ToolError(f"فرمت «{fmt}» پشتیبانی نمی‌شود.")

    raw_name = str(args.get("filename") or "").strip()
    base = raw_name.rsplit(".", 1)[0] if "." in raw_name else raw_name
    filename = f"{_slug(base or title or 'output', 'output')}.{fmt}"

    if fmt == "docx":
        data = exporters.build_docx(content, title)
    elif fmt == "xlsx":
        data = exporters.build_xlsx(content, title or "Sheet1")
    else:
        data = exporters.build_text(content, fmt)
    mime = exporters.MIME_BY_FORMAT.get(fmt, "text/plain")
    asset = exporters.save_output(filename, data, mime, "file")
    return {
        "ok": True,
        "summary": f"File created: {asset['name']} ({asset['size']} bytes).",
        "assets": [asset],
    }


async def _create_zip(args: dict, token: str) -> dict:
    files = args.get("files")
    if not isinstance(files, list) or not files:
        raise ToolError("فهرست فایل‌های داخل فایل فشرده خالی است.")
    data = exporters.build_zip(files)
    filename = _slug(str(args.get("filename") or "files"), "files") + ".zip"
    asset = exporters.save_output(filename, data, exporters.MIME_BY_FORMAT["zip"], "file")
    return {
        "ok": True,
        "summary": f"Archive created: {asset['name']} with {len(files)} files.",
        "assets": [asset],
    }


async def _generate_image(args: dict, token: str) -> dict:
    prompt = str(args.get("prompt") or "").strip()
    if not prompt:
        raise ToolError("توضیح تصویر الزامی است.")
    driver_args: dict[str, Any] = {
        "prompt": prompt,
        "model": str(args.get("model") or DEFAULT_IMAGE_MODEL),
    }
    ratio = args.get("ratio")
    if isinstance(ratio, str) and re.fullmatch(r"\d{1,2}:\d{1,2}", ratio.strip()):
        width, height = ratio.strip().split(":")
        driver_args["ratio"] = {"w": int(width), "h": int(height)}
    quality = args.get("quality")
    if isinstance(quality, str) and quality.strip():
        driver_args["quality"] = quality.strip()

    data, mime = await puter.driver_binary(
        token, "puter-image-generation", "ai-image", "generate", driver_args
    )
    extension = IMAGE_MIME_EXT.get(mime.split(";")[0], "png")
    asset = exporters.save_output(
        f"{_slug(prompt, 'image')}.{extension}", data, mime.split(";")[0] or "image/png", "image"
    )
    return {
        "ok": True,
        "summary": f"Image generated: {asset['name']} ({asset['size']} bytes).",
        "assets": [asset],
    }


async def _text_to_speech(args: dict, token: str) -> dict:
    text = str(args.get("text") or "").strip()
    if not text:
        raise ToolError("متن برای تبدیل به گفتار الزامی است.")
    if len(text) > MAX_TTS_CHARS:
        text = text[:MAX_TTS_CHARS]
    driver_args: dict[str, Any] = {"text": text}
    for key in ("provider", "voice", "model", "language", "engine"):
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            driver_args[key] = value.strip()

    data, mime = await puter.driver_binary(
        token, "puter-tts", "ai-tts", "synthesize", driver_args
    )
    base_mime = mime.split(";")[0]
    extension = AUDIO_MIME_EXT.get(base_mime, "mp3")
    asset = exporters.save_output(
        f"{_slug(text, 'speech')}.{extension}", data, base_mime or "audio/mpeg", "audio"
    )
    return {
        "ok": True,
        "summary": f"Audio created: {asset['name']} ({asset['size']} bytes).",
        "assets": [asset],
    }


async def _create_stl(args: dict, token: str) -> dict:
    try:
        data = stl.build(args)
    except ValueError as error:
        raise ToolError(str(error)) from error
    name = str(args.get("filename") or args.get("shape") or "model")
    if name.lower().endswith(".stl"):
        name = name[:-4]
    asset = exporters.save_output(_slug(name, "model") + ".stl", data, "model/stl", "file")
    return {"ok": True, "summary": "فایل STL آماده است.", "assets": [asset]}


_HANDLERS: dict[str, Callable[[dict, str], Awaitable[dict]]] = {
    "create_stl": _create_stl,
    "create_file": _create_file,
    "create_zip": _create_zip,
    "generate_image": _generate_image,
    "text_to_speech": _text_to_speech,
}


async def execute(name: str, args: Any, token: str) -> dict:
    """Run a tool. Never raises: failures come back as `ok: false` so the
    model can react to them."""
    handler = _HANDLERS.get(name)
    if handler is None:
        return {"ok": False, "summary": f"Unknown tool: {name}", "assets": []}
    if not isinstance(args, dict):
        args = {}
    try:
        return await handler(args, token)
    except ToolError as error:
        return {"ok": False, "summary": str(error), "assets": []}
    except puter.PuterError as error:
        return {"ok": False, "summary": f"{name} failed: {error.message}", "assets": []}
    except Exception as error:
        return {"ok": False, "summary": f"{name} failed: {error}", "assets": []}
