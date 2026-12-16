"""A4 indexes and blank site diary pages, tied to the current schedule."""
from datetime import date
from io import BytesIO

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from src.modules.dossier_pdf import _FONT, _render_lock, register_font

NAVY = "#123449"
TEAL = "#00786B"
GRAY = "#476172"
RULE = "#BDD0D5"
PALE = "#E9F5F2"


def day(value):
    return date.fromisoformat(str(value)).strftime("%d/%m/%Y")


def text(c, x, y, value, size=10, color=NAVY, width=None):
    line = " ".join(str(value).split())
    if width and stringWidth(line, _FONT, size) > width:
        size = max(8, size * width / stringWidth(line, _FONT, size) - .1)
        if stringWidth(line, _FONT, size) > width:
            low, high = 0, len(line)
            while low < high:
                mid = (low + high + 1) // 2
                if stringWidth(line[:mid] + "…", _FONT, size) <= width:
                    low = mid
                else:
                    high = mid - 1
            line = line[:low] + "…"
    c.setFillColor(HexColor(color))
    c.setFont(_FONT, size)
    c.drawString(x, y, line)


def box(c, x, y, width, height, color):
    c.setFillColor(HexColor(color))
    c.rect(x, y, width, height, fill=1, stroke=0)


def page(c, p, title, number, total, size, section):
    w, h = size
    box(c, 34, h-36, 18, 5, TEAL)
    text(c, 60, h-38, p["name"], 10, TEAL, w-270)
    text(c, w-202, h-38, "DỰ THẢO  /  CHƯA PHÊ DUYỆT", 10, "#90451D")
    text(c, 34, h-73, title, 20, NAVY, w-252)
    text(c, w-202, h-72, section, 11, TEAL, 166)
    box(c, 34, 40, w-68, .6, RULE)
    text(c, 34, 24, "Kế hoạch dự kiến  •  Nội dung viết tắt (…) xem đầy đủ trong bảng Excel.", 8, GRAY, w-170)
    text(c, w-117, 24, f"Trang {number} / {total}", 9, TEAL)
    c.bookmarkPage(f"page-{number}")
    c.addOutlineEntry(section, f"page-{number}")


def index_pages(c, p, gantt):
    rows = p["register"]
    plans = {s["boq_code"]: s for s in p["schedule"]}
    source = {s["code"]: s for s in p["rows"]}
    size = landscape(A4)
    title = "Tiến độ thi công" if gantt else "Danh mục hồ sơ nghiệm thu"
    c.setTitle(title + " • " + p["name"])
    for start in range(0, len(rows), 20):
        group = rows[start:start+20]
        first = date.fromisoformat(str(plans[group[0]["boq_code"]]["planned_start"]))
        last = date.fromisoformat(str(plans[group[-1]["boq_code"]]["planned_end"]))
        span = (last-first).days+1
        page(c, p, title, start//20+1, (len(rows)+19)//20, size,
             f"Công việc  {start+1:03d} – {start+len(group):03d}")
        note = (f"Trục thời gian riêng từng trang   /   {day(first)} – {day(last)}   /   {span} ngày lịch"
                if gantt else "Mỗi dòng gồm một phiếu yêu cầu và một biên bản theo kế hoạch. Dòng gốc tham chiếu bảng dự toán.")
        text(c, 34, 500, note, 10, GRAY)
        box(c, 34, 461, 774, 26, NAVY)
        headers = [(41, "STT"), (76, "Mã BOQ"), (141, "Công việc")]
        headers += ([(405, "Bắt đầu"), (476, "Kết thúc")] if gantt else
                    [(423, "ĐVT"), (467, "KL dự kiến"), (548, "Phiếu yêu cầu"), (647, "Biên bản"), (747, "Dòng gốc")])
        for x, label in headers:
            text(c, x, 471, label, 9, "#FFFFFF")
        if gantt:
            ticks = min(4, span)
            for t in range(ticks):
                text(c, 551+256*(t*span//ticks)/span, 471, date.fromordinal(first.toordinal()+t*span//ticks).strftime("%d/%m"), 9, "#FFFFFF")
        for i, row in enumerate(group):
            y = 461-(i+1)*20
            if i % 2 == 0:
                box(c, 34, y, 774, 20, "#F0F5F7")
            code, number = row["boq_code"], row["number"]
            values = [(41, number, 30), (76, code, 60), (141, row["work"], 257 if gantt else 274)]
            if gantt:
                plan = plans[code]
                a, b = [date.fromisoformat(str(plan[k])) for k in ("planned_start", "planned_end")]
                values += [(405, day(a), 66), (476, day(b), 66)]
                left = 549 + 256*(a-first).days/span
                right = 549 + 256*((b-first).days+1)/span
                box(c, 549, y+9, 256, .5, RULE)
                box(c, left, y+6, max(.6, right-left), 8, TEAL)
            else:
                values += [(423, row["unit"], 39), (467, row["planned_quantity"], 77),
                           (548, f"NT-{number:04d}-1", 94), (647, f"NT-{number:04d}-2", 94),
                           (747, source[code].get("source_row", "—"), 54)]
            for x, value, width in values:
                text(c, x, y+7, value, 9, NAVY, width)
        c.showPage()


def diary_pages(c, p):
    c.setTitle("Nhật ký thi công • " + p["name"])
    for n, entry in enumerate(p["diary"], 1):
        page(c, p, "Nhật ký thi công", n, len(p["diary"]), A4, f"NK-{n:04d}   /   {day(entry['planned_date'])}")
        box(c, 34, 699, 527, 50, PALE)
        text(c, 45, 730, "CÔNG VIỆC DỰ KIẾN   /   " + entry["boq_code"], 9, TEAL, 504)
        text(c, 45, 710, entry["planned_work"], 12, NAVY, 504)
        text(c, 34, 678, "Công trình  •  " + (p.get("building") or "___________________"), 10, GRAY, 510)
        text(c, 34, 651, "Ngày thực tế  ____ / ____ / ________          Vị trí  ___________________________________", 10)
        for y, label, count in [(615, "01    Thời tiết và điều kiện thi công", 2),
                                (524, "02    Nhân lực, thiết bị và vật liệu", 3),
                                (408, "03    Công việc thực hiện, khối lượng và đơn vị", 4),
                                (264, "04    Kiểm tra chất lượng, sự cố, chỉ dẫn và tài liệu kèm theo", 3)]:
            text(c, 34, y, label, 11, TEAL)
            for j in range(count):
                box(c, 34, y-27*(j+1), 527, .6, RULE)
        text(c, 65, 139, "Người ghi nhật ký", 11)
        text(c, 365, 139, "Người kiểm tra", 11)
        for x in (47, 345):
            box(c, x, 69, 160, .6, RULE)
            text(c, x+40, 54, "Ký, ghi rõ họ tên", 8, GRAY)
        c.showPage()


def plan_pdfs(p):
    """Yield one file at a time. Never write planned quantities as actuals."""
    for name in ("danh-muc", "tien-do", "nhat-ky"):
        with _render_lock:
            register_font()
            output = BytesIO()
            diary = name == "nhat-ky"
            canvas = Canvas(output, pagesize=A4 if diary else landscape(A4), pageCompression=1)
            if diary:
                diary_pages(canvas, p)
            else:
                index_pages(canvas, p, name == "tien-do")
            canvas.save()
        yield name + ".pdf", output.getvalue()
