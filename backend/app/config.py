from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
STORAGE_DIR = BACKEND_DIR / "storage"
UPLOAD_DIR = STORAGE_DIR / "uploads"
OUTPUT_DIR = STORAGE_DIR / "outputs"
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"

PUTER_API = "https://api.puter.com"
# Attachments that must live on Puter (PDFs, large images, video) are stored here.
PUTER_UPLOAD_DIR = "~/MaghrebiGPT/uploads"

REQUEST_TIMEOUT = 300
MAX_UPLOAD_BYTES = 64 * 1024 * 1024
# Puter accepts data URIs up to 1 MiB inline; larger media has to be a Puter path.
MAX_INLINE_IMAGE_BYTES = 1024 * 1024
MAX_TEXT_CHARS = 200_000
MAX_STT_BYTES = 25 * 1024 * 1024
MAX_TTS_CHARS = 3000
MAX_TOOL_ITERATIONS = 6

DEFAULT_IMAGE_MODEL = "gpt-image-2.6-flare"

for directory in (UPLOAD_DIR, OUTPUT_DIR):
    directory.mkdir(parents=True, exist_ok=True)
