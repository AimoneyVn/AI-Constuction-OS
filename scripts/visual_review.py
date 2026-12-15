"""Collect unmodified Chromium viewports and original exports of the pinned Alpha."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import fitz
from docx import Document
from openpyxl import load_workbook
from PIL import Image
from playwright.sync_api import sync_playwright, expect

SHA = "97dc83bea2b724dbb47d96e86d7f75244a319534"
ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
URL = "http://127.0.0.1:8876"
assert (
    subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    == SHA
)
assert not subprocess.check_output(
    ["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT
)
screens = OUT / "screenshots"
exports = OUT / "exports"
pages = OUT / "pages"
for folder in (screens, exports, pages):
    folder.mkdir(parents=True, exist_ok=False)


def snap(page, name, target=None):
    if target:
        target.evaluate("el => el.scrollIntoView({block:'start'})")
        page.mouse.wheel(0, -24)
    else:
        page.evaluate("window.scrollTo(0,0)")
    page.mouse.move(20, 20)
    page.wait_for_timeout(400)
    file = screens / (name + ".png")
    page.screenshot(path=file, full_page=False)
    with Image.open(file) as im:
        assert im.size == (1920, 1080)
        if name.startswith("10-"):
            # Ensure the embedded PDF rendered, not a blank tab or loading surface.
            gray = im.convert("L")
            assert gray.histogram()[255] > 150000 and sum(gray.histogram()[:45]) > 2000
    print(file.name, flush=True)


def capture(browser):
    page = browser.new_page(
        viewport={"width": 1920, "height": 1080}, device_scale_factor=1, locale="vi-VN"
    )
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(15000)
    page.goto(URL)
    with page.expect_response(URL + "/api/demo") as created:
        page.locator("#demo").click()
    assert created.value.ok
    data = created.value.json()
    assert data["demo"] and data["id"] == 1
    expect(page.locator("#title")).to_have_text(data["name"])
    page.reload()
    expect(page.locator("#title")).to_have_text(data["name"])

    def tab(name):
        page.get_by_role("button", name=name, exact=True).click()
        expect(page.locator("nav .active")).to_have_text(name)

    snap(page, "01-dashboard")
    page.get_by_text("Chỉnh sửa thông tin dự án", exact=True).click()
    snap(page, "02-du-an", page.locator("#profile").locator(".."))
    tab("Dự toán")
    snap(
        page,
        "03-boq",
        page.get_by_role("heading", name="Đề xuất công việc", exact=True).locator(".."),
    )
    tab("Tiến độ")
    snap(page, "04-tien-do")
    tab("Ghi nhận")
    snap(page, "05-ghi-nhan", page.locator("#record"))
    tab("Chất lượng")
    snap(page, "06-chat-luong")
    draft = page.get_by_role("heading", name="Dự thảo nghiệm thu", exact=True).first
    snap(page, "07-nghiem-thu", draft.locator(".."))
    tab("Quyết toán")
    expect(page.locator("#view")).to_contain_text("650000.0")
    snap(page, "08-quyet-toan")
    tab("Phiên bản")
    expect(page.get_by_role("heading", name="Lịch sử dự án")).to_be_visible()
    snap(page, "09-phien-ban")
    with page.expect_download() as dl:
        page.locator("#export").click()
    archive = exports / dl.value.suggested_filename
    dl.value.save_as(archive)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert json.loads(z.read("project.json")) == data
        for filename in z.namelist():
            path = (exports / filename).resolve()
            assert path.is_relative_to(exports)
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(z.read(filename))
    tab("Chất lượng")
    link = page.get_by_role("link", name="Xem trước PDF")
    with page.expect_popup() as popup:
        link.click()
    pdf = popup.value
    pdf.wait_for_url(URL + "/api/1/preview", wait_until="commit")
    pdf.wait_for_timeout(3500)
    print("Preview", pdf.url, pdf.title(), flush=True)
    snap(pdf, "10-xem-truoc-ho-so")
    resp = page.request.get(pdf.url)
    assert resp.ok and resp.headers["content-type"] == "application/pdf"
    (exports / "xem-truoc.pdf").write_bytes(resp.body())
    assert not errors, errors
    return data


with tempfile.TemporaryDirectory() as d:
    db = Path(d) / "demo.db"
    env = dict(os.environ, OS_DB=str(db), OS_USERS="{}", OS_HOST="127.0.0.1")
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "src.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8876",
        ],
        cwd=ROOT,
        env=env,
    )
    try:
        for _ in range(100):
            assert proc.poll() is None
            try:
                with urlopen(URL + "/api", timeout=2) as r:
                    assert json.load(r) == []
                break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Startup failed")
        with sync_playwright() as pw:
            chromium = pw.chromium.launch(
                channel="chromium", executable_path=os.getenv("REVIEW_CHROMIUM")
            )
            version = chromium.version
            data = capture(chromium)
            chromium.close()
        with sqlite3.connect(db) as con:
            assert con.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            assert (
                json.loads(
                    con.execute(
                        "SELECT body FROM project_snapshots WHERE project=1 ORDER BY sequence DESC LIMIT 1"
                    ).fetchone()[0]
                )
                == data
            )
            assert not con.execute("PRAGMA foreign_key_check").fetchall()
    finally:
        proc.terminate()
        proc.wait(timeout=15)

texts: dict[str, list[str]] = {}
stats = []
for file in sorted(exports.glob("*.pdf")):
    with fitz.open(file) as doc:
        texts[file.stem] = []
        for page in doc:
            name = f"{file.stem}-{page.number + 1:02d}"
            page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False).save(
                pages / (name + ".png")
            )
            text = page.get_text()
            texts[file.stem].append(text)
            lines = [
                line
                for block in page.get_text("dict")["blocks"]
                for line in block.get("lines", [])
            ]
            boxes = [fitz.Rect(line["bbox"]) for line in lines]
            assert boxes and "\ufffd" not in text and "DỰ THẢO" in text
            assert all(page.rect.contains(b) for b in boxes)
            stats.append(
                {
                    "page": name,
                    "lines": len(lines),
                    "fonts": sorted(
                        set(span["font"] for line in lines for span in line["spans"])
                    ),
                    "first": text.splitlines()[2:4],
                    "last": text.splitlines()[-2:],
                    "overlap": sum(
                        (b & c).height > 3 and (b & c).width > 3
                        for i, b in enumerate(boxes)
                        for c in boxes[i + 1 :]
                    ),
                }
            )
assert texts["du-thao"] == texts["xem-truoc"]
for index in range(1, 7):
    draft_png = pages / f"du-thao-{index:02d}.png"
    preview_png = pages / f"xem-truoc-{index:02d}.png"
    assert draft_png.read_bytes() == preview_png.read_bytes()
for stem, terms in [
    (
        "du-thao",
        [
            "DEMO • Nhà mẫu",
            "Phiếu yêu cầu nghiệm thu",
            "Xây tường DEMO",
            "Trát tường DEMO",
            "DEMO A",
            "DEMO B",
        ],
    ),
    (
        "so-cong-trinh",
        ["Quyết toán dự thảo", "7500000", "6750000.0", "-100000", "650000.0"],
    ),
]:
    word = Document(str(exports / (stem + ".docx")))
    for content in [" ".join(texts[stem]), " ".join(p.text for p in word.paragraphs)]:
        for term in terms:
            assert term in content, (stem, term)
book = load_workbook(exports / "du-thao.xlsx", read_only=True)
assert list(book["totals"].values)[1][-1] == "650000.0"
assert len(list(book["events"].values)) == 17
sheets = {s.title: len(list(s.values)) - 1 for s in book}
book.close()
raw = next((exports / "sources").glob("*.xlsx"))
assert hashlib.sha256(raw.read_bytes()).hexdigest() == data["boq_sha256"]
book = load_workbook(raw, read_only=True)
assert list(book.active.values)[1][1] == "Xây tường DEMO"
book.close()
summary = dict(
    sha=SHA, chromium=version, settlement=data["settlement"], sheets=sheets, pages=stats
)
(OUT / "checks.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
print(json.dumps(summary, ensure_ascii=False), flush=True)

assert len(stats) == 16 and not any(s["overlap"] for s in stats)
assert all(s["fonts"] == ["DejaVuSans"] for s in stats)
assert [
    float(data["settlement"][key])
    for key in ("gross", "adjustments", "net", "allocated", "balance")
] == [7500000, -100000, 7400000, 6750000, 650000]
(OUT / "BAO-CAO.md").write_text(
    f"""# Kiểm tra trực quan Alpha Giai đoạn 1

Mã ứng dụng trên feature/phase1 là `{SHA}`. Workflow chạy riêng trên nhánh review.
Playwright dùng Chromium {version} ở 1920×1080, hệ số điểm ảnh 1. FastAPI phục vụ cả API và giao diện, SQLite dùng tệp mới trên máy kiểm thử. Không cấu hình tài khoản trong phiên cục bộ này.

## Kết quả

- Nút DEMO tạo “DEMO • Nhà mẫu”. Sau khi tải lại, dự án vẫn hiển thị. Bản lưu SQLite và JSON trong ZIP khớp với API. Kiểm tra toàn vẹn và khóa ngoại đạt.
- Thư mục screenshots có 10 ảnh gốc của 7 tab và các chế độ xem liên quan. 02 là biểu mẫu dự án trong Tổng quan. 07 là dự thảo nghiệm thu trong Chất lượng. Hai chức năng này chưa có tab riêng. 10 là trình đọc PDF của Chromium mở từ liên kết Xem trước PDF.
- exports chứa ZIP gốc và nội dung giải nén gồm hai DOCX, hai PDF, bảng XLSX tổng hợp, XLSX nguồn trong sources và JSON. PDF xem trước được tải riêng từ cùng endpoint với ảnh 10. Kiểm tra CRC của ZIP và SHA-256 của BOQ nguồn đạt.
- Đã mở lại cả hai DOCX và kiểm tra các cụm từ, số liệu chính với PDF. Bảng events trong XLSX có 16 dòng dữ liệu. Số dư trong totals khớp giao diện và sổ công trình.
- Giá trị đủ điều kiện 7.500.000 đồng, giữ lại 100.000 đồng, còn 7.400.000 đồng. Hai đợt phân bổ 3.000.000 và 3.750.000 đồng, tổng 6.750.000 đồng. Số dư 650.000 đồng.
- pages chứa 16 PNG ở 144 dpi gồm 6 trang dự thảo, 4 trang sổ công trình và 6 trang xem trước. Văn bản và ảnh render xem trước khớp từng trang dự thảo. checks.json lưu kết quả theo trang, bảng tính và đợt thanh toán.

## Nhận xét khi đọc bản DEMO

Không thấy mất dấu tiếng Việt, ký tự thay thế hay dòng chữ bị cắt ở mép PDF. Các trang dùng DejaVu Sans. Không phát hiện dòng chồng nhau theo ngưỡng giao nhau trên 3 điểm ở cả hai chiều. PDF trình bày trường theo dòng, không có khung bảng như Excel. Chuỗi mã băm dài xuống dòng. Số tiền chưa có dấu phân cách hàng nghìn và một số giá trị hiển thị đuôi .0.

Sổ công trình chia mục #12 giữa trang 2 và 3. Phần quyết toán bắt đầu cuối trang 3 nhưng số dư nằm trên trang 4. Nên giữ mỗi nhóm thông tin trên cùng trang khi in. Trong giao diện, bảng danh mục hồ sơ rộng nên phải cuộn ngang để đọc hết.

Dữ liệu do chức năng DEMO cung cấp. Một số trường còn ghi “Cần bổ sung” hoặc “Chưa xác nhận”. Không thực hiện phê duyệt hay ký. Kết quả chỉ bao phủ bộ DEMO trên Chromium máy tính, chưa xác minh bản in giấy, bố cục Word trong Office hoặc các bộ dữ liệu khác.
""",
    encoding="utf-8",
)
