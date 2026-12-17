"""Run the extracted Windows EXE with no external browser traffic or system Python on PATH."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(sys.argv[1]).resolve() / "OS"
URL = "http://127.0.0.1:8765"
EXE = str(ROOT / "ConstructionOS.exe")


def exercise():
    from playwright.sync_api import sync_playwright, expect

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        external = []

        def local(route):
            if route.request.url.startswith(URL + "/"):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()

        page.route("**/*", local)
        page.goto(URL)
        form = page.locator("#create")
        form.locator("[name=name]").fill("DEMO Offline")
        form.locator("[name=start]").fill("2026-12-14")
        form.locator("[name=days]").fill("2")
        form.locator("[name=file]").set_input_files(ROOT / "samples/DEMO.xlsx")
        form.locator("#docx").set_input_files(ROOT / "samples/DEMO.docx")
        project = json.loads((ROOT / "samples/DEMO.json").read_bytes())["project"]
        expect(form.locator("[name=contract]")).to_have_value(project["contract"])
        with page.expect_response(lambda r: r.url == URL + "/api" and r.request.method == "POST") as result:
            form.locator("button").last.click()
        assert result.value.ok, result.value.text()
        snapshot = result.value.json()
        assert len(snapshot["rows"]) == 2
        expect(page.locator("#draftFrame")).to_be_visible()
        page.locator("#draftCode").select_option("DEMO-02")
        for kind in ("minutes", "request", "diary"):
            page.locator("#draftKind").select_option(kind)
            expect(page.locator("#draftFrame")).to_be_visible()
            # Headless Chromium can also emit a download for the inline PDF blob.
            expected = page.locator("#draftWord").evaluate("a => a.href")
            assert f"/draft/{kind}.docx?" in expected and "code=DEMO-02" in expected
            with page.expect_download(predicate=lambda item: item.url == expected) as single:
                page.locator("#draftWord").click()
            with ZipFile(single.value.path()) as word:
                text = word.read("word/document.xml")
                assert b"DEMO-02" in text and b"DEMO-01" not in text
        with page.expect_download(predicate=lambda item: "/zip" in item.url) as dl:
            page.locator("#export").click()
        with ZipFile(dl.value.path()) as archive:
            assert archive.testzip() is None
            for ext in ("pdf", "xlsx", "docx"):
                assert archive.read("du-thao." + ext)
            assert archive.read("sources/" + snapshot["boq_sha256"] + ".xlsx") == base64.b64decode(project["file"])
            assert archive.read("sources/" + snapshot["contract_source"]["sha256"] + ".docx") == (ROOT / "samples/DEMO.docx").read_bytes()
        assert not external, external
        browser.close()
        return snapshot


env = dict(os.environ, CI="true", PATH=os.environ["SystemRoot"] + r"\System32")
for step in range(2):
    proc = subprocess.Popen([EXE], env=env, cwd=ROOT.parent)
    try:
        for _ in range(60):
            assert proc.poll() is None, proc.returncode
            try:
                with urlopen(URL + "/api", timeout=2) as response:
                    assert response.status == 200
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise TimeoutError("Offline EXE failed to start")
        if step == 0:
            saved = exercise()
        else:
            with urlopen(URL + "/api/1", timeout=5) as response:
                assert json.load(response) == saved
    finally:
        if proc.poll() is None:
            subprocess.run([EXE, "stop"], env=env, check=True, timeout=40)
            assert proc.wait(timeout=10) == 0
print("Offline import, export, shutdown and restart passed")

# Test the packaged catalog entry point without opening a native dialog or Office.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tests.test_catalog_excel import sample_template
from openpyxl import load_workbook
template = ROOT / "Mau thu.xlsx"
sample_template(template)
subprocess.run([str(ROOT / "LapDanhMuc.exe"), "--check", str(ROOT / "samples" / "Du-toan-DEMO.xlsx"),
                str(template)], cwd=ROOT.parent, env=env, check=True, timeout=65)
catalog, = ROOT.glob("DanhMuc-DuThao-*.xlsx")
review = load_workbook(catalog, read_only=True).active
assert review["N8"].value == "Gộp" and review["N6"].value == "Tách"
print("Packaged catalog: BOQ import and grouping verified")
