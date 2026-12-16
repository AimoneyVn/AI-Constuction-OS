"""Review-only suggestions. Never update the register or scheduled dates."""
import re
from unicodedata import normalize

# Category, literal trigger phrases, possible preceding category.
_RULES = (
    ("Đào đất", ("đào đất", "đào móng", "đào hố móng"), None),
    ("Bê tông lót", ("bê tông lót", "bt lót"), "Đào đất"),
    ("Cốt thép", ("cốt thép móng", "lắp đặt cốt thép", "gia công cốt thép"), "Bê tông lót"),
    ("Bê tông móng", ("đổ bê tông móng", "bê tông móng"), "Cốt thép"),
    ("Xây tường", ("xây tường",), None),
    ("Trát tường", ("trát tường", "tô tường"), "Xây tường"),
    ("Sơn tường", ("sơn tường", "sơn nước tường"), "Trát tường"),
)


def _classify(description):
    text = " ".join(normalize("NFC", description).casefold().split())
    matches = []
    for category, phrases, before in _RULES:
        for phrase in phrases:
            if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text):
                matches.append((category, before, f"Từ khóa «{phrase}»"))
                break
    if len(matches) == 1:
        return matches[0]
    return "Chưa phân loại", None, "Nhiều nhóm phù hợp" if matches else "Không khớp từ khóa"


def propose(rows):
    """Preserve BOQ order and suggest only unambiguous links for reviewer checks."""
    classified = []
    by_scope: dict[tuple, list[str]] = {}
    seen = set()
    for row in rows:
        code = row["code"].strip()
        if not code or code.casefold() in seen:
            raise ValueError("Mã BOQ thiếu hoặc trùng")
        seen.add(code.casefold())
        location = row.get("location") or None
        category, before, reason = _classify(row["description"])
        by_scope.setdefault((location, category), []).append(code)
        classified.append((code, location, category, before, reason))

    proposals = []
    for code, location, category, before, reason in classified:
        candidates = by_scope.get((location, before), [])
        predecessor = candidates[0] if len(candidates) == 1 else None
        if predecessor:
            reason += f". Gợi ý sau {before}, cần kiểm tra phạm vi và vị trí"
        elif before:
            reason += f". Cần xác định công việc trước thuộc nhóm {before}"
        proposals.append(dict(code=code, category=category, predecessor=predecessor,
                              reason=reason))
    return proposals
