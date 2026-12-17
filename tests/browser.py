"""Run with python tests/browser.py after installing Playwright and Chromium."""
import json
import secrets
import base64
import os
import shutil
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import Request, urlopen
from zipfile import ZipFile

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PORT = int(os.getenv("OS_BROWSER_TEST_PORT", "8765"))
URL = f"http://127.0.0.1:{PORT}"


@contextmanager
def server(folder, *, fresh=True, password=None):
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", PORT))
    env = dict(os.environ, OS_USERS="{}", OS_HOST="127.0.0.1", OS_DB=str(folder / "browser.db"))
    probe_request = Request(URL + "/api")
    if password:
        env["OS_USERS"] = json.dumps({"reader": ["viewer", password, [1]]})
        auth = base64.b64encode(f"reader:{password}".encode()).decode()
        probe_request.add_header("Authorization", "Basic " + auth)
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "src.server:app", "--port", str(PORT)], cwd=ROOT, env=env)
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("Server exited during startup")
            try:
                with urlopen(probe_request, timeout=1) as response:
                    if fresh and response.read().strip() != b"[]":
                        raise RuntimeError("Expected an empty test database")
                break
            except URLError:
                time.sleep(0.1)
        else:
            raise TimeoutError("Server startup timed out")
        yield
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def exercise(page, folder):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(10000)
    page.goto(URL)
    sample = page.request.get(URL + "/demo.xlsx")
    assert sample.ok
    path = folder / "demo.xlsx"
    path.write_bytes(sample.body())
    create = page.locator("#create")
    title = "Công trình kiểm thử 01"
    create.locator("[name=name]").fill(title)
    contract = "Thanh toán theo đợt." if os.getenv("OS_TEST_AI") == "1" else "HĐ mẫu 01\nThanh toán theo đợt."
    create.locator("[name=contract]").fill(contract)
    create.locator("#columns summary").click()
    create.locator("[name=sheet]").fill("Sheet")
    for i, field in enumerate(("code", "description", "unit", "quantity", "unit_price"), 1):
        create.locator(f"[name=map_{field}]").fill(str(i))
    create.locator("[name=start]").fill("2026-12-14")
    create.locator("[name=days]").fill("2")
    duplicate = folder / "duplicate.xlsx"
    workbook = load_workbook(path)
    workbook.active["A3"] = workbook.active["A2"].value
    workbook.save(duplicate)
    workbook.close()
    create.locator("[name=file]").set_input_files(duplicate)
    with page.expect_response(lambda r: r.url == URL + "/api" and r.request.method == "POST") as invalid:
        create.locator("button").last.click()
    assert invalid.value.status == 400, invalid.value.text()
    expect(page.locator("#notice")).to_contain_text(invalid.value.json()["error"])
    assert page.request.get(URL + "/api").json() == []
    create.locator("[name=file]").set_input_files(path)
    with page.expect_response(lambda r: r.url == URL + "/api" and r.request.method == "POST") as sent:
        create.locator("button").last.click()
    assert sent.value.ok, sent.value.text()
    project = sent.value.json()
    assert project["rows"][0]["source_row"] == 2
    assert project["import_options"]["mapping"]["unit_price"] == 5
    endpoint = f"{URL}/api/{project['id']}"
    expect(page.locator("#projects")).to_contain_text(title)
    if os.getenv("OS_TEST_AI") == "1":
        page.get_by_role("button", name="Dự toán", exact=True).click()
        with page.expect_response(endpoint + "/ai", timeout=140000) as reviewed:
            page.locator("#analyze").click()
        assert reviewed.value.ok, reviewed.value.text()
        draft = reviewed.value.json()
        assert draft["schedule"] == project["schedule"]
        assert draft["ai"]["clauses"][0]["quote"] == contract
        assert sorted(draft["ai"]["sequence"]) == ["BT01", "CT02"]
        page.locator("#prefill").click()
        expect(page.locator("#plan")).to_contain_text("Kiểm tra trước")
        assert page.request.get(endpoint).json()["schedule"] == project["schedule"]
    page.get_by_role("button", name="Tiến độ", exact=True).first.click()
    expect(page.locator("body")).to_contain_text("BT01")
    page.get_by_role("button", name="Ghi nhận", exact=True).first.click()
    record = page.locator("#record")
    record.locator("[name=kind]").select_option("execution")
    record.locator("[name=code]").select_option("BT01")
    for field, value in {
        "zone": "Khu A", "quantity": "1", "ref": "NK-01",
        "notes": "Nhật ký thử nghiệm", "period": "2026-12-14",
    }.items():
        record.locator(f"[name={field}]").fill(value)
    with page.expect_response(lambda r: r.url == endpoint and r.request.method == "POST") as saved:
        record.locator("button").last.click()
    assert saved.value.ok, saved.value.text()
    assert page.request.get(endpoint).json()["events"][0]["ref"] == "NK-01"

    def submit(kind, ref, quantity="", period="2026-12-15", duplicate=False):
        record.locator("[name=kind]").select_option(kind)
        record.locator("[name=code]").select_option("BT01")
        for field, value in {"zone": "Khu A", "ref": ref, "period": period,
                             "notes": "Dữ liệu thử nghiệm"}.items():
            record.locator(f"[name={field}]").fill(value)
        if quantity:
            record.locator("[name=quantity]").fill(quantity)
        if kind in {"acceptance", "eligibility", "payment"}:
            record.locator("[name=source_index]").select_option(index=1)
            record.locator("[name=confirmed]").check()
        with page.expect_response(lambda r: r.url == endpoint and r.request.method == "POST") as sent:
            record.locator("button[type=submit]").click()
        if duplicate:
            assert sent.value.status == 400, sent.value.text()
            expect(page.locator("#notice")).to_contain_text("trùng")
        else:
            assert sent.value.ok, sent.value.text()
            expect(record.locator("[name=ref]")).to_have_value("")

    original = page.request.get(endpoint + "/preview").body()
    record.locator("[name=attachment]").set_input_files(
        {"name": "mau.pdf", "mimeType": "application/pdf", "buffer": original})
    submit("material", "VL-01")
    digest = page.request.get(endpoint).json()["events"][-1]["attachment"]["sha256"]
    assert page.request.get(endpoint + "/files/" + digest).body() == original
    submit("test", "TN-01")
    submit("request", "YC-01", "0.8")
    submit("acceptance", "NT-01", "0.8")
    submit("eligibility", "DK-01", "0.7")
    submit("asbuilt", "HC-01", period="V1")
    submit("payment", "TT-01", "0.2", "K1")
    submit("payment", "TT-02", "0.4", "K2")
    submit("payment", "TT-01", "0.1", "K3", duplicate=True)

    persisted = page.request.get(endpoint).json()
    assert len(persisted["events"]) == 9
    assert persisted["events"][-1]["source_ref"] == "DK-01"
    assert persisted["events"][4]["source_ref"] == "YC-01"
    ledger = next(row for row in persisted["finance"] if row["code"] == "BT01")
    for key, expected in {"accepted": "0.8", "eligible": "0.7", "allocated": "0.6",
                          "remaining": "0.1", "amount": "600000"}.items():
        assert Decimal(ledger[key]) == Decimal(expected), ledger
    assert ledger["periods"] == {"K1": "0.2", "K2": "0.4"}
    page.get_by_role("button", name="Quyết toán", exact=True).click()
    summary = page.locator("#view section").filter(
        has=page.get_by_role("heading", name="Tổng hợp quyết toán dự thảo", exact=True)
    ).locator("tbody tr").filter(has_text="BT01")
    for token in ("600.000", "K1", "K2"):
        expect(summary).to_contain_text(token)
    adjustment = page.locator("#adjustments")
    adjustment.locator("[name=category]").select_option("retention")
    for field,value in {"period":"K2", "amount":"-500.25", "ref":"DC-01"}.items():
        adjustment.locator(f"[name={field}]").fill(value)
    adjustment.locator("[name=confirmed]").check()
    with page.expect_response(endpoint + "/adjustments") as changed:
        adjustment.locator("button").click()
    assert Decimal(changed.value.json()["settlement"]["balance"]) == Decimal("99499.75")
    expect(page.locator("#view")).to_contain_text("99.499,75")
    page.get_by_role("button", name="Chất lượng", exact=True).click()
    for ref in ("HC-01", "YC-01", "TN-01", "VL-01", "NT-01"):
        expect(page.locator("#view")).to_contain_text(ref)
    preview = page.get_by_role("link", name="Xem trước PDF")
    href = preview.evaluate("link => link.href")
    assert href == endpoint + "/preview"
    response = page.request.get(href)
    assert response.ok and response.headers["content-type"] == "application/pdf"
    pdf = PdfReader(BytesIO(response.body()))
    assert any("BT01" in sheet.extract_text() for sheet in pdf.pages)

    snapshot = page.request.get(endpoint).json()
    assert snapshot == changed.value.json()
    with page.expect_download() as download:
        page.locator("#export").click()
    with ZipFile(download.value.path()) as archive:
        assert archive.testzip() is None
        assert archive.read("sources/" + digest + ".pdf") == original
        assert {".xlsx", ".docx", ".pdf"} <= {Path(n).suffix for n in archive.namelist()}
        assert archive.read("sources/" + snapshot["boq_sha256"] + ".xlsx") == path.read_bytes()
        assert json.loads(archive.read("project.json")) == snapshot
        for name, tokens in {
            "du-thao": ("BT01", "Bê tông lót", "YC-01"),
            "so-cong-trinh": ("Số dư", "99499.75", "TT-02"),
        }.items():
            word = Document(BytesIO(archive.read(name + ".docx")))
            reader = PdfReader(BytesIO(archive.read(name + ".pdf")))
            word_text = "\n".join(p.text for p in word.paragraphs)
            pdf_text = "\n".join(sheet.extract_text() for sheet in reader.pages)
            for token in tokens:
                assert token in word_text, (name, "docx", token)
                assert token in pdf_text, (name, "pdf", token)
        book = load_workbook(BytesIO(archive.read("du-thao.xlsx")), read_only=True)
        try:
            for sheet, token in (("rows", "Bê tông lót"), ("events", "Nhật ký thử nghiệm"),
                                 ("totals", "99499.75")):
                assert any(token in row for row in book[sheet].values), (sheet, token)
        finally:
            book.close()
    assert not errors, errors
    return snapshot, original


def verify_restart(page, folder, snapshot, original):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    endpoint = f"{URL}/api/{snapshot['id']}"
    assert page.request.get(endpoint).json() == snapshot
    page.goto(URL)
    page.get_by_role("button", name="Dự toán", exact=True).click()
    with page.expect_download() as source:
        page.get_by_role("link", name="boq.xlsx", exact=True).click()
    assert source.value.path().read_bytes() == (folder / "demo.xlsx").read_bytes()
    digest = snapshot["events"][1]["attachment"]["sha256"]
    assert page.request.get(endpoint + "/files/" + digest).body() == original
    page.get_by_role("button", name="Quyết toán", exact=True).click()
    expect(page.locator("#view")).to_contain_text("99.499,75")
    title = snapshot["name"]
    page.set_viewport_size({"width": 390, "height": 844})
    page.reload()
    expect(page.locator("#projects")).to_contain_text(title)
    page.locator("#new").click()
    with page.expect_response(URL + "/api/demo") as created:
        page.locator("#demo").click()
    demo = created.value.json()
    assert demo["demo"] and len(demo["settlement"]["periods"]) == 2
    project_url = URL + "/api/" + str(demo["id"])
    page.locator("#autoOpen").click()
    panel = page.locator("#batch")
    if not panel.evaluate("e=>e.open"):
        panel.locator("summary").click()
    page.locator("#batchMode").select_option("requests")
    expect(page.locator("#batchRows input")).to_have_count(2)
    page.locator("#batchZone").select_option("DEMO B")
    page.locator("#batchPeriod").select_option("2026-01-06")
    page.locator("#batchAll").click()
    expect(page.locator("#batchCount")).to_contain_text("1/1 phiếu")
    if os.getenv("OS_DEMO_OUTPUT"):
        panel.screenshot(path=Path(os.environ["OS_DEMO_OUTPUT"]) / "Loc-phieu.png")
    with page.expect_download() as selected:
        page.locator("#batchExport").click()
    if os.getenv("OS_DEMO_OUTPUT"):
        selected.value.save_as(Path(os.environ["OS_DEMO_OUTPUT"]) / "Vi-tri-B.zip")
    with ZipFile(selected.value.path()) as archive:
        word = Document(BytesIO(archive.read("Du-thao-theo-phieu.docx")))
        body = " ".join(p.text for p in word.paragraphs)
        assert "DEMO B" in body and "DEMO A" not in body and "2026-01-06" in body
    page.locator("#batchPeriod").select_option("2026-01-05")
    expect(page.locator("#batchExport")).to_be_disabled()
    page.get_by_role("button", name="Tổng quan", exact=True).click()
    page.get_by_text("Chỉnh sửa thông tin dự án", exact=True).click()
    form = page.locator("#profile")
    form.locator("[name=building]").fill("DEMO • Khu phụ")
    form.locator("[type=checkbox]").check()
    with page.expect_response(project_url + "/profile") as changed:
        form.locator("button").click()
    assert changed.value.json()["documents"][0]["building"] == "DEMO • Khu phụ"
    page.get_by_role("button", name="Chất lượng", exact=True).click()
    form = page.locator("#checklist")
    form.locator("[name=zone]").fill("DEMO A")
    for kind in ("test", "acceptance"):
        form.locator(f"[value={kind}]").check()
    with page.expect_response(project_url + "/checklist") as checked:
        form.locator("button").click()
    assert checked.value.json()["checklists"][0]["missing"] == ["test"]
    page.get_by_role("button", name="Phiên bản", exact=True).click()
    expect(page.get_by_role("link", name="Tải ZIP phiên bản")).to_have_count(3)
    with page.expect_download() as old:
        page.get_by_role("link", name="Tải ZIP phiên bản").last.click()
    with ZipFile(old.value.path()) as archive:
        assert json.loads(archive.read("project.json")) == demo
    assert not errors, errors


def verify_reader(page, snapshot):
    page.goto(URL)
    expect(page.locator("#actor")).to_contain_text("Chỉ xem")
    expect(page.locator("#title")).to_have_text(snapshot["name"])
    expect(page.locator("#new")).to_be_hidden()
    expect(page.locator("#projects option")).to_have_count(2)
    for label in ("Tổng quan", "Dự toán", "Tiến độ", "Ghi nhận", "Chất lượng", "Quyết toán"):
        page.get_by_role("button", name=label, exact=True).click()
        expect(page.locator("#view form")).to_have_count(0)
        expect(page.locator("#record")).to_be_hidden()
    assert page.request.get(URL + "/api/2/revisions").status == 404
    assert page.request.post(URL + "/api/demo", data={}).status == 403


def exercise_legacy(page):
    import hashlib
    import xlwt

    page.goto(URL)
    form = page.locator("#create")
    form.locator("[name=name]").fill("DEMO XLS")
    contract = Document()
    contract.add_paragraph("DEMO • Hợp đồng")
    contract.add_table(rows=1, cols=1).cell(0, 0).text = "Nghiệm thu theo khu vực."
    original = BytesIO()
    contract.save(original)
    form.locator("#docx").set_input_files(
        {"name": "DEMO.docx", "mimeType": "application/octet-stream", "buffer": original.getvalue()})
    expect(form.locator("[name=contract]")).to_have_value("DEMO • Hợp đồng\nNghiệm thu theo khu vực.")
    form.locator("[name=start]").fill("2026-12-14")
    form.locator("[name=days]").fill("2")
    form.locator("#columns summary").click()
    form.locator("[name=sheet]").fill("Dự toán")
    form.locator("[name=header_row]").fill("2")
    for valid in (False, True):
        book = xlwt.Workbook()
        book.add_sheet("Bìa")
        sheet = book.add_sheet("Dự toán")
        for column, label in enumerate(["Mã", "Tên công việc", "ĐVT", "KL", "Đơn giá (VND)"]):
            sheet.write(1, column, label)
        for column, value in enumerate(["001", "Xây tường", "m²", 1.25, 100 if valid else xlwt.Formula("2+3")]):
            sheet.write(2, column, value)
        stream = BytesIO()
        book.save(stream)
        raw = stream.getvalue()
        form.locator("[name=file]").set_input_files(
            {"name": "DEMO.xls", "mimeType": "application/vnd.ms-excel", "buffer": raw})
        with page.expect_response(lambda r: r.url == URL + "/api" and r.request.method == "POST") as sent:
            form.locator("button").last.click()
        if not valid:
            assert sent.value.status == 400
            assert page.request.get(URL + "/api").json() == []
    assert sent.value.ok, sent.value.text()
    project = sent.value.json()
    row, = project["rows"]
    assert (row["source_sheet"], row["source_row"], row["code"], row["quantity"]) == ("Dự toán", 3, "001", "1.25")
    digest = hashlib.sha256(raw).hexdigest()
    contract_hash = hashlib.sha256(original.getvalue()).hexdigest()
    assert project["contract_source"]["sha256"] == contract_hash
    assert project["clauses"][0]["line"] == 2
    assert project["boq_sha256"] == digest
    page.get_by_role("button", name="Dự toán", exact=True).click()
    with page.expect_download() as docx_source:
        page.get_by_role("link", name="hop-dong.docx", exact=True).click()
    assert docx_source.value.path().read_bytes() == original.getvalue()
    with page.expect_download() as source:
        page.get_by_role("link", name="boq.xls", exact=True).click()
    assert source.value.path().read_bytes() == raw
    with page.expect_download() as download:
        page.locator("#export").click()
    with ZipFile(download.value.path()) as archive:
        assert archive.read(f"sources/{digest}.xls") == raw
        assert archive.read(f"sources/{contract_hash}.docx") == original.getvalue()
        assert json.loads(archive.read("project.json")) == project
        assert archive.testzip() is None


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, sync_playwright() as playwright:
        chromium = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or shutil.which("chromium")
        browser = playwright.chromium.launch(executable_path=chromium)
        try:
            folder = Path(tmp)
            legacy = folder / "legacy"
            legacy.mkdir()
            with server(legacy):
                legacy_page = browser.new_page()
                exercise_legacy(legacy_page)
                legacy_page.close()
            with server(folder):
                page = browser.new_page()
                snapshot, original = exercise(page, folder)
                page.close()
            with server(folder, fresh=False):
                verify_restart(browser.new_page(), folder, snapshot, original)
            password = secrets.token_hex()
            with server(folder, fresh=False, password=password):
                reader = browser.new_page(http_credentials={"username":"reader", "password":password})
                verify_reader(reader, snapshot)
        finally:
            browser.close()
    print("Browser pilot passed")
