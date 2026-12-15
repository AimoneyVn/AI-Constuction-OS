"""Synthetic fixture only. Export with python -m src.demo DIRECTORY."""
import argparse
import base64
from io import BytesIO
import json
from pathlib import Path

from openpyxl import Workbook
from docx import Document


def example():
    """Return independent API inputs. Confirmation flags only simulate historical data."""
    book = Workbook()
    sheet = book.active
    sheet.title = "DEMO"
    sheet.append(["Mã hiệu", "Tên công việc", "ĐVT", "Khối lượng", "Đơn giá"])
    sheet.append(["DEMO-01", "Xây tường DEMO", "m²", 100, 150000])
    sheet.append(["DEMO-02", "Trát tường DEMO", "m²", 100, 50000])
    stream = BytesIO()
    book.save(stream)
    book.close()
    project = dict(name="DEMO • Nhà mẫu", building="DEMO Nhà 01", section="DEMO Tường",
                   package="DEMO Gói 01", contractor="DEMO Đơn vị mẫu",
                   contract="DEMO • Dữ liệu giả lập, không có giá trị pháp lý.\n"
                            "DEMO • Nghiệm thu từng phần theo khu vực.\n"
                            "DEMO • Thanh toán theo hai kỳ.",
                   start="2026-01-05", days=3, sheet="DEMO",
                   file=base64.b64encode(stream.getvalue()).decode("ascii"))
    events: list[dict] = []

    def add(zone, kind, quantity="", period="", source_index=None):
        index = len(events) + 1
        events.append(dict(code="DEMO-01", zone=zone, ref=f"DEMO-{kind}-{index:02d}",
                           kind=kind, quantity=quantity, period=period, source_index=source_index,
                           notes="DEMO • Giả lập, không phải chứng từ hoặc phê duyệt thực tế.",
                           confirmed=kind in ("acceptance", "eligibility", "payment")))
        return index

    for zone, day in (("DEMO A", "2026-01-05"), ("DEMO B", "2026-01-06")):
        add(zone, "execution", "40", day)
        request = add(zone, "request", "35", day)
        acceptance = add(zone, "acceptance", "30", day, request)
        eligible = add(zone, "eligibility", "25", day, acceptance)
        add(zone, "payment", "10", "DEMO-01", eligible)
        add(zone, "payment", "12.5", "DEMO-02", eligible)
        add(zone, "asbuilt", "30", "DEMO-R1")
        add(zone, "asbuilt", "30", "DEMO-R2")

    adjustments = [dict(category="retention", amount="-100000", period="DEMO-02",
                        ref="DEMO-DC-01", confirmed=True)]
    return project, events, adjustments


def export(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    project, events, adjustments = example()
    payload = dict(project=project, events=events, adjustments=adjustments)
    contract = Document()
    for line in project["contract"].splitlines():
        contract.add_paragraph(line)
    stream = BytesIO()
    contract.save(stream)
    files = {"DEMO.xlsx": base64.b64decode(project["file"]),
             "DEMO.docx": stream.getvalue(),
             "DEMO.json": json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")}
    for name in files:
        if (directory / name).exists():
            raise FileExistsError(directory / name)
    for name, content in files.items():
        with (directory / name).open("xb") as output:
            output.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    export(parser.parse_args().directory)
