"""Add one unsigned form per request while retaining the blank plan forms."""
from decimal import Decimal, InvalidOperation


def apply_forms(project):
    templates = project.get("templates", {})
    plans = {}
    blank = []
    for item in project["documents"]:
        if item.get("request_ref"):
            continue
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
    return project
