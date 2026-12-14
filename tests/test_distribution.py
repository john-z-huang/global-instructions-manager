"""Exercise the checkout launcher and a wheel rebuilt from the sdist."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = "global-instructions-manager"


class DistributionTests(unittest.TestCase):
    def test_checkout_and_installed_tool_share_the_same_template_and_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            home = root / "home"
            target = home / ".codex/AGENTS.md"
            env = {
                **os.environ,
                "HOME": str(home),
                "UV_PYTHON_INSTALL_DIR": str(Path(sys.base_prefix).parent),
            }
            env.pop("PYTHONPATH", None)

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

            # uv build builds the wheel from the sdist by default. Use only dev dependencies.
            run(
                "uv",
                "build",
                ROOT,
                "--out-dir",
                root / "dist",
                "--offline",
                "--no-build-isolation",
                "--python",
                sys.executable,
            )
            wheel = next((root / "dist").glob("*.whl"))
            venv = root / "venv"
            run(sys.executable, "-m", "venv", "--without-pip", venv)
            run(
                "uv",
                "pip",
                "install",
                "--offline",
                "--python",
                venv / "bin/python",
                wheel,
            )
            installed = venv / "bin" / CLI
            result = json.loads(run(installed, "install"))
            self.assertEqual(result["rendered_sha256"], preview["rendered_sha256"])
            template = ROOT / "src/global_instructions_manager/codex-global.md"
            self.assertEqual(
                target.read_bytes(),
                template.read_bytes().replace(b"{{HOME}}", bytes(home)),
            )
            self.assertEqual(
                json.loads(run(*launcher, "--agents-show"))["status"], "up_to_date"
            )
            self.assertFalse(json.loads(run(installed, "update"))["changed"])
