"""Offline BOQ suggestions. Synthetic examples, no approved sequencing rules.

Ranks are sorting hints only. Similarity is cosine, not a probability.
"""
import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache

_SAMPLES = (
    ("Cung ứng vật tư", "cung cấp vật tư|cung cấp thiết bị|cung ứng vật liệu|mua sắm vật tư|cấp vật tư"),
    ("Phá dỡ", "đập phá tường|tháo dỡ kết cấu|phá dỡ công trình|phá bê tông cũ|tháo dỡ cửa"),
    ("Nền móng", "đào đất hố móng|ép cọc bê tông|san lấp nền|đào móng|đóng cọc|đầm nền"),
    ("Ván khuôn", "lắp dựng ván khuôn|gia công cốp pha|lắp dựng coppha|ván khuôn cột|cốt pha dầm sàn"),
    ("Cốt thép", "gia công cốt thép|lắp dựng cốt thép|buộc thép sàn|gia công lắp đặt thép móng|cốt thép dầm"),
    ("Ống âm", "đặt ống luồn dây điện âm|đi ống điện âm tường|lắp đặt ống âm sàn|ống chờ âm bê tông|đi dây âm"),
    ("Bê tông", "đổ bê tông móng|bê tông dầm sàn|đổ bê tông cột|bê tông lót|bơm bê tông"),
    ("Xây", "xây tường gạch|xây gạch đặc|xây tường ngăn|xây khối đá|xây tường bao"),
    ("Trát", "trát tường|tô tường|trát vữa xi măng|trát trần|tô trát mặt ngoài"),
    ("Chống thấm", "chống thấm mái|quét màng chống thấm|chống thấm sàn vệ sinh|chống thấm tầng hầm"),
    ("Sơn", "sơn nước|sơn lót|sơn phủ hoàn thiện|sơn tường|bả matit|sơn nội thất"),
    ("Ốp lát", "ốp gạch tường|lát nền gạch|lát đá sàn|ốp lát gạch|lát gạch ceramic"),
    ("Lắp hệ thống", "lắp đặt hệ thống điện|lắp đặt thiết bị|lắp ống cấp nước|lắp đặt đèn|lắp đặt điều hòa|lắp đặt tủ điện|lắp đặt máy bơm|lắp đặt hệ thống pccc"),
    ("Nghiệm thu", "nghiệm thu bàn giao|nghiệm thu hoàn thành|chạy thử thiết bị|nghiệm thu công việc"),
)


def _grams(text: str) -> Counter[str]:
    padded = f" {text} "
    return Counter(padded[i:i+n] for n in (3, 4, 5) for i in range(len(padded)-n+1))


def _unit(counts: dict[str, float]) -> dict[str, float]:
    norm = math.sqrt(sum(x*x for x in counts.values()))
    return {g: x/norm for g, x in counts.items()}


def _vector(text: str, weights: dict[str, float]) -> dict[str, float]:
    return _unit({g: (1+math.log(n))*weights.get(g, 3.0) for g, n in _grams(text).items()})


@lru_cache(maxsize=1)
def _fit() -> tuple[dict[str, float], list[dict[str, float]]]:
    groups = [examples.split("|") for _, examples in _SAMPLES]
    df = Counter(g for group in groups for phrase in group for g in _grams(phrase))
    size = sum(map(len, groups))
    weights = {g: 1+math.log((1+size)/(1+n)) for g, n in df.items()}
    centers = []
    for group in groups:
        total: Counter[str] = Counter()
        for phrase in group:
            total.update(_vector(phrase, weights))
        centers.append(_unit(dict(total)))
    return weights, centers


def predict_stage(title: str) -> tuple[int, str, float]:
    text = " ".join(re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", title).casefold()))
    text = re.sub(r"\b(?:thi công|công tác)\b", "", text).strip()
    supply = re.match(r"^(?:cung cấp|cung ứng|mua sắm)\b", text)
    if supply:
        install = re.search(r"\blắp\b", text)
        text = text[install.start():] if install else supply.group()
    weights, centers = _fit()
    v = _vector(text, weights)
    scores = sorted(((sum(value*c.get(g, 0) for g, value in v.items()), i)
                     for i, c in enumerate(centers)), reverse=True)
    score, index = scores[0]
    if (index == 0 and not supply) or text in ("lắp", "lắp đặt", "gia công", "lắp dựng"):
        return 0, "Cần phân loại", score
    if score < .16 or score - scores[1][0] < .045:
        return 0, "Cần phân loại", score
    return index+1, _SAMPLES[index][0], score
