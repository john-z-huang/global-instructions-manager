"""Synthetic configuration only. No test reads the developer's Codex home."""

import json
import os
import stat
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

import codex_config as config
import global_instructions_manager as manager
from global_instructions_manager import GlobalAgentsError

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = b'''# Original
model = "alpha" # keep me
features.first = true
title = """
[projects.fake]
[[skills.config]]
"""
# skill 1
[[skills.config]]
name = "demo"
enabled = false

# a quoted name, comments and multiline array
[mcp_servers."my.service"]
args = [
    "tool",
    "[features]",
]
token = "secret-fixture" # secret-comment
[agents]
max_depth = 1
[[skills.config]]
path = "/private/example"
enabled = true
[features.other]
enabled = true
[projects."/example.with dots"]
trust_level = "trusted"'''


class ConfigTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.enterContext(patch.dict(os.environ, {"HOME": str(self.home)}))
        self.codex = self.home / ".codex"
        self.codex.mkdir()
        self.live = self.codex / "config.toml"
        self.live.write_bytes(EXAMPLE)
        self.directory = self.codex / "config.d"
        self.agents = self.directory / "agents.toml"
        self.skills = self.directory / "skills.toml"

    def snapshot(self):
        return {
            p.relative_to(self.home): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in self.home.rglob("*")
            if p.is_file()
        }

    def test_preview_split_repeat_and_round_trip(self):
        before = self.snapshot()
        for op in ("split", "sync", "backup", "diff", "validate"):
            preview = config.manage_config(op, dry_run=True)
            self.assertFalse(preview["changed"])
            self.assertNotIn("secret", json.dumps(preview))
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.directory.exists())
        result = config.manage_config("split")
        self.assertEqual((self.codex / result["backup_name"]).read_bytes(), EXAMPLE)
        self.assertEqual(self.live.read_bytes(), EXAMPLE)
        self.assertEqual(set(result["to_modules"]), set(config.GROUPS))
        self.assertEqual(self.skills.read_bytes().count(b"[[skills.config]]"), 2)
        self.assertTrue(self.skills.read_bytes().startswith(b"# skill 1"))
        self.assertIn(
            b"secret-comment", (self.directory / "mcp-servers.toml").read_bytes()
        )
        self.assertNotIn(b"secret", (self.directory / config.STATE).read_bytes())
        for path in self.directory.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.directory.stat().st_mode), 0o700)
        first = self.snapshot()
        for op in ("validate", "diff", "sync", "merge", "split"):
            self.assertFalse(config.manage_config(op)["changed"])
        self.assertEqual(first, self.snapshot())

    def test_live_writeback_and_module_edit_can_coexist(self):
        config.manage_config("split")
        incoming = EXAMPLE.replace(b"# skill 1", b"# changed in app").replace(
            b'"/example.with dots"', b'"/other"'
        )
        self.live.write_bytes(incoming)
        self.agents.write_bytes(b"# only in module\n[agents]\nmax_depth = 2\n")
        before = self.snapshot()
        diff = config.manage_config("diff")
        self.assertEqual(diff["to_live"], ["agents.toml"])
        self.assertEqual(set(diff["to_modules"]), {"skills.toml", "projects.toml"})
        self.assertEqual(before, self.snapshot())
        result = config.manage_config("sync")
        self.assertEqual((self.codex / result["backup_name"]).read_bytes(), incoming)
        self.assertIn(b"# changed in app", self.skills.read_bytes())
        expected = incoming.replace(
            b"[agents]\nmax_depth = 1\n", self.agents.read_bytes()
        )
        self.assertEqual(self.live.read_bytes(), expected)
        self.assertFalse(config.manage_config("sync")["changed"])

    def test_conflicts_both_directions_and_explicit_resolution(self):
        config.manage_config("split")
        self.agents.write_bytes(b"[agents]\nmax_depth=3\n")
        before = self.snapshot()
        self.assertFalse(config.manage_config("split")["ok"])
        self.assertEqual(self.snapshot(), before)
        self.live.write_bytes(EXAMPLE.replace(b"max_depth = 1", b"max_depth = 2"))
        before = self.snapshot()
        for op in ("split", "merge", "sync", "diff", "validate"):
            self.assertEqual(config.manage_config(op)["conflicts"], ["agents.toml"])
        self.assertEqual(before, self.snapshot())
        result = config.manage_config("sync", prefer="live")
        self.assertTrue(result["ok"])
        self.assertIn(b"max_depth = 2", self.agents.read_bytes())
        self.assertTrue(list(self.directory.glob(".agents.toml.*.bak")))
        self.agents.write_bytes(b"[agents]\nmax_depth=4\n")
        self.live.write_bytes(EXAMPLE)
        config.manage_config("sync", prefer="modules")
        self.assertIn(b"max_depth=4", self.live.read_bytes())

    def test_merge_is_not_allowed_to_discard_app_changes(self):
        config.manage_config("split")
        self.live.write_bytes(EXAMPLE.replace(b"alpha", b"beta"))
        before = self.snapshot()
        self.assertFalse(config.manage_config("merge")["ok"])
        self.assertEqual(self.snapshot(), before)
        config.manage_config("split")
        self.assertIn(b"beta", (self.directory / "base.toml").read_bytes())

    def test_comment_only_changes_and_crlf_roundtrip(self):
        raw = EXAMPLE.replace(b"\n", b"\r\n")
        self.live.write_bytes(raw)
        config.manage_config("split")
        self.skills.write_bytes(
            self.skills.read_bytes().replace(b"# skill 1", b"# updated")
        )
        config.manage_config("merge")
        self.assertEqual(
            self.live.read_bytes(), raw.replace(b"# skill 1", b"# updated")
        )

    def test_add_and_clear_module(self):
        self.live.write_bytes(b'model = "alpha"')
        config.manage_config("split")
        self.skills.write_bytes(b'[[skills.config]]\nname="only"\nenabled=false\n')
        config.manage_config("merge")
        self.assertEqual(
            tomllib.loads(self.live.read_text())["skills"]["config"][0]["name"], "only"
        )
        self.skills.write_bytes(b"")
        config.manage_config("sync")
        self.assertNotIn("skills", tomllib.loads(self.live.read_text()))
        self.assertFalse(config.manage_config("diff")["files"])

    def test_restore_and_backup_validate_private_paths(self):
        backup = config.manage_config("backup")["backup_name"]
        self.assertFalse(self.directory.exists())
        self.live.write_bytes(b"# later\nmodel='new'\n")
        before = self.snapshot()
        config.manage_config("restore", backup_name=backup, dry_run=True)
        for name in (
            "../config.toml",
            "config.toml.bak.1/../../private",
            "config.toml",
        ):
            with self.assertRaises(GlobalAgentsError):
                config.manage_config("restore", backup_name=name)
        self.assertEqual(before, self.snapshot())
        result = config.manage_config("restore", backup_name=backup)
        self.assertEqual(self.live.read_bytes(), EXAMPLE)
        self.assertEqual(
            (self.codex / result["backup_name"]).read_bytes(), b"# later\nmodel='new'\n"
        )
        self.assertFalse(config.manage_config("diff")["files"])
        self.live.unlink()
        config.manage_config("restore", backup_name=backup)
        self.assertEqual(self.live.read_bytes(), EXAMPLE)

    def test_invalid_wrong_group_missing_and_untracked(self):
        config.manage_config("split")
        for invalid in (b"secret-invalid=@", b"[mcp_servers.private]\n", b"\xff"):
            self.agents.write_bytes(invalid)
            before = self.snapshot()
            with self.assertRaises(GlobalAgentsError) as ctx:
                config.manage_config("sync")
            self.assertNotIn("secret", str(ctx.exception))
            self.assertEqual(before, self.snapshot())
        self.agents.unlink()
        with self.assertRaises(GlobalAgentsError):
            config.manage_config("sync")
        self.agents.symlink_to(self.live)
        with self.assertRaises(GlobalAgentsError):
            config.manage_config("sync")
        self.assertEqual(self.live.read_bytes(), EXAMPLE)

    def test_foreign_directory_or_damaged_baseline_is_not_adopted(self):
        self.directory.mkdir()
        self.agents.write_bytes(b"[agents]\nmax_depth=100\n")
        with self.assertRaises(GlobalAgentsError):
            config.manage_config("split")
        (self.directory / config.STATE).write_bytes(b"{}")
        with self.assertRaises(GlobalAgentsError):
            config.manage_config("sync")
        (self.directory / "extra.toml").write_bytes(b"")
        with self.assertRaises(GlobalAgentsError):
            config.manage_config("merge")
        self.assertEqual(self.live.read_bytes(), EXAMPLE)

    def test_backup_failure_and_external_write(self):
        config.manage_config("split")
        self.agents.write_bytes(b"[agents]\nmax_depth=2\n")
        with (
            patch.object(config, "_backup", side_effect=OSError("secret")),
            self.assertRaises(GlobalAgentsError),
        ):
            config.manage_config("merge")
        self.assertEqual(self.live.read_bytes(), EXAMPLE)
        original = config._backup

        def mutate(path, data):
            original(path, data)
            self.live.write_bytes(b"# changed by another app\n")

        with (
            patch.object(config, "_backup", side_effect=mutate),
            self.assertRaises(GlobalAgentsError),
        ):
            config.manage_config("sync")
        self.assertEqual(self.live.read_bytes(), b"# changed by another app\n")

    def test_writer_cannot_replace_live_edits_made_during_staging(self):
        config.manage_config("split")
        self.agents.write_bytes(b"[agents]\nmax_depth=2\n")
        baseline = (self.directory / config.STATE).read_bytes()
        read = manager._read_regular

        def edit_while_staging(path, *, label):
            if path.name.startswith(".config.toml.stage-"):
                self.live.write_bytes(b"# external change\n")
            return read(path, label=label)

        with (
            patch.object(manager, "_read_regular", side_effect=edit_while_staging),
            self.assertRaisesRegex(GlobalAgentsError, "暂存期间"),
        ):
            config.manage_config("sync")
        self.assertEqual(self.live.read_bytes(), b"# external change\n")
        self.assertEqual((self.directory / config.STATE).read_bytes(), baseline)
        self.assertFalse(list(self.codex.glob("*.stage-*")))

    def test_interrupted_publication_leaves_old_baseline_and_can_resume(self):
        config.manage_config("split")
        baseline = self.directory / config.STATE
        old = baseline.read_bytes()
        self.agents.write_bytes(b"[agents]\nmax_depth=2\n")
        self.live.write_bytes(EXAMPLE.replace(b"# skill 1", b"# update"))
        publish = config._publish_file

        def interrupt(parent, target, *args, **kwargs):
            if target == self.live:
                raise OSError("interrupted")
            publish(parent, target, *args, **kwargs)

        with (
            patch.object(config, "_publish_file", side_effect=interrupt),
            self.assertRaises(GlobalAgentsError),
        ):
            config.manage_config("sync")
        self.assertEqual(baseline.read_bytes(), old)
        self.assertIn(b"# update", self.skills.read_bytes())
        self.assertIn(b"max_depth = 1", self.live.read_bytes())
        self.assertTrue(config.manage_config("sync")["ok"])
        self.assertIn(b"max_depth=2", self.live.read_bytes())
        self.assertIn(b"# update", self.live.read_bytes())
        self.assertFalse(config.manage_config("diff")["files"])

    def test_no_overwrite_of_existing_backup_or_linked_directory(self):
        collision = self.codex / "config.toml.bak.123"
        collision.write_bytes(b"previous")
        with (
            patch.object(config, "_stamp", return_value="123"),
            self.assertRaises(GlobalAgentsError),
        ):
            config.manage_config("split")
        self.assertEqual(collision.read_bytes(), b"previous")
        self.assertFalse(self.directory.exists())
        self.directory.symlink_to(self.home)
        with self.assertRaises(GlobalAgentsError):
            config.manage_config("sync")
        self.assertEqual(self.live.read_bytes(), EXAMPLE)

    def test_project_and_mcp_dotted_keys_are_local_and_round_trip(self):
        data = (
            b'projects."/my.root".trust_level="trusted"\n'
            b'"mcp_servers".local.command = "tool"\n'
            b'# comment\nmodel = "test"\n'
            b'[plugins."fake"]\nenabled = false\n'
            b'["permissions".demo]\nflags = [1,2]\n'
            b"[unrecognized]\ncustom = 123 # leave alone\n"
        )
        parts = config.split_document(data)
        self.assertEqual(config.merge_document(data, parts), data)
        self.assertNotIn(b"my.root", parts["base.toml"])
        self.assertIn(b"my.root", parts["projects.toml"])
        self.assertIn(b"tool", parts["mcp-servers.toml"])
        self.assertIn(b"leave alone", parts["base.toml"])

    def test_private_values_never_reach_cli_output(self):
        (self.home / "python3").symlink_to(sys.executable)
        env = {"HOME": str(self.home), "PATH": f"{self.home}:/usr/bin:/bin"}
        for shell, filename in (
            (os.getenv("BASH_MODERN", "bash"), "global-instructions-manager"),
            (
                os.getenv("BASH32", "/bin/bash"),
                "global-instructions-manager_compatible",
            ),
        ):
            result = subprocess.run(
                [shell, ROOT / filename, "config", "sync"],
                check=False,
                env=env,
                cwd=self.home,
                capture_output=True,
                timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stdout)["ok"])
            for text in (b"secret", b"example.with dots", b"private/example"):
                self.assertNotIn(text, result.stdout + result.stderr)
        self.skills.write_bytes(b"private-token=!\n")
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-S",
                ROOT / "global_instructions_manager.py",
                "config",
                "sync",
            ],
            check=False,
            env=env,
            cwd=self.home,
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads(result.stderr)["ok"])
        self.assertNotIn(b"private-token", result.stderr)
