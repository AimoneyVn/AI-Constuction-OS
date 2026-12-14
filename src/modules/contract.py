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
