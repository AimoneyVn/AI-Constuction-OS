"""Run python -m tests.pilot100 NEW_DIRECTORY with Playwright and Chromium."""
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document
from openpyxl import load_workbook
from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

from src.demo100 import export
from tests.browser import URL, server


def verify(folder, p):
    start = date(2027, 1, 4)
    assert len(p["documents"]) == 200 and p["events"] == []
    assert all(len(p[key]) == 100 for key in ("register", "schedule", "diary", "rows"))
    source = load_workbook(folder / "BOQ-100.xlsx", read_only=True)
    values = list(source["BOQ"].values)[1:101]
    source.close()
    with ZipFile(folder / "Ho-so-100.zip") as z:
        assert z.testzip() is None and json.loads(z.read("project.json")) == p
        for file, key in (("BOQ-100.xlsx", "boq_source"), ("Hop-dong.docx", "contract_source")):
            raw = (folder / file).read_bytes()
            assert z.read("sources/" + p[key]["sha256"] + Path(file).suffix) == raw
        book = load_workbook(BytesIO(z.read("du-thao.xlsx")))
        for sheet in ("Danh mục", "Tiến độ", "Nhật ký"):
            assert book[sheet].max_row == 104
        word = Document(BytesIO(z.read("du-thao.docx")))
        paragraphs = "\n".join(a.text for a in word.paragraphs)
        assert paragraphs.count("Chưa xác nhận") == 200
        pages = {}
        for key, count in (("du-thao", 200), ("in-a4/danh-muc", 5), ("in-a4/tien-do", 5), ("in-a4/nhat-ky", 100)):
            pdf = PdfReader(BytesIO(z.read(key + ".pdf")))
            assert len(pdf.pages) == count, (key, len(pdf.pages))
            pages[key] = [page.extract_text() for page in pdf.pages]
            assert all("DỰ THẢO" in text and "\ufffd" not in text for text in pages[key])
        for i, row in enumerate(p["rows"]):
            code = row["code"]
            assert code == f"CV{i+1:03d}"
            assert row["source_row"] == i+2
            assert code in values[i] and row["description"] in values[i]
            assert Decimal(row["quantity"]) == Decimal(str(values[i][4]))
            assert Decimal(row["unit_price"]) == Decimal(str(values[i][5]))
            assert book["Danh mục"].cell(i+5, 2).value == code
            assert book["Tiến độ"].cell(i+5, 1).value == code
            assert book["Nhật ký"].cell(i+5, 2).value == code
            plan, diary = p["schedule"][i], p["diary"][i]
            assert plan["boq_code"] == diary["boq_code"] == p["register"][i]["boq_code"] == code
            assert plan["planned_start"] == plan["planned_end"] == diary["planned_date"] == str(start+timedelta(days=i))
            assert all(diary[k] is None for k in ("actual_quantity", "actual_work", "weather", "personnel", "equipment", "evidence_ref"))
            assert code in pages["in-a4/nhat-ky"][i] and code in pages["in-a4/tien-do"][i//20]
            for j in range(2):
                ref = f"NT-{i+1:04}-{j+1}"
                form = pages["du-thao"][2*i+j]
                assert ref in form and code in form and "Chưa xác nhận" in form
                assert ref in pages["in-a4/danh-muc"][i//20] and ref in paragraphs
        book.close()
    print("100 BOQ, 100 schedules, 100 diaries, 200 inspection forms and source files verified")


def binder(folder, p):
    """Cross-link the verified 100-job layout without changing the original draft ZIP."""
    from pypdf import PdfWriter
    from pypdf.annotations import Link

    output = PdfWriter()
    with ZipFile(folder / "Ho-so-100.zip") as z:
        for key in ("in-a4/danh-muc", "in-a4/tien-do", "du-thao", "in-a4/nhat-ky"):
            output.append(BytesIO(z.read(key + ".pdf")), import_outline=False)
    assert len(output.pages) == 310
    for title, index in (("Danh mục nghiệm thu", 0), ("Tiến độ thi công", 5),
                         ("Phiếu yêu cầu và biên bản", 10), ("Nhật ký", 210)):
        output.add_outline_item(title, index)
    for i, task in enumerate(p["register"]):
        index, line = divmod(i, 20)
        y = 441-20*line
        form, diary = 10+2*i, 210+i
        if not i % 10:
            group = output.add_outline_item(f"CV{i+1:03d} – CV{i+10:03d}", index, is_open=False)
        parent = output.add_outline_item(task["boq_code"]+" • "+task["work"], form, parent=group, is_open=False)
        for title, target in (("Biên bản", form+1), ("Nhật ký", diary), ("Tiến độ", index+5)):
            output.add_outline_item(title, target, parent=parent)
        for x1, x2, dest in ((74, 140, index+5), (140, 422, diary), (545, 644, form), (645, 740, form+1)):
            output.add_annotation(index, Link(rect=(x1, y, x2, y+20), target_page_index=dest))
        output.add_annotation(index+5, Link(rect=(38, y, 806, y+20), target_page_index=index))
        for page in (form, form+1, diary):
            output.add_annotation(page, Link(rect=(30, 782, 565, 825), target_page_index=index))
    dest = folder / "Tra-cuu-100.pdf"
    with dest.open("xb") as target_file:
        output.write(target_file)
    reader = PdfReader(dest)
    assert sum(len(page.get("/Annots", [])) for page in reader.pages) == 800


def pilot(folder):
    folder.mkdir(exist_ok=False)
    export(folder)
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        with server(Path(tmp)):
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.set_default_timeout(120000)
            page.goto(URL)
            form = page.locator("#create")
            for key, value in dict(name="DEMO • Nhà sinh hoạt cộng đồng", building="Nhà chính hai tầng",
                                   section="Xây dựng và hoàn thiện", contractor="Nhà thầu DEMO",
                                   package="DEMO-100", start="2027-01-04", days="1").items():
                form.locator(f"[name={key}]").fill(value)
            form.locator("[name=file]").set_input_files(folder / "BOQ-100.xlsx")
            with page.expect_response(URL + "/api/contract/preview") as preview:
                form.locator("#docx").set_input_files(folder / "Hop-dong.docx")
            assert preview.value.ok
            expect(form.locator("[name=contract]")).to_have_value(preview.value.json()["text"])
            with page.expect_response(lambda r: r.url == URL+"/api" and r.request.method == "POST") as sent:
                form.locator("button").last.click()
            assert sent.value.ok, sent.value.text()
            p = sent.value.json()
            expect(page.locator("#title")).to_have_text(p["name"])
            expect(page.locator("#draftFrame")).to_be_visible()
            page.locator("#draftCode").select_option("CV052")
            for kind, token in (("minutes", "NT-0052-2"), ("request", "NT-0052-1"), ("diary", "NK-0052")):
                page.locator("#draftKind").select_option(kind)
                expect(page.locator("#draftFrame")).to_be_visible()
                expect(page.locator("#draftStatus")).to_contain_text("chưa phê duyệt")
                for ext, link in (("pdf", "#draftPdf"), ("docx", "#draftWord")):
                    expected = page.locator(link).evaluate("a => a.href")
                    assert f"/draft/{kind}.{ext}?" in expected and "code=CV052" in expected
                    with page.expect_download(predicate=lambda item: item.url == expected) as single:
                        page.locator(link).click()
                    file = single.value.path()
                    if ext == "pdf":
                        pdf = PdfReader(file)
                        assert len(pdf.pages) == 1
                        content = pdf.pages[0].extract_text()
                    else:
                        content = " ".join(par.text for par in Document(file).paragraphs)
                    assert token in content and "CV052" in content and "CV051" not in content
                if kind == "minutes":
                    page.wait_for_timeout(800)
                    page.screenshot(path=folder / "Ho-so-tu-dong.png")
            page.locator("#batch summary").click()
            page.locator("#batchFilter").select_option("unknown")
            page.locator("#batchSearch").fill("CV05")
            page.locator("#batchAll").click()
            expect(page.locator("#batchCount")).to_contain_text("10/10 mã · 20 dự thảo")
            page.locator("#batch").screenshot(path=folder / "Chon-nhom.png")
            with page.expect_download() as grouped:
                page.locator("#batchExport").click()
            grouped.value.save_as(folder / "Nhom-10.zip")
            with ZipFile(folder / "Nhom-10.zip") as archive:
                codes = [f"CV{i:03}" for i in range(50, 60)]
                assert json.loads(archive.read("Doi-chieu.json"))["codes"] == codes
                pdf = PdfReader(BytesIO(archive.read("Du-thao-ke-hoach.pdf")))
                assert len(pdf.pages) == 20
                doc = Document(BytesIO(archive.read("Du-thao-ke-hoach.docx")))
                text = " ".join(par.text for par in doc.paragraphs)
                assert "CV049" not in text and "CV060" not in text
                for i, sheet in enumerate(pdf.pages):
                    assert codes[i//2] in sheet.extract_text() and codes[i//2] in text
            page.locator("#batchSearch").fill("CV052")
            expect(page.locator("#batchExport")).to_be_disabled()
            page.locator("#batchFilter").select_option("missing")
            expect(page.locator("#batchRows")).to_contain_text("Không có công việc")
            page.locator("#batch summary").click()
            page.get_by_role("button", name="Tổng quan", exact=True).click()
            page.screenshot(path=folder / "Tong-quan.png")
            with page.expect_download() as download:
                page.locator("#export").click()
            download.value.save_as(folder / "Ho-so-100.zip")
            page.close()
        with server(Path(tmp), fresh=False):
            assert browser.new_page().request.get(URL+"/api/1").json() == p
        browser.close()
    verify(folder, p)
    binder(folder, p)


if __name__ == "__main__":
    pilot(Path(sys.argv[1]).resolve())
