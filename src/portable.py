"""Entry point for the Windows offline distribution."""
import asyncio
import os
from pathlib import Path
import sys


def local_connections(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
        address = args[0] if event == "socket.getaddrinfo" else args[1]
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("localhost", "127.0.0.1", "::1"):
            raise PermissionError("Bản ngoại tuyến chỉ kết nối trong máy")


def main():
    sys.addaudithook(local_connections)
    os.chdir(Path(__file__).resolve().parents[1])
    os.environ["OS_OPEN_BROWSER"] = "1"
    os.environ["OS_OLLAMA_URL"] = "http://127.0.0.1:11434"
    os.environ["OS_DB"] = str(Path("private_data") / "site.db")
    from src.native import serve, stop
    if sys.argv[1:] == ["stop"]:
        stop()
        return
    print("Construction OS Offline - http://127.0.0.1:8765/")
    print("Giu cua so nay mo. Nhan Ctrl+C de dung.")
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        pass
