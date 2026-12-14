"""Run with python tests/browser.py after installing Playwright and Chromium."""
import os
import shutil
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8765"


@contextmanager
def server(folder):
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", 8765))
    env = dict(os.environ, OS_USERS="{}", OS_HOST="127.0.0.1", OS_DB=str(folder / "browser.db"))
    process = subprocess.Popen([sys.executable, "-m", "src.server"], cwd=ROOT, env=env)
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("Server exited during startup")
            try:
                with urlopen(URL + "/api", timeout=1) as response:
                    if response.read().strip() != b"[]":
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
    create.locator("[name=contract]").fill("HĐ mẫu 01\nThanh toán theo đợt.")
    create.locator("[name=file]").set_input_files(path)
    create.locator("[name=start]").fill("2026-12-14")
    create.locator("[name=days]").fill("2")
    with page.expect_response(lambda r: r.url == URL + "/api" and r.request.method == "POST") as sent:
        create.locator("button").last.click()
    assert sent.value.ok, sent.value.text()
    project = sent.value.json()
    endpoint = f"{URL}/api/{project['id']}"
    expect(page.locator("#projects")).to_contain_text(title)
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
    with page.expect_download() as download:
        page.locator("#export").click()
    with ZipFile(download.value.path()) as archive:
        assert archive.testzip() is None
        assert {".xlsx", ".docx", ".pdf"} <= {Path(n).suffix for n in archive.namelist()}
    page.set_viewport_size({"width": 390, "height": 844})
    page.reload()
    expect(page.locator("#projects")).to_contain_text(title)
    assert not errors, errors


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, server(Path(tmp)), sync_playwright() as playwright:
        chromium = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or shutil.which("chromium")
        browser = playwright.chromium.launch(executable_path=chromium)
        try:
            exercise(browser.new_page(), Path(tmp))
        finally:
            browser.close()
    print("Browser pilot passed")
