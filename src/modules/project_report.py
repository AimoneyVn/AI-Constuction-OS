"""Render recorded, referenced facts separately from blank inspection templates."""
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import KeepTogether, SimpleDocTemplate, Paragraph

from .dossier_pdf import _FONT, _header, _render_lock, register_font

TITLES = {"execution": "Nhật ký thi công", "material": "Vật liệu đầu vào",
          "test": "Thí nghiệm", "request": "Phiếu yêu cầu", "acceptance": "Nghiệm thu",
          "asbuilt": "Bản vẽ hoàn công", "variation": "Phát sinh",
          "eligibility": "Điều kiện thanh toán", "payment": "Phân bổ thanh toán"}


def sections(p):
    yield "Sổ công trình · " + p["name"], [
        "Hợp đồng (SHA-256) " + p["contract_ref"], "BOQ (SHA-256) " + p["boq_sha256"],
        "Số liệu do người nhập đối chiếu. Tài liệu này không xác nhận kết quả hoặc phê duyệt chi."]
    units = {row["code"]: row["unit"] for row in p["rows"]}
    for index, event in enumerate(p["events"], 1):
        lines = [f'{event["code"]} · {event["zone"]} · {event["period"]}',
                 f'Chứng từ {event["ref"]} · Người nhập {event["actor"]} · {event["recorded"]}']
        if event.get("source_index"):
            lines.append(f'Căn cứ dòng {event["source_index"]} · {event["source_ref"]} · {event["source_period"]}')
        if event["quantity"]:
            lines.append(f'Khối lượng {event["quantity"]} {units[event["code"]]}')
        for key, label in (("weather", "Thời tiết"), ("personnel", "Nhân lực"),
                           ("equipment", "Thiết bị"), ("notes", "Ghi chú")):
            if event.get(key):
                lines.append(f"{label} · {event[key]}")
        if event.get("concealed"):
            lines.append("Công việc che khuất · Tham chiếu kiểm tra " + event["review_ref"])
        if event.get("attachment"):
            lines.append("Tệp nguồn (SHA-256) " + event["attachment"]["sha256"])
        yield f'#{index} · {TITLES[event["kind"]]}', lines
    for row in p["finance"]:
        yield "Đối chiếu " + row["code"] + " (" + units[row["code"]] + ")", [
            f'Hợp đồng {row["quantity"]} · Phát sinh {row["variation"]} · Thực hiện {row["executed"]}',
            f'Nghiệm thu {row["accepted"]} · Đủ điều kiện {row["eligible"]} · Đã phân bổ {row["allocated"]}',
            f'Đơn giá {row["price"]} · Giá trị đủ điều kiện {row["final_amount"]} VND']
    s = p["settlement"]
    yield "Quyết toán dự thảo (VND)", [
        f'Giá trị đủ điều kiện {s["gross"]} · Điều chỉnh {s["adjustments"]} · Tổng {s["net"]}',
        f'Đã phân bổ {s["allocated"]} · Số dư {s["balance"]}']
    for row in s["periods"]:
        yield "Đợt " + row["period"], [
            f'Phân bổ {row["allocated"]} · Điều chỉnh {row["adjustments"]}']
    labels = dict(tax="Thuế", retention="Giữ lại", advance="Tạm ứng", other="Khác")
    for item in p["adjustments"]:
        yield labels[item["category"]], [f'{item["amount"]} VND · {item["period"]} · {item["ref"]}']


def export_report(p, folder):
    word = Document()
    word.sections[0].header.paragraphs[0].text = "DỰ THẢO — CHƯA PHÊ DUYỆT"
    with _render_lock:
        register_font()
        heading = ParagraphStyle("heading", fontName=_FONT, fontSize=14, leading=20,
                                 spaceBefore=12, spaceAfter=5, keepWithNext=True)
        body = ParagraphStyle("body", fontName=_FONT, fontSize=10, leading=15)
        story = []
        for title, lines in sections(p):
            word.add_heading(title, 1)
            group = [Paragraph(escape(title), heading)]
            for line in lines:
                word.add_paragraph(line)
                group.append(Paragraph(escape(line).replace("\n", "<br/>"), body))
            story.append(KeepTogether(group))
        with (folder / "so-cong-trinh.pdf").open("xb") as stream:
            SimpleDocTemplate(stream, pagesize=A4).build(story, onFirstPage=_header, onLaterPages=_header)
    with (folder / "so-cong-trinh.docx").open("xb") as stream:
        word.save(stream)
