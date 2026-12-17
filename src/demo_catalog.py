"""Synthetic BOQ for exercising import without confidential files."""
from pathlib import Path
from openpyxl import Workbook


def demo(path: Path):
    book = Workbook()
    tab = book.active
    tab.title = "Khối A"
    for sheet in (tab, book.create_sheet("Khối B")):
        sheet.append(["Mã hiệu", "Tên công việc", "Vị trí", "ĐVT", "Khối lượng"])
        for key, width in zip("ABCDE", (18, 55, 21, 14, 17)):
            sheet.column_dimensions[key].width = width
    tab.append(["BT01", "Đổ bê tông dầm", "Tầng 1", "m³", 14])
    tab.append(["CT01", "Gia công cốt thép dầm", "Tầng 1", "kg", 1200])
    tab.append(["OD01", "Cung cấp và lắp đặt ống PVC âm sàn", "Tầng 1", "m", 35])
    tab.append(["CT02", "Lắp dựng cốt thép dầm", "Tầng 1", "kg", 1200])
    tab.append(["VK01", "Lắp dựng ván khuôn dầm", "Tầng 1", "m²", 90])
    tab.append(["XT01", "Xây tường gạch", "Tầng 1", "m²", 87])
    tab.append(["TR01", "Trát tường", "Tầng 1", "m²", 80])
    book.worksheets[1].append(["CT03", "Gia công cốt thép dầm", "Tầng 2", "kg", 500])
    book.worksheets[1].append(["CT04", "Lắp dựng cốt thép dầm", "Tầng 3", "kg", 500])
    book.save(path)


if __name__ == "__main__":
    import sys
    demo(Path(sys.argv[1]))
