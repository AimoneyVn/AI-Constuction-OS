"""Build a Windows x64 ZIP on Python 3.12, without installing anything at run time."""
import hashlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile, ZIP_DEFLATED

import pip

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
EMBED = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
DIGEST = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"


def launcher(target, module="src.portable"):
    # Standard distlib console launcher resolves <launcher_dir> after moving the ZIP.
    distlib = Path(pip.__file__).parent / "_vendor" / "distlib"
    shutil.copyfile(distlib / "LICENSE.txt", target.parent / "distlib-LICENSE.txt")
    payload = io.BytesIO()
    with ZipFile(payload, "w") as app:
        app.writestr("__main__.py", f"""import os, traceback
try:
    from {module} import main
    main()
except (Exception, SystemExit):
    traceback.print_exc()
    if not os.getenv("CI"):
        input("Khong the chay. Hay chup loi phia tren. Nhan Enter de thoat.")
    raise SystemExit(1)
""")
    target.write_bytes((distlib / "t64.exe").read_bytes() +
                       b"#!<launcher_dir>\\rt\\python.exe\n" + payload.getvalue())


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dest = out / f"ConstructionOS-Offline-{commit[:8]}.zip"
    with TemporaryDirectory() as tmp:
        folder = Path(tmp) / "OS"
        runtime = folder / "rt"
        with urlopen(EMBED, timeout=90) as response:
            raw = response.read()
        if hashlib.sha256(raw).hexdigest() != DIGEST:
            raise ValueError("Python runtime hash mismatch")
        with ZipFile(io.BytesIO(raw)) as archive:
            archive.extractall(runtime)
        (runtime / "python312._pth").write_text("python312.zip\n.\nlib\n..\n", encoding="ascii")
        lib = runtime / "lib"
        subprocess.run([sys.executable, "-m", "pip", "install", "--no-compile", "--no-cache-dir",
                        "--only-binary=:all:", "--platform", "win_amd64", "--python-version", "3.12",
                        "--target", str(lib), "-r", str(ROOT / "requirements-phase1.txt"),
                        "-r", str(HERE / "windows.txt")], check=True)
        for scripts in ("bin", "Scripts"):
            if (lib / scripts).is_dir():
                shutil.rmtree(lib / scripts)
        launcher(folder / "ConstructionOS.exe")
        launcher(folder / "LapDanhMuc.exe", "src.catalog_launcher")
        for name in subprocess.check_output(["git", "ls-files", "src", "frontend/app.html"],
                                            cwd=ROOT, text=True).splitlines():
            if name.endswith((".py", ".html")):
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, folder / name)
        subprocess.run([sys.executable, "-m", "src.demo", str(folder / "samples")], cwd=ROOT, check=True)
        subprocess.run([sys.executable, "-m", "src.demo100", str(folder / "samples" / "DEMO-100")],
                       cwd=ROOT, check=True)
        subprocess.run([sys.executable, "-m", "src.demo_catalog", str(folder / "samples" / "Du-toan-DEMO.xlsx")],
                       cwd=ROOT, check=True)
        for name in ("Excel.cmd", "Excel.ps1"):
            shutil.copyfile(HERE / name, folder / name)
        shutil.copyfile(HERE / "HUONG-DAN.txt", folder / "HUONG-DAN.txt")
        (folder / "version.txt").write_text(commit, encoding="ascii")
        with ZipFile(dest, "x", ZIP_DEFLATED) as bundle:
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    bundle.write(path, path.relative_to(folder.parent))
    with ZipFile(dest) as bundle:
        if bundle.testzip():
            raise ValueError("ZIP verification failed")
    dest.with_suffix(".sha256").write_text(hashlib.sha256(dest.read_bytes()).hexdigest()
                                         + "  " + dest.name + "\n", encoding="ascii")
    print(dest)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
