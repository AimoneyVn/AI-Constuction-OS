"""Literal clause index for reviewer navigation. No legal inference."""
from unicodedata import normalize

_TOPICS = {
    "Thanh toán": ("thanh toán", "tạm ứng"),
    "Quyết toán": ("quyết toán",),
    "Nghiệm thu": ("nghiệm thu",),
    "Tiến độ": ("tiến độ", "thời gian thực hiện"),
    "Phát sinh": ("phát sinh", "điều chỉnh giá"),
    "Bảo hành": ("bảo hành",),
    "Giá hợp đồng": ("giá hợp đồng", "giá trị hợp đồng"),
}


def analyze(text):
    """Return one literal quotation per matching topic and 1-based line."""
    if not isinstance(text, str):
        raise ValueError("Cần văn bản hợp đồng")
    matches = []
    for line, quote in enumerate(text.splitlines(), 1):
        searchable = " ".join(normalize("NFC", quote).casefold().split())
        for topic, keywords in _TOPICS.items():
            if any(keyword in searchable for keyword in keywords):
                matches.append(dict(line=line, topic=topic, quote=quote))
    return matches


def read_docx(content: str):
    """Return main-document text in reading order and its original DOCX bytes."""
    import base64
    from io import BytesIO
    from zipfile import ZipFile
    from docx import Document
    from docx.oxml.ns import qn
    from docx.text.paragraph import Paragraph

    try:
        raw = base64.b64decode(content, validate=True)
        with ZipFile(BytesIO(raw)) as archive:
            names = archive.namelist()
            if (len(names) > 512 or len(set(names)) != len(names)
                    or sum(f.file_size for f in archive.infolist()) > 12_000_000
                    or any(n.lower().endswith("vbaproject.bin") for n in names)):
                raise ValueError
        doc = Document(BytesIO(raw))
    except Exception as exc:
        raise ValueError("Cần hợp đồng DOCX hợp lệ, không macro, tối đa 12 MB sau giải nén") from exc
    body = doc.element.body
    if any(next(body.iter(qn("w:" + tag)), None) is not None
           for tag in ("del", "ins", "moveFrom", "moveTo", "txbxContent", "altChunk")):
        raise ValueError("Có sửa đổi hoặc khung văn bản. Hãy rà soát và dán nội dung thủ công.")
    text = "\n".join(Paragraph(p, doc).text for p in body.iter(qn("w:p"))).strip()
    if not text or len(text) > 100000:
        raise ValueError("Cần 1 đến 100.000 ký tự trong thân hợp đồng. Không hỗ trợ bản quét.")
    return text, raw
