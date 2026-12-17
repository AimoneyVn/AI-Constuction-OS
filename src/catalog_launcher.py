"""Create a local draft from a BOQ and a reviewed Excel template on Windows."""
import ctypes as ct
from ctypes import wintypes as wt
from datetime import datetime
from itertools import count
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


class OpenFileName(ct.Structure):
    _fields_ = [
        ("lStructSize", wt.DWORD), ("hwndOwner", wt.HWND), ("hInstance", wt.HINSTANCE),
        ("lpstrFilter", wt.LPCWSTR), ("lpstrCustomFilter", wt.LPWSTR),
        ("nMaxCustFilter", wt.DWORD), ("nFilterIndex", wt.DWORD),
        ("lpstrFile", wt.LPWSTR), ("nMaxFile", wt.DWORD),
        ("lpstrFileTitle", wt.LPWSTR), ("nMaxFileTitle", wt.DWORD),
        ("lpstrInitialDir", wt.LPCWSTR), ("lpstrTitle", wt.LPCWSTR),
        ("Flags", wt.DWORD), ("nFileOffset", wt.WORD), ("nFileExtension", wt.WORD),
        ("lpstrDefExt", wt.LPCWSTR), ("lCustData", ct.c_ssize_t),
        ("lpfnHook", ct.c_void_p), ("lpTemplateName", wt.LPCWSTR),
        ("pvReserved", ct.c_void_p), ("dwReserved", wt.DWORD), ("FlagsEx", wt.DWORD),
    ]


def choose(title: str, pattern: str) -> Path | None:
    dialog = getattr(ct, "windll").comdlg32
    buffer = ct.create_unicode_buffer(32768)
    options = OpenFileName(
        lStructSize=ct.sizeof(OpenFileName), lpstrTitle=title,
        lpstrFilter=f"Excel ({pattern})\0{pattern}\0\0", nFilterIndex=1,
        lpstrFile=ct.cast(buffer, wt.LPWSTR), nMaxFile=len(buffer),
        Flags=0x1000 | 0x800 | 0x8 | 0x4,  # existing file/path, keep cwd, hide read-only
    )
    if dialog.GetOpenFileNameW(ct.byref(options)):
        return Path(buffer.value)
    error = dialog.CommDlgExtendedError()
    if error:
        raise OSError(f"Lỗi hộp thoại chọn tệp Windows ({error:#x})")
    return None


def notify(message: str, error: bool = False) -> None:
    if sys.platform == "win32":
        getattr(ct, "windll").user32.MessageBoxW(None, message, "Lập danh mục", 16 if error else 64)
    else:
        print(message, file=sys.stderr if error else sys.stdout)


def create(boq: Path, template: Path) -> Path:
    from src.catalog_excel import generate

    if boq.suffix.lower() not in {".xls", ".xlsx", ".xlsm"} or template.suffix.lower() != ".xlsx":
        raise ValueError("Cần BOQ XLS/XLSX/XLSM và mẫu XLSX.")
    if boq.samefile(template):
        raise ValueError("BOQ và mẫu phải là hai tệp khác nhau.")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    with TemporaryDirectory(dir=template.parent) as staging:
        draft = Path(staging) / "DanhMuc.xlsx"
        generate(boq, template, draft)
        for n in count(1):
            dest = template.with_name(f"DanhMuc-DuThao-{stamp}-{n}.xlsx")
            try:
                # Windows rename fails on collision. POSIX rename would overwrite.
                if sys.platform == "win32":
                    draft.rename(dest)
                else:
                    os.link(draft, dest)
            except FileExistsError:
                continue
            return dest
    raise RuntimeError("Không thể lưu danh mục.")


def main() -> None:
    if len(sys.argv)==4 and sys.argv[1]=="--check":
        print(create(Path(sys.argv[2]),Path(sys.argv[3])))
        return
    try:
        args = sys.argv[1:]
        if not args:
            boq = choose("1/2 · Chọn dự toán BOQ", "*.xls;*.xlsx;*.xlsm")
            if not boq:
                return
            template = choose("2/2 · Chọn mẫu HSNT đã kiểm tra (V51 hoặc V52)", "*.xlsx")
            if not template:
                return
        elif len(args) == 2:
            boq, template = map(Path, args)
        else:
            raise ValueError("Cú pháp: LapDanhMuc.exe [BOQ.xlsx Mau.xlsx]")
        output = create(boq.resolve(strict=True), template.resolve(strict=True))
    except Exception as exc:
        notify(f"Không thể lập danh mục.\n{exc}", True)
        raise SystemExit(1) from exc
    notify(f"Đã tạo dự thảo. Hãy kiểm tra trước khi sử dụng.\n{output}")
    if sys.platform == "win32":
        try:
            getattr(os, "startfile")(str(output))
        except OSError as exc:
            notify(f"Hãy mở tệp bằng Excel.\n{output}\n{exc}", True)


if __name__ == "__main__":
    main()
