"""Local Phase 1 workbench for synthetic records."""
import base64
import hashlib
import json
import os
import secrets
from datetime import date, datetime, timezone
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from fastapi import Depends, FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from openpyxl import Workbook
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from src import store
from src.modules.ai_review import analyze_project
from src.modules.evidence import decode
from src.modules.trace import link
from src.modules.settlement import settlement
from src.modules.boq_import import read_xlsx
from src.modules.contract import analyze
from src.modules.dossier_docx import export_docx
from src.modules.dossier_pdf import export_pdf
from src.modules.dossier_pipeline import build_dossier
from src.modules.dossier_xlsx import export_xlsx
from src.modules.final_account import summarize
from src.modules.forms import apply_forms
from src.modules.proposals import propose
from src.modules.quality import review
from src.modules.project_report import export_report


def project_scope(request: Request):
    allowed = request.state.allowed
    pid = request.path_params.get("pid")
    if allowed is not None and pid is not None and int(pid) not in allowed:
        raise KeyError(pid)


app = FastAPI(dependencies=[Depends(project_scope)])
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


def error(message, status=400):
    return JSONResponse({"error": message}, status_code=status)


@app.middleware("http")
async def access(request: Request, call_next):
    write = request.method != "GET"
    if write and (request.headers.get("content-type", "").split(";")[0] != "application/json"
                  or request.headers.get("sec-fetch-site") == "cross-site"):
        return error("Yêu cầu không hợp lệ", 403)
    if write and (not request.headers.get("content-length", "").isdigit()
                  or int(request.headers["content-length"]) > 6_000_000):
        return error("Dữ liệu quá lớn", 413)
    users = json.loads(os.getenv("OS_USERS", "{}"))
    request.state.actor = "local"
    request.state.allowed = None
    if users:
        token = request.headers.get("authorization", "")
        for name, config in users.items():
            role, password, *scope = config
            expected = "Basic " + base64.b64encode(f"{name}:{password}".encode()).decode()
            if password and secrets.compare_digest(token.encode(), expected.encode()):
                if role not in ("viewer", "editor"):
                    return error("Sai vai trò", 403)
                if scope:
                    if len(scope) != 1 or not isinstance(scope[0], list):
                        return error("Sai phạm vi", 403)
                    request.state.allowed = set(scope[0])
                request.state.actor = name
                if write and role != "editor":
                    return error("Chỉ được xem", 403)
                break
        else:
            return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="Construction"'})
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return error(str(exc))


@app.exception_handler(KeyError)
async def missing(request, exc):
    return error("Không tìm thấy dự án", 404)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class Project(Input):
    sheet: str | None = None
    header_row: int = 1
    mapping: dict[str, int] | None = None
    name: str = Field(min_length=1, max_length=160)
    building: str = ""
    section: str = ""
    contractor: str = ""
    package: str = ""
    contract: str = Field(min_length=1, max_length=100000)
    file: str
    start: str
    days: int = Field(ge=1, le=365)


class Plan(Input):
    start: str
    sequence: list[str]
    durations: dict[str, int]


class Attachment(Input):
    name: str
    content: str


class Adjustment(Input):
    category: str
    ref: str
    amount: str
    period: str
    confirmed: bool


class Event(Input):
    source_index: int | None = None
    attachment: Attachment | None = None
    kind: str
    code: str
    zone: str = Field(min_length=1)
    ref: str = Field(min_length=1)
    quantity: str = ""
    notes: str = ""
    period: str = ""
    weather: str = ""
    equipment: str = ""
    personnel: str = ""
    confirmed: bool = False


def stamp(request):
    return dict(actor=request.state.actor, recorded=datetime.now(timezone.utc).isoformat())


def plan_project(p, plan):
    if (set(plan.sequence) != set(plan.durations)
            or any(d < 1 for d in plan.durations.values())
            or sum(plan.durations.values()) > 5000):
        raise ValueError("Kiểm tra thời lượng từng mã và giới hạn 5.000 ngày")
    try:
        dossier = build_dossier(p["rows"], p["contract_ref"], plan.sequence,
                                date.fromisoformat(plan.start), plan.durations)
    except OverflowError as exc:
        raise ValueError("Ngày ngoài phạm vi") from exc
    p.update(json.loads(json.dumps(dossier, default=str)))
    return apply_forms(p)


@app.get("/")
def home():
    return FileResponse(Path(__file__).resolve().parents[1] / "frontend/app.html")


@app.get("/demo.xlsx")
def demo():
    book = Workbook()
    sheet = book.active
    sheet.append(["Mã", "Tên công việc", "ĐVT", "Khối lượng", "Đơn giá"])
    sheet.append(["BT01", "Bê tông lót", "m³", 12, 1000000])
    sheet.append(["CT02", "Cốt thép móng", "kg", 500, 18000])
    data = BytesIO()
    book.save(data)
    return Response(data.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=demo.xlsx"})


@app.get("/api")
def projects(request: Request):
    allowed = request.state.allowed
    return [p for p in store.listing() if allowed is None or p["id"] in allowed]


@app.post("/api")
def create(data: Project, request: Request):
    if request.state.allowed is not None:
        return error("Tài khoản giới hạn dự án không thể tạo dự án", 403)
    raw = base64.b64decode(data.file, validate=True)
    try:
        with ZipFile(BytesIO(raw)) as archive:
            if sum(f.file_size for f in archive.infolist()) > 16_000_000:
                raise ValueError("Excel quá lớn")
        rows = read_xlsx(BytesIO(raw), sheet=data.sheet, header_row=data.header_row,
                         mapping=data.mapping, with_source=True)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Không đọc được XLSX") from exc
    if len(rows) > 500:
        raise ValueError("Giới hạn 500 mã BOQ")
    for row in rows:
        for key in ("quantity", "unit_price"):
            if not -18 <= row[key].as_tuple().exponent <= 30:
                raise ValueError("Sai độ chính xác")
            row[key] = format(row[key], "f")
        row["price"] = row["unit_price"]
    sequence = [r["code"] for r in rows]
    p = dict(**data.model_dump(include={"name", "contract", "building", "section", "contractor", "package"}),
             clauses=analyze(data.contract),
             contract_ref=hashlib.sha256(data.contract.encode()).hexdigest(),
             boq_sha256=hashlib.sha256(raw).hexdigest(), rows=rows, proposals=propose(rows),
             events=[], quality=[], finance=summarize(rows, []), **stamp(request))
    p["adjustments"] = []
    p["settlement"] = settlement(p["finance"], [])
    p["import_options"] = data.model_dump(include={"sheet", "header_row", "mapping"})
    p["boq_source"] = {"name": "boq.xlsx", "sha256": p["boq_sha256"], "size": len(raw)}
    return store.create(plan_project(p, Plan(start=data.start, sequence=sequence,
                                            durations=dict.fromkeys(sequence, data.days))), raw)


@app.get("/api/{pid}")
def project(pid: int):
    p = store.get(pid)
    p.setdefault("adjustments", [])
    if "settlement" not in p:
        p["settlement"] = settlement(p["finance"], p["adjustments"])
    return p


@app.post("/api/{pid}/ai")
def ai(pid: int, request: Request):
    # The BOQ and contract are immutable. Do not lock the database during inference.
    suggestions = analyze_project(store.get(pid))
    return store.update(pid, lambda p: p | stamp(request) | {"ai": suggestions})


@app.post("/api/{pid}/adjustments")
def adjust(pid: int, adjustment: Adjustment, request: Request):
    def append(p):
        audit = stamp(request)
        adjustments = p.setdefault("adjustments", [])
        adjustments.append(dict(kind="adjustment", **adjustment.model_dump(), **audit))
        return p | audit | {"settlement": settlement(p["finance"], adjustments)}
    return store.update(pid, append)


def sources(p):
    files = {e["attachment"]["sha256"]: e["attachment"] for e in p["events"] if e.get("attachment")}
    if "boq_source" in p:
        files[p["boq_sha256"]] = p["boq_source"]
    return files


@app.get("/api/{pid}/files/{digest}")
def original(pid: int, digest: str):
    from urllib.parse import quote
    metadata = sources(store.get(pid))[digest]
    return Response(store.source(pid, digest), media_type="application/octet-stream", headers={
        "Content-Disposition": "attachment; filename*=UTF-8''" + quote(metadata["name"]),
        "X-Content-Type-Options": "nosniff"})


@app.get("/api/{pid}/history")
def revisions(pid: int):
    return store.history(pid)


@app.post("/api/{pid}/plan")
def reschedule(pid: int, plan: Plan, request: Request):
    return store.update(pid, lambda p: plan_project(p | stamp(request), plan))


@app.post("/api/{pid}")
def record(pid: int, event: Event, request: Request):
    item = event.model_dump(exclude={"attachment"})
    raw = None
    if event.attachment:
        item["attachment"], raw = decode(event.attachment.name, event.attachment.content)

    def append(p):
        if event.code not in {r["code"] for r in p["rows"]}:
            raise ValueError("Không có mã BOQ này")
        if event.kind in ("acceptance", "variation", "payment", "eligibility") and not event.confirmed:
            raise ValueError("Cần xác nhận đã có chứng từ được duyệt")
        if event.kind == "execution":
            date.fromisoformat(event.period)
        audit = stamp(request)
        p["events"].append(item | audit)
        finance = summarize(p["rows"], p["events"])
        link(p["events"][:-1], p["events"][-1])
        p.update(audit, quality=review(p["events"]), finance=finance)
        p["settlement"] = settlement(p["finance"], p.setdefault("adjustments", []))
        return apply_forms(p)
    return store.update(pid, append, raw)


class Templates(Input):
    request: str = Field(min_length=1, max_length=140, pattern=r"^[^\x00-\x1f]+$")
    minutes: str = Field(min_length=1, max_length=140, pattern=r"^[^\x00-\x1f]+$")


@app.post("/api/{pid}/templates")
def customize(pid: int, titles: Templates, request: Request):
    return store.update(pid, lambda p: apply_forms(p | stamp(request) | {"templates": titles.model_dump()}))


@app.get("/api/{pid}/preview")
def preview(pid: int):
    project = store.get(pid)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "draft.pdf"
        export_pdf(project, path)
        return Response(path.read_bytes(), media_type="application/pdf",
                        headers={"Content-Disposition": "inline; filename=draft.pdf"})


@app.get("/api/{pid}/zip")
def download(pid: int):
    p = project(pid)
    data = BytesIO()
    with TemporaryDirectory() as folder, ZipFile(data, "w", ZIP_DEFLATED) as archive:
        for ext, export in (("docx", export_docx), ("xlsx", export_xlsx), ("pdf", export_pdf)):
            path = Path(folder) / f"du-thao.{ext}"
            export(p, path)
            archive.write(path, path.name)
        export_report(p, Path(folder))
        for ext in ("docx", "pdf"):
            report = Path(folder) / f"so-cong-trinh.{ext}"
            archive.write(report, report.name)
        for digest, metadata in sources(p).items():
            suffix = Path(metadata["name"]).suffix.lower()
            archive.writestr(f"sources/{digest}{suffix}", store.source(pid, digest))
        archive.writestr("project.json", json.dumps(p, ensure_ascii=False, indent=2))
    return Response(data.getvalue(), media_type="application/zip", headers={
        "Content-Disposition": f"attachment; filename=project-{pid}-{secrets.token_hex(5)}.zip"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=os.getenv("OS_HOST", "127.0.0.1"), port=8765)
