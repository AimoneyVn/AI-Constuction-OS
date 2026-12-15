"""Draft register for one project's chronological event stream."""

CATEGORIES = {
    "execution": "Nhật ký thi công",
    "material": "Hồ sơ vật liệu",
    "test": "Kết quả thí nghiệm",
    "request": "Phiếu yêu cầu nghiệm thu",
    "acceptance": "Biên bản nghiệm thu",
    "asbuilt": "Bản vẽ hoàn công",
}


def review(events):
    """List unrecorded categories for review, without deciding applicability.

    The caller isolates projects. A reference is a pointer, never proof of
    validity. Revisions follow input order, not lexical version order.
    """
    scopes: dict[tuple, dict] = {}
    seen = set()
    for event in events:
        if not isinstance(event, dict) or not isinstance(event.get("kind"), str):
            raise ValueError("Thiếu loại hồ sơ")
        kind = event["kind"]
        if kind in ("variation", "payment", "eligibility"):
            continue
        if kind not in CATEGORIES:
            raise ValueError("Loại hồ sơ không hợp lệ")
        fields = ("code", "zone", "ref", "period", "quantity", "notes")
        if any(not isinstance(event.get(key, ""), str) for key in fields):
            raise ValueError("Thông tin hồ sơ phải là văn bản")
        code, zone, ref, period = (event.get(k, "").strip() for k in fields[:4])
        if not (code and zone and ref):
            raise ValueError("Cần mã công việc, vị trí và tham chiếu chứng từ")
        if kind == "asbuilt" and not period:
            raise ValueError("Thiếu phiên bản bản vẽ hoàn công")
        identity = (code, zone, kind, ref, period)
        if identity in seen:
            raise ValueError("Trùng hồ sơ cùng phạm vi và kỳ hoặc phiên bản")
        seen.add(identity)
        scope = scopes.setdefault((code, zone), {
            "code": code, "zone": zone, "status": "Dự thảo · cần đối chiếu",
            "missing": list(CATEGORIES.values()), "records": [],
            "versions": [], "drafts": [],
        })
        if CATEGORIES[kind] in scope["missing"]:
            scope["missing"].remove(CATEGORIES[kind])
        scope["versions" if kind == "asbuilt" else "records"].append(
            {key: event.get(key, "") for key in ("kind", *fields)}
            | {key: event[key] for key in ("attachment", "source_index", "source_ref", "source_period", "concealed", "review_ref") if key in event}
        )
        if kind == "request":
            scope["drafts"].append({
                "title": "Dự thảo biên bản nghiệm thu công việc",
                "code": code, "zone": zone, "request": ref, "period": period,
                "requested_quantity": event.get("quantity", ""),
                "description": event.get("notes", ""),
                "accepted_quantity": None, "conclusion": None,
            })
    return list(scopes.values())


def checklist_status(project, entry):
    """Match only explicit required categories to one project's exact scope."""
    from .documents import Document, missing_documents
    code, zone, required = (entry[k] for k in ("code", "zone", "required"))
    if code not in {row["code"] for row in project["rows"]}:
        raise ValueError("Mã công việc không có trong dự toán")
    if len(set(required)) != len(required) or set(required) - CATEGORIES.keys():
        raise ValueError("Danh mục hồ sơ bị trùng hoặc không hợp lệ")
    pid = str(project["id"])
    scope = f"{len(code)}:{code}{zone}"
    docs = [Document(pid, scope, event["kind"], event["ref"]) for event in project["events"]
            if (event["code"], event["zone"]) == (code, zone)]
    return dict(code=code, zone=zone, required=required,
                missing=missing_documents(pid, scope, required, docs))
