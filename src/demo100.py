"""Synthetic community building tender. Quantities, prices and scope are illustrative."""
import argparse
from decimal import Decimal
from pathlib import Path

from docx import Document
from docx.shared import Mm, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.pagebreak import Break

# Description | unit | quantity | VND per unit
DATA = """#Chuẩn bị
Phát quang mặt bằng|m²|1250|8500
Thu dọn phế thải|m³|25|155000
Lắp hàng rào tạm|m|140|255000
Lắp cổng công trường|bộ|1|5500000
Lắp biển thông tin dự án|bộ|1|2500000
Dựng nhà điều hành tạm|m²|24|1150000
Lắp tủ điện thi công|bộ|1|6500000
Lắp tuyến cấp nước tạm|m|65|95000
Thi công đường công vụ|m²|160|145000
Định vị tim trục công trình|điểm|20|225000
#Đất nền
Bóc lớp đất hữu cơ|m³|86.5|55000
Đào hố móng đơn|m³|126|95000
Đào rãnh giằng móng|m³|48.5|110000
Vận chuyển đất thừa|m³|140|115000
Sửa đáy hố móng|m²|80|26000
Đầm đáy móng|m²|80|32000
Rải cát đệm móng|m³|8|310000
Thi công lớp đá đệm giằng|m³|4.5|465000
Đổ bê tông lót móng|m³|8|1320000
Đổ bê tông lót giằng|m³|4|1320000
#Móng
Gia công cốt thép móng|kg|3250|22500
Lắp ván khuôn móng|m²|96|245000
Đổ bê tông móng|m³|36|1650000
Lắp cốt thép cổ cột|kg|720|23100
Lắp ván khuôn cổ cột|m²|48|275000
Đổ bê tông cổ cột|m³|3.6|1750000
Lắp cốt thép giằng móng|kg|1650|22600
Lắp ván khuôn giằng móng|m²|120|245000
Đổ bê tông giằng móng|m³|12|1650000
Lấp đất hố móng và đầm chặt|m³|85|95000
#Tầng 1
Lắp ống thoát nước dưới nền|m|58|182000
Đắp cát nền tầng 1|m³|90|320000
Đổ bê tông nền tầng 1|m³|30|1550000
Lắp cốt thép cột tầng 1|kg|2100|23000
Lắp ván khuôn cột tầng 1|m²|96|275000
Đổ bê tông cột tầng 1|m³|7.2|1750000
Lắp ván khuôn dầm sàn tầng 2|m²|395|260000
Lắp cốt thép dầm sàn tầng 2|kg|6100|22500
Đặt ống chờ xuyên sàn tầng 2|vị trí|18|96000
Đổ bê tông dầm sàn tầng 2|m³|49|1650000
#Tầng 2
Lắp ván khuôn cầu thang|m²|42|340000
Lắp cốt thép cầu thang|kg|640|24500
Đổ bê tông cầu thang|m³|5.2|1850000
Lắp cốt thép cột tầng 2|kg|1850|23000
Lắp ván khuôn cột tầng 2|m²|90|275000
Đổ bê tông cột tầng 2|m³|6.75|1750000
Lắp ván khuôn dầm sàn mái|m²|380|260000
Lắp cốt thép dầm sàn mái|kg|5600|22500
Đặt ống chờ thoát nước mái|vị trí|8|112000
Đổ bê tông dầm sàn mái|m³|46|1650000
#Xây và mái
Xây tường bao tầng 1|m³|39|1650000
Xây tường ngăn tầng 1|m³|18|1720000
Đổ lanh tô cửa tầng 1|m³|1.8|2400000
Xây tường bao tầng 2|m³|37|1650000
Xây tường ngăn tầng 2|m³|16|1720000
Đổ lanh tô cửa tầng 2|m³|1.5|2400000
Xây tường chắn mái|m³|12|1750000
Cán tạo dốc sàn mái|m²|300|108000
Chống thấm sàn mái|m²|315|195000
Láng bảo vệ lớp chống thấm mái|m²|300|115000
#Cơ điện âm
Lắp ống cấp nước trục đứng|m|24|165000
Lắp đường cấp nước tầng 1|m|48|92000
Lắp đường cấp nước tầng 2|m|46|92000
Lắp ống thoát nước thải đứng|m|32|195000
Lắp nhánh thoát nước tầng 2|m|28|142000
Lắp ống thoát nước mưa|m|64|188000
Lắp ống luồn dây tầng 1|m|430|32000
Lắp ống luồn dây tầng 2|m|410|32000
Lắp đế âm công tắc và ổ cắm|cái|126|28500
Lắp ống chờ điều hòa|m|68|195000
#Hoàn thiện
Trát tường trong tầng 1|m²|495|128000
Trát tường trong tầng 2|m²|465|128000
Trát mặt ngoài công trình|m²|390|148000
Chống thấm khu vệ sinh|m²|65|205000
Ốp gạch tường khu vệ sinh|m²|152|325000
Lát gạch chống trượt khu vệ sinh|m²|48|368000
Lát nền phòng sinh hoạt tầng 1|m²|228|385000
Lát nền phòng sinh hoạt tầng 2|m²|222|385000
Ốp đá bậc cầu thang|m²|28|950000
Lắp trần thạch cao|m²|420|235000
#Lắp đặt
Bả và sơn tường trong nhà|m²|808|98000
Sơn phủ mặt ngoài|m²|390|125000
Lắp cửa đi nhôm kính|m²|62|2150000
Lắp cửa sổ nhôm kính|m²|85|1850000
Lắp lan can cầu thang|m|18|1250000
Kéo dây điện chiếu sáng|m|1180|18500
Lắp tủ điện phân phối|bộ|3|8250000
Lắp công tắc và ổ cắm|cái|126|115000
Lắp đèn chiếu sáng|bộ|84|365000
Lắp thiết bị vệ sinh|bộ|12|3850000
#Ngoài nhà
Xây hố ga thoát nước sân|cái|8|2150000
Lắp cống thoát nước ngoài nhà|m|75|485000
Đắp nền sân|m³|116|235000
Rải cấp phối đá dăm sân|m³|58|465000
Đổ bê tông nền sân|m³|38|1450000
Lát gạch sân|m²|380|265000
Lắp bó vỉa bồn cây|m|72|235000
Trồng thảm cỏ|m²|125|95000
Lắp đèn sân vườn|bộ|10|1850000
Vệ sinh hoàn thiện công trình|m²|600|18500"""


def export(folder):
    folder.mkdir(parents=True, exist_ok=True)
    book = Workbook()
    sheet = book.active
    sheet.title = "BOQ"
    sheet.append(["Mã", "Nhóm", "Tên công việc", "ĐVT", "Khối lượng", "Đơn giá (VND)", "Thành tiền (VND)"])
    group = ""
    total = Decimal(0)
    for line in DATA.splitlines():
        if line.startswith("#"):
            group = line[1:]
            continue
        task, unit, qty, price = line.split("|")
        amount = Decimal(qty) * int(price)
        total += amount
        sheet.append([f"CV{sheet.max_row:03d}", group, task, unit, Decimal(qty), int(price), amount])
    for col, width in zip("ABCDEFG", [11, 17, 46, 9, 15, 18, 21]):
        sheet.column_dimensions[col].width = width
    for index, row in enumerate(sheet, 1):
        sheet.row_dimensions[index].height = 27 if index == 1 else 23
        for cell in row:
            head = index == 1
            cell.font = Font(name="Arial", size=10, bold=head or cell.column == 1,
                             color="FFFFFF" if head else "123449")
            shade = "E3F4F0" if (index-2) % 10 == 0 else ("F2F6F8" if index % 2 else "FFFFFF")
            cell.fill = PatternFill("solid", fgColor="123449" if head else shade)
            cell.alignment = Alignment(vertical="center", horizontal="center" if head or cell.column in (1, 4)
                                       else "right" if cell.column > 4 else "left", indent=0 if head else 1)
            if cell.column >= 5:
                cell.number_format = "#,##0.00" if cell.column == 5 else "#,##0"
    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.sheet_view.showGridLines = False
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
    sheet.page_setup.scale = 75
    sheet.print_title_rows = "1:1"
    for last in range(21, 101, 20):
        sheet.row_breaks.append(Break(id=last))
    sheet.oddHeader.left.text = "DEMO   /   DỰ TOÁN NHÀ SINH HOẠT CỘNG ĐỒNG"
    sheet.oddFooter.left.text = "Dữ liệu giả lập   •   Không dùng để thanh toán"
    sheet.oddFooter.right.text = "Trang &P / &N"
    doc = Document()
    page = doc.sections[0]
    page.page_width, page.page_height = Mm(210), Mm(297)
    style = doc.styles["Normal"]
    style.font.name = "Arial"
    style.font.size = Pt(12)
    style.font.color.rgb = RGBColor.from_string("123449")
    doc.add_paragraph("DEMO-100    /    DỮ LIỆU GIẢ LẬP").runs[0].bold = True
    doc.add_heading("Dự thảo hợp đồng thi công", 0)
    doc.add_paragraph("Nhà sinh hoạt cộng đồng • Nhà chính hai tầng")
    for title, text in [
        ("01    Phạm vi", "Nhà thầu DEMO thực hiện gói xây dựng và hoàn thiện gồm 100 công việc theo BOQ-100.xlsx."),
        ("02    Giá trị hợp đồng giả lập", f"{total:,.0f} VND theo tổng khối lượng nhân đơn giá của từng dòng.".replace(",", ".")),
        ("03    Tiến độ", "Thứ tự trong dự toán dùng để lập kế hoạch thử. Thời lượng cần được rà soát riêng."),
        ("04    Nghiệm thu", "Hồ sơ dự thảo theo từng mã công việc. Chỉ ghi kết quả theo tài liệu đã kiểm tra."),
        ("05    Thanh toán", "Khối lượng dự kiến không thay thế khối lượng đủ điều kiện thanh toán.")]:
        doc.add_heading(title, 2).runs[0].font.color.rgb = RGBColor.from_string("00786B")
        doc.add_paragraph(text)
    doc.add_paragraph("Chỉ dùng để kiểm thử phần mềm. Không có giá trị pháp lý.")
    for filename, file in [("BOQ-100.xlsx", book), ("Hop-dong.docx", doc)]:
        with (folder / filename).open("xb") as target:
            file.save(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    export(parser.parse_args().folder)
