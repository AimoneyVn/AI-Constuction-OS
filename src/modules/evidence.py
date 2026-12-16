"""Validate source files without rewriting their bytes or asserting authenticity."""
import base64
import hashlib
import re
from io import BytesIO
from pathlib import Path

from PIL import Image
from pypdf import PdfReader


def decode(name, content):
    if not re.fullmatch(r'[^/\\:\x00-\x1f]{1,160}', name) or name.startswith("."):
        raise ValueError("Tên chứng từ không hợp lệ")
    raw = base64.b64decode(content, validate=True)
    if not raw or len(raw) > 3 * 1024 * 1024:
        raise ValueError("Chứng từ phải có nội dung và tối đa 3 MB")
    suffix = Path(name).suffix.lower()
    try:
        if suffix == ".pdf":
            if not raw.startswith(b"%PDF-") or not PdfReader(BytesIO(raw), strict=True).pages:
                raise ValueError
        else:
            expected = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG"}[suffix]
            with Image.open(BytesIO(raw), formats=[expected]) as image:
                if image.width * image.height > 24_000_000:
                    raise ValueError
                image.verify()
    except Exception as exc:
        raise ValueError("Cần tệp PDF, PNG hoặc JPEG hợp lệ") from exc
    return dict(name=name, sha256=hashlib.sha256(raw).hexdigest(), size=len(raw)), raw
