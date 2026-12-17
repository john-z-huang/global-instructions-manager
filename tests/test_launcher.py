"""Exercise the checkout launcher and the standalone Python script."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = "global-instructions-manager"


class LauncherTests(unittest.TestCase):
    def test_launcher_and_script_share_the_same_template_and_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            home = root / "home"
            target = home / ".codex/AGENTS.md"
            (root / "python3").symlink_to(sys.executable)
            env = {"HOME": str(home), "PATH": f"{root}:/usr/bin:/bin"}

            def run(*command):
                result = subprocess.run(
                    command,
                    cwd=root,
                    check=False,
                    env=env,
                    text=True,
                    capture_output=True,
                    timeout=90,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return result.stdout

            launcher = ("/bin/bash", ROOT / CLI)
            preview = json.loads(run(*launcher, "--agents-update", "--dry-run"))
            self.assertEqual(preview["plan_action"], "create")
            self.assertFalse(target.parent.exists())

            script = (
                sys.executable,
                "-I",
                "-S",
                ROOT / "global_instructions_manager.py",
            )
            result = json.loads(run(*script, "install"))
            self.assertEqual(result["rendered_sha256"], preview["rendered_sha256"])
            template = ROOT / "codex-global.md"
            self.assertEqual(
                target.read_bytes(),
                template.read_bytes().replace(b"{{HOME}}", bytes(home)),
            )
            self.assertEqual(
                json.loads(run(*launcher, "--agents-show"))["status"], "up_to_date"
            )
            self.assertFalse(json.loads(run(*script, "update"))["changed"])
