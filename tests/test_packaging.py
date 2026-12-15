"""Static packaging contracts and real Compose resolution without a daemon."""
import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):
    def test_compose_with_example(self):
        env = {k: v for k, v in os.environ.items() if k != "OS_USERS"}
        resolved = subprocess.check_output(
            ["docker", "compose", "--env-file", ".env.example", "-f", "compose.yaml",
             "config", "--format", "json"], cwd=ROOT, env=env, text=True)
        web = json.loads(resolved)["services"]["web"]
        self.assertEqual(web["environment"]["OS_USERS"], "{}")
        self.assertEqual([(p["host_ip"], str(p["published"]), p["target"])
                          for p in web["ports"]], [("127.0.0.1", "8765", 8765)])
        self.assertTrue(any(v["type"] == "volume" and v["target"] == "/data"
                            for v in web["volumes"]))

    def test_launcher_contract(self):
        setup, start, stop = [(ROOT / name).read_text(encoding="ascii").lower()
                              for name in ("setup.bat", "start.bat", "stop.bat")]
        for script in (setup, start, stop):
            self.assertIn('cd /d "%~dp0" || exit /b 1', script)
            self.assertNotIn(" down ", script)
            self.assertNotIn(" prune", script)
        self.assertIn("::copy('.env.example','.env',$false)", setup)
        self.assertIn("config -q", setup)
        self.assertIn("build web", setup)
        self.assertIn("up -d --no-build web", start)
        self.assertIn("http://127.0.0.1:8765/", start)
        self.assertIn("stop web", stop)
