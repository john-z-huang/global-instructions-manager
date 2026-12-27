"""Exercise the checkout launcher and the standalone Python script."""

import json
import os
import shutil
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

    def test_subagent_preview_and_sync_are_separate_from_global_instructions(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary).resolve()
            (home / "python3").symlink_to(sys.executable)
            env = {"HOME": str(home), "PATH": f"{home}:/usr/bin:/bin"}

            def run(*args):
                result = subprocess.run(
                    [os.getenv("BASH_MODERN", "bash"), ROOT / CLI, *args],
                    check=False,
                    cwd=home,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)["subagents"]

            preview = run("update", "--subagents", "--dry-run")
            self.assertEqual(len(preview), 4)
            self.assertTrue(all(item["plan_action"] == "create" for item in preview))
            self.assertFalse((home / ".codex").exists())
            explorer = "tio-codebase-explorer"
            (selected,) = run("update", "--subagents", explorer)
            target = home / ".codex/agents" / f"{explorer}.toml"
            self.assertEqual(Path(selected["target"]), target)
            self.assertEqual(list(target.parent.glob("*.toml")), [target])
            self.assertEqual(
                target.read_bytes(), (ROOT / "agents" / target.name).read_bytes()
            )
            installed = run("install", "--subagents")
            self.assertEqual(len(installed), 4)
            self.assertEqual(sum(item["changed"] for item in installed), 3)
            for item in installed:
                target = Path(item["target"])
                self.assertEqual(target.parent, home / ".codex/agents")
                self.assertEqual(
                    target.read_bytes(), (ROOT / item["source"]).read_bytes()
                )
            status = run("show", "--subagents", "tio-change-verification")
            self.assertEqual(len(status), 1)
            self.assertEqual(status[0]["status"], "up_to_date")
            self.assertNotIn("diff", status[0])
            self.assertTrue(
                all(not item["changed"] for item in run("update", "--subagents"))
            )
            self.assertFalse((home / ".codex/AGENTS.md").exists())

    def test_bash_entry_points_preserve_arguments_and_exit_status(self):
        with tempfile.TemporaryDirectory(prefix="manager test ") as temporary:
            # 启动器用 cd -P 取得物理路径，包括 macOS 的 /var 别名。
            root = Path(temporary).resolve()
            python = root / "python3"
            python.write_text(
                '#!/bin/sh\nprintf "%s\\0" "$@"\nexit 27\n', encoding="utf-8"
            )
            python.chmod(0o755)
            env = {"PATH": f"{root}:/usr/bin:/bin", "CDPATH": str(root)}
            # 目录末尾换行不能被命令替换剥掉，也不能误用同名相邻目录。
            checkout = root / "checkout with spaces\n"
            checkout.mkdir()
            for script in (CLI, CLI + "_compatible"):
                shutil.copy2(ROOT / script, checkout / script)
            aliases = [
                ([], ["--help"]),
                (["--agents-update"], ["update"]),
                (["--agents-show"], ["show"]),
                (["--agents-install"], ["install"]),
                (["update", "--subagents"], ["update", "--subagents"]),
                (["--agents-show-extra"], ["--agents-show-extra"]),
                (["--agents-*"], ["--agents-*"]),
                (["--agents-unknown"], ["--agents-unknown"]),
            ]
            for shell, suffix in (
                (os.getenv("BASH_MODERN", "bash"), ""),
                (os.getenv("BASH32", "/bin/bash"), "_compatible"),
                (os.getenv("BASH32", "/bin/bash"), ""),
            ):
                for raw, expected in aliases:
                    with self.subTest(shell=shell, suffix=suffix, raw=raw):
                        options = ["--source", "a b/*\nc", ""] if raw else []
                        result = subprocess.run(
                            [shell, checkout / (CLI + suffix), *raw, *options],
                            check=False,
                            cwd=root,
                            env=env,
                            capture_output=True,
                            timeout=10,
                        )
                        self.assertEqual(result.returncode, 27, result.stderr)
                        self.assertEqual(result.stderr, b"")
                        self.assertEqual(
                            result.stdout.decode().split("\0"),
                            [
                                "-I",
                                "-B",
                                "-S",
                                str(checkout / "global_instructions_manager.py"),
                                *expected,
                                *options,
                                "",
                            ],
                        )
