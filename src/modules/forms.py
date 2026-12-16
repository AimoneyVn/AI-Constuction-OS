"""Add one unsigned form per request while retaining the blank plan forms."""
from decimal import Decimal, InvalidOperation


PROJECT_FIELDS = (
    ("Dự án", "project_name"), ("Công trình", "building"),
    ("Hạng mục", "section"), ("Nhà thầu", "contractor"), ("Gói công việc", "package"),
)


def project_fields(project):
    if "name" not in project:
        return {}
    return {key: project.get("name" if key == "project_name" else key) or None
            for _, key in PROJECT_FIELDS}


def apply_forms(project):
    metadata = project_fields(project)
    templates = project.get("templates", {})
    plans = {}
    blank = []
    for item in project["documents"]:
        if item.get("request_ref"):
            continue
        item.update(metadata)
        kind = "request" if item["document_id"].endswith("-1") else "minutes"
        if kind in templates:
            item["title"] = templates[kind]
        if kind == "minutes":
            plans[item["boq_code"]] = item
        blank.append(item)
    project["documents"] = blank
    for row in project["register"]:
        if templates:
            row["documents"] = [templates["request"], templates["minutes"]]
    for index, event in enumerate(project["events"], 1):
        if event["kind"] != "request":
            continue
        qty = event.get("quantity", "")
        if qty:
            try:
                number = Decimal(qty)
            except InvalidOperation as exc:
                raise ValueError("Sai khối lượng yêu cầu") from exc
            if not number.is_finite() or number <= 0:
                raise ValueError("Sai khối lượng yêu cầu")
        blank.append(dict(plans[event["code"]], document_id=f"YC-{index:05d}",
                          zone=event["zone"], request_ref=event["ref"],
                          request_period=event["period"], requested_quantity=qty or None))
    from .dossier_pipeline import review_quality
    project.update(review_quality(project["documents"]))
    return project
