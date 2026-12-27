"""Check bundled Codex profiles and backup-first updates in an isolated home."""

import os
import shutil
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

import global_instructions_manager as manager


class SubagentTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"HOME": str(self.home)}))
        self.sources = Path(manager.__file__).resolve().parent / "agents"
        self.directory = self.home / ".codex/agents"

    def update(self, name="all", **options):
        return manager.manage_global_agents("update", subagents=name, **options)[
            "subagents"
        ]

    def test_bundled_profiles_match_names_models_and_reasoning_efforts(self):
        expected = {
            "tio-primary-output": ("gpt-6.3-astra", "low"),
            "tio-change-verification": ("gpt-6.3-astra", "low"),
            "tio-codebase-explorer": ("gpt-6-luna", "xhigh"),
            "tio-git-operations": ("gpt-6-luna", "xhigh"),
        }
        profiles = sorted(self.sources.glob("*.toml"))
        self.assertCountEqual(manager.SUBAGENTS, expected.keys())
        self.assertCountEqual([path.stem for path in profiles], expected.keys())
        for path in profiles:
            with self.subTest(path=path), path.open("rb") as stream:
                profile = tomllib.load(stream)
                self.assertEqual(profile["name"], path.stem)
                self.assertEqual(
                    (profile["model"], profile["model_reasoning_effort"]),
                    expected[path.stem],
                )
                self.assertTrue(profile["description"].strip())
                self.assertTrue(profile["developer_instructions"].strip())

    def test_invalid_source_stops_whole_batch_before_creating_codex_directory(self):
        checkout = self.home / "checkout"
        shutil.copytree(self.sources, checkout / "agents")
        source = checkout / "agents" / f"{manager.SUBAGENTS[-1]}.toml"
        with patch.object(manager, "__file__", str(checkout / "manager.py")):
            for body, error in (
                (b"\xff", "TOML"),
                (b"bad = [", "TOML"),
                (b'name = "other"', "name"),
                (f'name = "{source.stem}"'.encode(), "description"),
            ):
                with self.subTest(error=error):
                    source.write_bytes(body)
                    with self.assertRaisesRegex(manager.GlobalAgentsError, error):
                        self.update()
                    self.assertFalse(self.directory.parent.exists())

    def test_late_conflict_prevents_writes_and_adoption_is_scoped(self):
        self.directory.mkdir(parents=True)
        foreign = self.directory / "other.toml"
        foreign.write_bytes(b"unrelated")
        selected = self.directory / f"{manager.SUBAGENTS[-1]}.toml"
        selected.write_bytes(b"original")
        preview = self.update(dry_run=True)
        self.assertEqual(preview[-1]["conflict"]["requires"], "--adopt")
        with self.assertRaisesRegex(manager.GlobalAgentsError, "--adopt"):
            self.update()
        self.assertCountEqual(self.directory.iterdir(), [selected, foreign])
        (result,) = self.update(selected.stem, adopt=True)
        backup = Path(result["backup"])
        self.assertEqual(backup.read_bytes(), b"original")
        self.assertNotEqual(backup.suffix, ".toml")
        self.assertEqual(
            selected.read_bytes(), (self.sources / selected.name).read_bytes()
        )
        self.assertEqual(foreign.read_bytes(), b"unrelated")
        self.assertCountEqual(self.directory.glob("*.toml"), [selected, foreign])

    def test_local_edits_have_separate_backups_and_leave_global_state_intact(self):
        manager.manage_global_agents("update")
        instructions = self.directory.parent / "AGENTS.md"
        original = instructions.read_bytes()
        self.update()
        targets = sorted(self.directory.glob("*.toml"))
        for target in targets:
            target.write_text(target.name, encoding="utf-8")
        with self.assertRaisesRegex(manager.GlobalAgentsError, "--replace-local"):
            self.update(adopt=True)
        with patch.object(manager, "_backup_timestamp", return_value=123):
            preview = self.update(dry_run=True, replace_local=True)
            updated = self.update(replace_local=True)
        for plan, result in zip(preview, updated, strict=True):
            backup = Path(result["backup"])
            self.assertEqual(backup.name, plan["backup_name"])
            self.assertEqual(backup.read_text(), Path(result["target"]).name)
        self.assertEqual(instructions.read_bytes(), original)
        self.assertEqual(manager.manage_global_agents("show")["status"], "up_to_date")

    def test_template_update_preflights_backup_collision_and_keeps_chosen_path(self):
        self.update()
        checkout = self.home / "checkout"
        shutil.copytree(self.sources, checkout / "agents")
        self.enterContext(
            patch.object(manager, "__file__", str(checkout / "manager.py"))
        )
        first, last = manager.SUBAGENTS[0], manager.SUBAGENTS[-1]
        for name in (first, last):
            source = checkout / "agents" / f"{name}.toml"
            source.write_bytes(source.read_bytes() + b"\n# revision 2\n")
        with patch.object(manager, "_backup_timestamp", return_value=100):
            backup = self.directory / f".{last}.toml.100.bak"
            backup.write_bytes(b"previous")
            preview = self.update(dry_run=True)
            self.assertEqual(preview[-1]["conflict"]["kind"], "backup_collision")
            with self.assertRaisesRegex(manager.GlobalAgentsError, "拒绝覆盖"):
                self.update()
            self.assertEqual(backup.read_bytes(), b"previous")
            self.assertEqual(
                (self.directory / f"{first}.toml").read_bytes(),
                (self.sources / f"{first}.toml").read_bytes(),
            )
        with patch.object(manager, "_backup_timestamp", side_effect=[101, 102]):
            results = self.update()
        self.assertEqual(
            [item["plan_action"] for item in results],
            ["update", "unchanged", "unchanged", "update"],
        )
        self.assertEqual(Path(results[-1]["backup"]).name, f".{last}.toml.102.bak")
        self.assertEqual(
            (self.directory / source.name).read_bytes(), source.read_bytes()
        )

    def test_rejects_unsafe_paths_and_mixed_sources(self):
        with self.assertRaisesRegex(manager.GlobalAgentsError, "未知"):
            self.update("../outside")
        with self.assertRaisesRegex(manager.GlobalAgentsError, "--source"):
            self.update(raw_source="other.md")
        self.directory.parent.mkdir()
        self.directory.symlink_to(self.home)
        with self.assertRaisesRegex(manager.GlobalAgentsError, "符号链接"):
            self.update()
        self.assertFalse(list(self.home.glob("*.toml")))

    def test_failure_identifies_published_and_failed_profiles(self):
        publish = manager._publish_agents_update
        first, second, third, _ = manager.SUBAGENTS

        def fail_second(target, *args):
            if target.stem == second:
                raise manager.GlobalAgentsError("写入失败")
            return publish(target, *args)

        with (
            patch.object(manager, "_publish_agents_update", side_effect=fail_second),
            self.assertRaisesRegex(
                manager.GlobalAgentsError, f"{second}.*写入失败.*{first}"
            ),
        ):
            self.update()
        self.assertTrue((self.directory / f"{first}.toml").exists())
        self.assertFalse((self.directory / f"{second}.toml").exists())
        self.assertFalse((self.directory / f"{third}.toml").exists())
