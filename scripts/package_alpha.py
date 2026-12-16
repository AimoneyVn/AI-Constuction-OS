"""Build a source-only candidate from the committed tree and a synthetic fixture."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED


ROOT = Path(__file__).resolve().parents[1]
TOP = {"README.md", ".env.example", "CHAY.bat", "setup.bat", "start.bat", "stop.bat",
       "Dockerfile", "compose.yaml", "compose.ai.yaml", "requirements-phase1.txt",
       ".dockerignore", ".gitignore", "AGENTS.md", "frontend/app.html", "tests/windows-smoke.ps1"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def build(folder):
    if git("status", "--porcelain", "--untracked-files=no").strip():
        raise ValueError("Cần commit các thay đổi trước khi đóng gói")
    sha = git("rev-parse", "HEAD").decode().strip()
    names = set(git("ls-tree", "-r", "--name-only", "HEAD").decode().splitlines())
    if not TOP <= names:
        raise ValueError("Thiếu tệp bắt buộc")
    selected = TOP | {name for name in names if
                      (name.startswith(("src/", "tests/")) and name.endswith(".py"))
                      or (name.startswith("docs/") and name.endswith(".md"))
                      or (name.startswith("database/") and name.endswith(".sql"))}
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"Construction-OS-Alpha-{sha[:12]}.zip"
    with TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-m", "src.demo", tmp], cwd=ROOT, check=True)
        files = {name: git("show", "HEAD:" + name) for name in sorted(selected)}
        for name in ("CHAY.bat", "setup.bat", "start.bat", "stop.bat"):
            files[name] = files[name].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        for name in ("DEMO.json", "DEMO.xlsx", "DEMO.docx"):
            files["samples/" + name] = (Path(tmp) / name).read_bytes()
        manifest = dict(commit=sha, status="Alpha candidate", files={
            k: hashlib.sha256(v).hexdigest() for k, v in files.items()})
        with ZipFile(path, "x", ZIP_DEFLATED) as package:
            for name, data in files.items():
                package.writestr(name, data)
            package.writestr("manifest.json", json.dumps(manifest, indent=2))
    with ZipFile(path) as package:
        if package.testzip() or any(package.read(k) != v for k, v in files.items()):
            raise ValueError("Kiểm tra gói thất bại")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with path.with_suffix(".sha256").open("x", encoding="ascii") as out:
        out.write(f"{digest}  {path.name}\n")
    print(path, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    build(parser.parse_args().directory)
