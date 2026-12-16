"""Local Phase 1 workbench for synthetic records."""
import base64
import hashlib
import logging
import sqlite3
import json
import os
import secrets
from datetime import date, datetime, timezone
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from openpyxl import Workbook
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from src import store
from src.modules.ai_review import analyze_project
from src.modules.evidence import decode
from src.modules.trace import link
from src.modules.settlement import settlement
from src.modules.boq_import import read_xls, read_xlsx
from src.modules.contract import analyze, read_docx
from src.modules.dossier_docx import export_docx
from src.modules.dossier_pdf import export_pdf
from src.modules.dossier_pipeline import build_dossier
from src.modules.dossier_xlsx import export_xlsx
from src.modules.print_plan import plan_pdfs
from src.modules.single_form import workbook_bytes
from src.modules.auto_form import render_one
from src.modules.mail_template import template_bytes
from src.modules.final_account import summarize
from src.modules.forms import apply_forms
from src.modules.proposals import propose
from src.modules.quality import review, checklist_status
from src.modules.hidden_work import validate_hidden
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
    try:
        users = json.loads(os.getenv("OS_USERS", "{}"))
        if not isinstance(users, dict) or any(
            not isinstance(config, list) or len(config) not in (2, 3)
            or not all(isinstance(x, str) and x.strip() for x in config[:2])
            or config[0] not in ("viewer", "editor") or not name.strip()
            or (len(config) == 3 and (not isinstance(config[2], list)
                or any(type(n) is not int or n < 1 for n in config[2])))
            for name, config in users.items()
        ):
            raise ValueError
    except ValueError:
        return error("Cấu hình OS_USERS không hợp lệ", 503)
    request.state.can_edit = True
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
                request.state.can_edit = role == "editor"
                if write and role != "editor":
                    return error("Chỉ được xem", 403)
                break
        else:
            return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="Construction"'})
    response = await call_next(request)
    if write:
        logging.getLogger("uvicorn.error").info(
            "operation=%s status=%d", getattr(request.scope.get("route"), "name", "unknown"),
            response.status_code)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    fields = ", ".join(str(e["loc"][-1]) for e in exc.errors() if e["loc"])
    return error("Thiếu hoặc sai định dạng dữ liệu " + fields[:160], 422)


@app.exception_handler(sqlite3.Error)
async def database_error(request, exc):
    logging.getLogger("uvicorn.error").error("SQLite %s", type(exc).__name__)
    return error("Không thể xử lý dữ liệu. Kiểm tra phiên bản và quyền truy cập SQLite.", 503)


@app.exception_handler(ValueError)
async def invalid(request, exc):
    message = str(exc)
    if message.startswith(("Invalid ", "Missing ", "Duplicate ", "Empty ")):
        issue, _, row = message.partition(" at row ")
        issue = issue.replace("Invalid or duplicate BOQ row ", "Thiếu mô tả hoặc trùng mã BOQ tại dòng ")
        for en, vi in (("Invalid BOQ headers", "Thiếu tiêu đề"), ("Duplicate BOQ header", "Trùng tiêu đề"),
                       ("Empty BOQ", "Dự toán trống"), ("Invalid ", "Sai "), ("Missing ", "Thiếu "),
                       ("quantity or price", "khối lượng hoặc đơn giá"), ("unit_price", "đơn giá"),
                       ("quantity", "khối lượng"), ("description or unit", "mô tả hoặc đơn vị"),
                       ("description", "mô tả"), ("unit", "đơn vị"), ("code", "mã"), ("number", "số"),
                       ("cell", "ô dữ liệu")):
            issue = issue.replace(en, vi)
        message = issue + (" tại dòng " + row if row else "")
    return error(message)


@app.exception_handler(KeyError)
async def missing(request, exc):
    return error("Không tìm thấy dự án", 404)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class StaleProfile(Exception):
    pass


class Profile(Input):
    expected_version: str | None = Field(default=None, min_length=1)
    name: str = Field(min_length=1, max_length=160)
    building: str = ""
    section: str = ""
    contractor: str = ""
    package: str = ""


class Checklist(Input):
    code: str = Field(min_length=1)
    zone: str = Field(min_length=1)
    required: list[str] = Field(min_length=1)


class ContractUpload(Input):
    content: str


class Project(Profile):
    contract_docx: str | None = None
    sheet: str | None = None
    header_row: int = 1
    mapping: dict[str, int] | None = None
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
    concealed: bool = False
    review_ref: str = ""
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
    return dict(actor=request.state.actor, operation=request.scope["route"].name,
                recorded=datetime.now(timezone.utc).isoformat())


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


@app.get("/session")
def session(request: Request):
    return dict(actor=request.state.actor, can_edit=request.state.can_edit,
                can_create=request.state.can_edit and request.state.allowed is None)


@app.get("/api")
def projects(request: Request):
    allowed = request.state.allowed
    return [p for p in store.listing() if allowed is None or p["id"] in allowed]


@app.post("/api/contract/preview")
def preview_contract(data: ContractUpload, request: Request):
    if request.state.allowed is not None:
        return error("Tài khoản giới hạn dự án không thể tạo dự án", 403)
    text, _ = read_docx(data.content)
    return {"text": text}


@app.post("/api")
def create(data: Project, request: Request):
    if request.state.allowed is not None:
        return error("Tài khoản giới hạn dự án không thể tạo dự án", 403)
    p, raw = prepare(data, request)
    original = None
    if data.contract_docx is not None:
        text, original = read_docx(data.contract_docx)
        if text != data.contract:
            raise ValueError("Nội dung hợp đồng không khớp bản DOCX đã chọn")
        p["contract_source"] = dict(name="hop-dong.docx", size=len(original),
                                    sha256=hashlib.sha256(original).hexdigest())
    return store.create(p, raw, contract_raw=original, import_key=request.headers.get("idempotency-key"))


def prepare(data, request):
    try:
        raw = base64.b64decode(data.file, validate=True)
    except ValueError as exc:
        raise ValueError("Dữ liệu Excel không hợp lệ") from exc
    legacy = raw.startswith(bytes.fromhex("D0CF11E0A1B11AE1"))
    try:
        if not legacy:
            with ZipFile(BytesIO(raw)) as archive:
                if len(archive.namelist()) != len(set(archive.namelist())):
                    raise ValueError("Tệp Excel có thành phần trùng tên")
                if any(name.lower().endswith("vbaproject.bin") for name in archive.namelist()):
                    raise ValueError("Không nhận tệp Excel có macro")
                if sum(f.file_size for f in archive.infolist()) > 16_000_000:
                    raise ValueError("Excel quá lớn")
        reader = read_xls if legacy else read_xlsx
        rows = reader(BytesIO(raw), sheet=data.sheet, header_row=data.header_row,
                         mapping=data.mapping, with_source=True)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Không đọc được Excel") from exc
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
    p["boq_source"] = {"name": "boq.xls" if legacy else "boq.xlsx", "sha256": p["boq_sha256"], "size": len(raw)}
    return plan_project(p, Plan(start=data.start, sequence=sequence,
                                durations=dict.fromkeys(sequence, data.days))), raw


@app.post("/api/demo")
def demo_project(request: Request):
    from src.demo import example
    if request.state.allowed is not None:
        return error("Tài khoản giới hạn dự án không thể tạo dự án", 403)
    data, events, adjustments = example()
    p, raw = prepare(Project(**data), request)
    p["demo"] = True
    for row in events:
        event = Event(**row)
        if event.attachment:
            raise ValueError("DEMO chỉ dùng tham chiếu giả lập")
        append_event(p, event, event.model_dump(exclude={"attachment"}), request)
    for adjustment in adjustments:
        p["adjustments"].append(dict(kind="adjustment", **Adjustment(**adjustment).model_dump(), **stamp(request)))
    p["settlement"] = settlement(p["finance"], p["adjustments"])
    return store.create(p, raw, import_key=request.headers.get("idempotency-key"))


@app.post("/api/{pid}/profile")
def profile(pid: int, data: Profile, request: Request):
    def update(p):
        if data.expected_version is not None and data.expected_version != p.get("recorded"):
            raise StaleProfile
        if p.get("demo") and "DEMO" not in data.name.upper():
            raise ValueError("Dự án mẫu phải giữ nhãn DEMO")
        return apply_forms(p | data.model_dump(exclude={"expected_version"}) | stamp(request))
    try:
        return store.update(pid, update)
    except StaleProfile:
        return error("Dự án đã thay đổi. Tải lại trước khi lưu.", 409)


@app.post("/api/{pid}/checklist")
def checklist(pid: int, data: Checklist, request: Request):
    def update(p):
        current = [entry for entry in p.get("checklists", [])
                   if (entry["code"], entry["zone"]) != (data.code, data.zone)]
        current.append(checklist_status(p, data.model_dump()))
        return p | stamp(request) | {"checklists": current}
    return store.update(pid, update)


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
    if "contract_source" in p:
        source = p["contract_source"]
        files[source["sha256"]] = source
    return files


@app.get("/api/{pid}/files/{digest}")
def original(pid: int, digest: str):
    from urllib.parse import quote
    metadata = sources(store.get(pid))[digest]
    return Response(store.source(pid, digest), media_type="application/octet-stream", headers={
        "Content-Disposition": "attachment; filename*=UTF-8''" + quote(metadata["name"]),
        "X-Content-Type-Options": "nosniff"})


@app.get("/api/{pid}/revisions")
def revision_index(pid: int):
    return store.revisions(pid)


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

    return store.update(pid, lambda p: append_event(p, event, item, request), raw)


def append_event(p, event, item, request):
    validate_hidden(item)
    if event.code not in {r["code"] for r in p["rows"]}:
        raise ValueError("Không có mã BOQ này")
    if event.kind in ("acceptance", "variation", "payment", "eligibility") and not event.confirmed:
        raise ValueError("Cần xác nhận đã có chứng từ được duyệt")
    if event.kind == "execution":
        try:
            date.fromisoformat(event.period)
        except ValueError as exc:
            raise ValueError("Ngày nhật ký không phù hợp, cần năm-tháng-ngày") from exc
    audit = stamp(request)
    p["events"].append(item | audit)
    finance = summarize(p["rows"], p["events"], ceiling_at="eligibility")
    link(p["events"][:-1], p["events"][-1])
    p.update(audit, quality=review(p["events"]), finance=finance)
    p["settlement"] = settlement(p["finance"], p.setdefault("adjustments", []))
    if p.get("checklists"):
        p["checklists"] = [checklist_status(p, entry) for entry in p["checklists"]]
    return apply_forms(p)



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


@app.get("/api/{pid}/draft/{kind}.{ext}")
def one_draft(pid: int, kind: str, ext: str, code: str, source: str = "", version: str = ""):
    from urllib.parse import quote
    p = project(pid)
    if version and version != p.get("recorded"):
        return error("Dữ liệu đã thay đổi. Vui lòng tải lại dự án.", 409)
    content = render_one(p, code, kind, source, ext)
    name = {"minutes": "Bien-ban", "request": "Phieu", "diary": "Nhat-ky"}[kind]
    filename = quote("-".join(filter(None, [name, code[:60], source])) + "." + ext, safe="")
    media = "application/pdf" if ext == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    mode = "inline" if ext == "pdf" else "attachment"
    return Response(content, media_type=media, headers={
        "Content-Disposition": f"{mode}; filename*=UTF-8''{filename}",
        "X-Content-Type-Options": "nosniff"})


@app.get("/api/{pid}/batch.zip")
def batch_drafts(pid: int, indices: str, version: str, mode: str = "plan"):
    """Resolve every selection against the same immutable snapshot."""
    p = project(pid)
    if not version or version != p.get("recorded"):
        return error("Dự án đã thay đổi. Tải lại và kiểm tra lựa chọn.", 409)
    parts = indices.split(",")
    if mode not in ("plan", "requests"):
        raise ValueError("Nguồn hồ sơ không hợp lệ")
    issued = mode == "requests"
    rows = ([d for d in p["documents"] if d.get("request_ref")] if issued else p["register"])
    if len(parts) > len(rows) or any(
        not s.isascii() or not s.isdecimal() or len(s) > 8 for s in parts
    ):
        raise ValueError("Danh sách công việc không hợp lệ")
    positions = {int(s) for s in parts}
    if len(positions) != len(parts) or max(positions) >= len(rows):
        raise ValueError("Công việc trùng hoặc ngoài dự toán")
    selected = [rows[i] for i in sorted(positions)]
    codes = {r["boq_code"] for r in selected}
    scopes = {(r["boq_code"], r["zone"]) for r in selected} if issued else set()
    plans = [d for d in p["documents"] if not d.get("request_ref") and d["boq_code"] in codes]
    templates = {(d["boq_code"], d["document_id"].split("-")[-1]): d for d in plans}
    if len(plans) != 2 * len(codes) or any(
        (code, suffix) not in templates for code in codes for suffix in ("1", "2")
    ):
        raise ValueError("Thiếu hoặc trùng mẫu phiếu và biên bản")
    docs = []
    if issued:
        for row in selected:
            template = templates[row["boq_code"], "1"]
            docs.extend([dict(row, title=template["title"], document_id=f'PY-{row["document_id"]}-1'), row])
    else:
        docs = plans
    stem = "Du-thao-theo-phieu" if issued else "Du-thao-ke-hoach"
    content = BytesIO()
    with TemporaryDirectory() as tmp, ZipFile(content, "w", ZIP_DEFLATED) as archive:
        for ext, export in (("pdf", export_pdf), ("docx", export_docx)):
            path = Path(tmp) / (stem + "." + ext)
            export(dict(p, documents=docs), path)
            archive.write(path, path.name)
        from src.modules.quality_review_html import render_quality_review
        archive.writestr("Kiem-tra-ban-nhap.html", render_quality_review(docs, planned=not issued))
        archive.writestr("Doi-chieu.json", json.dumps(dict(
            project=p["name"], version=version,
            mode=mode, codes=[r["boq_code"] for r in selected],
            requests=[{key: r.get(key) for key in ("document_id", "boq_code", "zone",
                       "request_ref", "request_period", "requested_quantity")}
                      for r in selected if issued],
            checklists=[c for c in p.get("checklists", []) if c["code"] in codes
                        and (not issued or (c["code"], c["zone"]) in scopes)]
        ), ensure_ascii=False, indent=2))
    return Response(content.getvalue(), media_type="application/zip", headers={
        "Content-Disposition": f"attachment; filename=Du-thao-{pid}-{len(selected)}.zip"})


@app.get("/api/{pid}/form.xlsx")
def single_sheet(pid: int):
    return Response(workbook_bytes(project(pid)),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=InHoSo.xlsx"})


@app.get("/mail-template.docx")
def mail_template():
    return Response(template_bytes(),
                    media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": "attachment; filename=MauWord.docx"})


@app.get("/api/{pid}/zip")
def download(pid: int, revision: int | None = None):
    p = project(pid) if revision is None else store.revision(pid, revision)
    if "settlement" not in p:
        p["settlement"] = settlement(p["finance"], p.setdefault("adjustments", []))
    data = BytesIO()
    with TemporaryDirectory() as folder, ZipFile(data, "w", ZIP_DEFLATED) as archive:
        for ext, export in (("docx", export_docx), ("xlsx", export_xlsx), ("pdf", export_pdf)):
            path = Path(folder) / f"du-thao.{ext}"
            export(p, path)
            archive.write(path, path.name)
        if p.get("register") and p.get("diary") and p.get("rows"):
            for name, content in plan_pdfs(p):
                archive.writestr("in-a4/" + name, content)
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
