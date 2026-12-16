"""Resolve a single draft against the selected BOQ and explicit source records."""
from pathlib import Path
from tempfile import TemporaryDirectory

from src.modules.dossier_docx import export_docx
from src.modules.dossier_pdf import export_pdf


def render_one(project, code, kind, source, ext):
    if ext not in ("docx", "pdf") or kind not in ("request", "minutes", "diary"):
        raise ValueError("Loại hồ sơ không hợp lệ")
    job = next((r for r in project["register"] if r["boq_code"] == code), None)
    if not job:
        raise ValueError("Không có mã công việc này")
    if kind == "diary":
        from src.modules.diary_form import diary_bytes
        entries = list(project["diary"])
        seen = {(d["boq_code"], d["planned_date"]) for d in entries}
        for event in project["events"]:
            if event["kind"] != "execution":
                continue
            key = (event["code"], event["period"])
            if key not in seen:
                seen.add(key)
                entries.append(dict(boq_code=key[0], planned_date=key[1],
                                    planned_work=job["work"], unplanned=True))
        for i, entry in enumerate(entries):
            if entry["boq_code"] == code and entry["planned_date"] == source:
                return diary_bytes(dict(project, diary=entries), i, ext)
        raise ValueError("Không có kế hoạch hoặc ghi nhận cho ngày này")

    documents = [d for d in project["documents"] if d["boq_code"] == code]
    suffix = "-1" if kind == "request" else "-2"
    plan = next((d for d in documents if not d.get("request_ref") and
                 d["document_id"].endswith(suffix)), None)
    if not plan:
        raise ValueError("Thiếu mẫu hồ sơ kế hoạch")
    item = dict(plan)
    if source:
        issued = next((d for d in documents if d.get("request_ref") and
                       d["document_id"] == source), None)
        if not issued:
            raise ValueError("Phiếu yêu cầu không thuộc công việc đã chọn")
        item.update(issued)
        if kind == "request":
            item.update(title=plan["title"], document_id=f"PY-{source}-1")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / ("draft." + ext)
        export = export_pdf if ext == "pdf" else export_docx
        export(dict(project, documents=[item]), path)
        return path.read_bytes()
