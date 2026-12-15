"""Foreground loopback launcher. Only this process observes its own stop file."""
import asyncio
import os
import sys
from pathlib import Path

import uvicorn

RUNTIME = Path("private_data")
RUNNING = RUNTIME / "native.running"
STOP = RUNTIME / "native.stop"


async def serve():
    from src.server import app
    RUNTIME.mkdir(exist_ok=True, mode=0o700)
    if os.name == "nt":
        os.environ.setdefault("DOSSIER_FONT", str(Path(os.environ["WINDIR"]) / "Fonts/arial.ttf"))
    os.environ.setdefault("OS_DB", str(RUNTIME / "site.db"))
    if not Path(os.environ.get("DOSSIER_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")).is_file():
        raise SystemExit("Missing DOSSIER_FONT TrueType file")
    try:
        with RUNNING.open("x") as f:
            f.write(str(os.getpid()))
    except FileExistsError:
        raise SystemExit("Check existing server and private_data/native.running")
    try:
        STOP.unlink(missing_ok=True)
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8765))

        async def watch():
            if os.getenv("OS_OPEN_BROWSER") == "1" and not os.getenv("CI"):
                while not server.started and not STOP.exists():
                    await asyncio.sleep(0.1)
                if server.started and not STOP.exists():
                    import webbrowser
                    try:
                        await asyncio.to_thread(webbrowser.open, "http://127.0.0.1:8765/")
                    except (OSError, webbrowser.Error):
                        print("Mo http://127.0.0.1:8765/ tren trinh duyet.")
            while not STOP.exists():
                await asyncio.sleep(0.25)
            server.should_exit = True

        task = asyncio.create_task(watch())
        try:
            await server.serve()
        finally:
            task.cancel()
    finally:
        STOP.unlink(missing_ok=True)
        RUNNING.unlink(missing_ok=True)


def stop():
    import time
    if RUNNING.exists():
        STOP.touch()
        for _ in range(120):
            if not RUNNING.exists():
                return
            time.sleep(0.25)
        raise SystemExit("Check server status before restarting")


if __name__ == "__main__":
    if sys.argv[1:] == ["start"]:
        asyncio.run(serve())
    elif sys.argv[1:] == ["stop"]:
        stop()
    else:
        raise SystemExit("Usage: python -m src.native start|stop")
