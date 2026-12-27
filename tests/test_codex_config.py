"""Synthetic configuration only. No test reads the developer's Codex home."""

import json
import os
import re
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
        self.base = self.directory / "base.toml"
        self.memories = self.directory / "memories.toml"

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
            b"secret-comment", (self.directory / "mcp_servers.toml").read_bytes()
        )
        self.assertNotIn(b"secret", (self.directory / config.STATE).read_bytes())
        for path in self.directory.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.directory.stat().st_mode), 0o700)
        first = self.snapshot()
        for op in ("validate", "diff", "sync", "merge", "split"):
            self.assertFalse(config.manage_config(op)["changed"])
        self.assertEqual(first, self.snapshot())

    def test_all_template_tables_and_alternatives_have_exact_module_names(self):
        # 模板包含仅在注释中展示的备选表，不能只测试 tomllib 读出的活动键。
        raw = (ROOT / "tests" / "fixtures" / "config-groups.toml").read_bytes()
        keys = set(re.findall(r"(?m)^(?:# *)?\[\[?(\w+)[.\]]", raw.decode()))
        self.assertEqual(
            set(config.GROUPS), {"base.toml", *(f"{k}.toml" for k in keys)}
        )
        parts = config.split_document(raw)
        self.assertEqual(config.merge_document(raw, parts), raw)
        for key, value in tomllib.loads(raw.decode()).items():
            name = f"{key}.toml" if isinstance(value, dict) else "base.toml"
            self.assertIn(key, tomllib.loads(parts[name].decode()))
        for key in keys:
            with self.subTest(key=key):
                src = f"[{key}.example]\nvalue = true\n".encode()
                self.assertEqual(config.split_document(src)[f"{key}.toml"], src)

    def test_template_directory_is_outside_config_sync(self):
        config.manage_config("split")
        templates = self.directory / "config-templates"
        templates.mkdir()
        (templates / "base.toml").write_bytes(b'model = "reference"\n')
        policy = templates / "requirements.toml"
        policy.write_bytes(b'allowed_sandbox_modes = ["read-only"]\n')
        before = self.snapshot()
        for op in ("validate", "diff", "split", "merge", "sync"):
            with self.subTest(op=op):
                self.assertFalse(config.manage_config(op)["changed"])
                self.assertEqual(self.snapshot(), before)

    def test_inactive_modules_have_only_local_comments(self):
        original = b'model = "alpha"\napproval_policy = "never"\n'
        self.live.write_bytes(original)
        config.manage_config("split")
        self.assertEqual(self.base.read_bytes(), original)
        modules = {n: (self.directory / n).read_bytes() for n in config.GROUPS}
        for name, data in modules.items():
            if name != "base.toml":
                self.assertTrue(data.startswith(b"# "))
                self.assertRegex(data.decode(), "[\u4e00-\u9fff]")
                self.assertEqual(tomllib.loads(data.decode()), {})
        self.assertEqual(config.merge_document(original, modules), original)
        local = self.directory / "history.toml"
        note = "# 本地说明，保留。\n".encode()
        local.write_bytes(note)
        self.assertFalse(config.manage_config("sync")["changed"])
        self.assertEqual(local.read_bytes(), note)
        self.assertEqual(self.live.read_bytes(), original)
        active = b'[history]\npersistence = "none"\n'
        local.write_bytes(active)
        self.assertEqual(config.manage_config("merge")["to_live"], ["history.toml"])
        self.assertEqual(self.live.read_bytes(), original + active)
        local.write_bytes(note)
        self.assertEqual(config.manage_config("sync")["to_live"], ["history.toml"])
        self.assertEqual(local.read_bytes(), note)
        self.assertEqual(self.live.read_bytes(), original)
        self.live.write_bytes(original + active)
        self.assertEqual(config.manage_config("split")["to_modules"], ["history.toml"])
        self.assertEqual(local.read_bytes(), active)
        self.assertFalse(config.manage_config("diff")["files"])

    def test_granular_approval_policy_and_unset_groups(self):
        for raw in (
            b"[approval_policy.granular]\nrules = true\n",
            b"approval_policy = {granular = {rules = false}}\n",
            b"approval_policy.granular.rules = true\n",
        ):
            parts = config.split_document(raw)
            self.assertEqual(parts["approval_policy.toml"], raw)
            self.assertEqual(parts["base.toml"], b"")
            self.assertEqual(config.merge_document(raw, parts), raw)

    def make_v3(self):
        raw = (
            b'model = "alpha"\n[apps.demo]\nenabled = false\n'
            b"[sandbox_workspace_write]\nnetwork_access = false\n"
            b'[plugins."demo@local"]\nenabled = true\n'
            b'[shell_environment_policy]\ninherit = "core"\n'
            b'# keep\n[mcp_servers.demo]\ncommand = "tool"\n'
            b'[marketplaces.local]\nsource = "demo"\n[history]\npersistence = "none"\n'
        )
        self.live.write_bytes(raw)
        self.directory.mkdir()
        old = config._raw_parts(raw, version=3)
        self.assertEqual(len(old), 12)
        self.assertIn(b"[apps.demo]", old["plugins.toml"])
        self.assertIn(b"[sandbox_workspace_write]", old["permissions.toml"])
        self.assertIn(b"[history]", old["base.toml"])
        for name, data in old.items():
            (self.directory / name).write_bytes(data)
        state = {
            "version": 3,
            "modules": {n: config._digest(data) for n, data in old.items()},
        }
        (self.directory / config.STATE).write_text(json.dumps(state))
        return raw

    def test_v3_upgrade_splits_shared_modules_and_retires_old_mcp(self):
        original = self.make_v3()
        old = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        before = self.snapshot()
        plan = config.manage_config("split", dry_run=True)
        self.assertIn("config.d/mcp-servers.toml", plan["files"])
        self.assertEqual(self.snapshot(), before)
        result = config.manage_config("split")
        backup = self.codex / result["module_backup_name"]
        self.assertEqual({p.name: p.read_bytes() for p in backup.iterdir()}, old)
        self.assertFalse((self.directory / "mcp-servers.toml").exists())
        self.assertEqual(
            (self.directory / "mcp_servers.toml").read_bytes(), old["mcp-servers.toml"]
        )
        self.assertEqual(
            {p.name for p in self.directory.glob("*.toml")}, set(config.GROUPS)
        )
        self.assertEqual(self.live.read_bytes(), original)
        for k, v in tomllib.loads(original.decode()).items():
            name = f"{k}.toml" if isinstance(v, dict) else "base.toml"
            self.assertEqual(tomllib.loads((self.directory / name).read_text()), {k: v})
        self.assertEqual(
            tomllib.loads((self.directory / "permissions.toml").read_text()), {}
        )
        self.assertFalse(config.manage_config("sync")["changed"])

    def test_v3_pending_edits_and_unregistered_collision(self):
        original = self.make_v3()
        collision = self.directory / "mcp_servers.toml"
        collision.write_bytes(b"# already here\n")
        before = self.snapshot()
        with self.assertRaisesRegex(GlobalAgentsError, "未登记"):
            config.manage_config("sync")
        self.assertEqual(self.snapshot(), before)
        collision.unlink()
        shared = self.directory / "plugins.toml"
        shared.write_bytes(shared.read_bytes().replace(b"false", b"true"))
        self.assertEqual(config.manage_config("split")["conflicts"], ["plugins.toml"])
        self.live.write_bytes(original.replace(b'local"]', b'other"]'))
        before = self.snapshot()
        self.assertEqual(config.manage_config("sync")["conflicts"], ["plugins.toml"])
        self.assertEqual(before, self.snapshot())
        self.live.write_bytes(original.replace(b"alpha", b"beta"))
        self.assertEqual(config.manage_config("sync")["to_live"], ["apps.toml"])
        self.assertEqual(
            self.live.read_bytes(),
            original.replace(b"alpha", b"beta").replace(
                b"enabled = false", b"enabled = true"
            ),
        )
        self.assertFalse(config.manage_config("diff")["files"])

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

    def test_memories_are_independent_of_feature_flag_and_instructions(self):
        instructions = (
            'developer_instructions = """\n记忆正文使用简体中文。\n"""\n'.encode()
        )
        memories = (
            '# 记忆设置\n[memories]\nversion = "v2"\nuse_memories = true\n'.encode()
        )
        flag = b"[features]\nmemories = true\n"
        self.live.write_bytes(instructions + memories + flag)
        config.manage_config("split")
        self.assertEqual(self.base.read_bytes(), instructions)
        self.assertEqual(self.memories.read_bytes(), memories)
        self.assertEqual((self.directory / "features.toml").read_bytes(), flag)
        edited = memories + b"min_rollout_idle_hours = 12\n"
        self.memories.write_bytes(edited)
        incoming = instructions + b'model = "beta"\n'
        self.live.write_bytes(incoming + memories + flag)
        result = config.manage_config("sync")
        self.assertEqual(result["to_live"], ["memories.toml"])
        self.assertEqual(result["to_modules"], ["base.toml"])
        self.assertEqual(self.live.read_bytes(), incoming + edited + flag)
        self.assertFalse(config.manage_config("diff")["files"])
        self.base.write_bytes(incoming + memories)
        with self.assertRaisesRegex(GlobalAgentsError, "base.toml"):
            config.manage_config("sync")

    def legacy_config(self, version=2):
        # 按旧版真实布局准备测试数据，不依赖新拆分器分配 memories。
        base = b'model = "alpha"\n'
        memory = '# 中文注释\n[memories]\nversion = "v2"\n'.encode()
        tail = b'[history]\npersistence = "none"\n'
        features = b"[features]\nmemories = true\n"
        self.live.write_bytes(base + features + memory + tail)
        self.directory.mkdir()
        parts = dict.fromkeys(
            (
                "base.toml",
                "features.toml",
                "agents.toml",
                "permissions.toml",
                "plugins.toml",
                "skills.toml",
                "projects.toml",
                "mcp-servers.toml",
            ),
            b"",
        )
        parts["base.toml"] = base + memory + tail
        parts["features.toml"] = features
        for name, data in parts.items():
            (self.directory / name).write_bytes(data)
        record = {
            "version": version,
            "modules": {name: config._digest(data) for name, data in parts.items()},
        }
        (self.directory / config.STATE).write_text(json.dumps(record), encoding="utf-8")
        return memory

    def test_upgrade_preserves_v2_and_backs_up_eight_modules(self):
        memory = self.legacy_config()
        live = self.live.read_bytes()
        old = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        before = self.snapshot()
        plan = config.manage_config("diff")
        self.assertEqual(
            set(plan["to_modules"]), config.GROUPS.keys() - {"features.toml"}
        )
        self.assertFalse(plan["to_live"])
        self.assertEqual(before, self.snapshot())
        result = config.manage_config("sync")
        self.assertEqual(self.live.read_bytes(), live)
        self.assertEqual((self.codex / result["backup_name"]).read_bytes(), live)
        backup = self.codex / result["module_backup_name"]
        self.assertEqual({p.name: p.read_bytes() for p in backup.iterdir()}, old)
        self.assertEqual(self.memories.read_bytes(), memory)
        self.assertEqual(self.base.read_bytes(), b'model = "alpha"\n')
        self.assertEqual(
            (self.directory / "history.toml").read_bytes(),
            b'[history]\npersistence = "none"\n',
        )
        self.assertFalse(config.manage_config("sync")["changed"])
        self.memories.unlink()
        with self.assertRaisesRegex(GlobalAgentsError, "缺少 memories.toml"):
            config.manage_config("sync")

    def test_legacy_base_conflict_is_resolved_before_splitting(self):
        memory = self.legacy_config(version=1)
        edited = memory + b"use_memories = false\n"
        self.base.write_bytes(self.base.read_bytes().replace(memory, edited))
        self.assertEqual(config.manage_config("split")["conflicts"], ["base.toml"])
        original = self.live.read_bytes()
        self.live.write_bytes(original.replace(b"alpha", b"beta"))
        before = self.snapshot()
        self.assertEqual(config.manage_config("sync")["conflicts"], ["base.toml"])
        self.assertEqual(before, self.snapshot())
        result = config.manage_config("sync", prefer="modules")
        self.assertEqual(set(result["to_live"]), {"base.toml", "memories.toml"})
        self.assertEqual(self.live.read_bytes(), original.replace(memory, edited))
        self.assertEqual(self.memories.read_bytes(), edited)
        self.assertFalse(config.manage_config("diff")["files"])

    def test_upgrade_all_sections_with_nested_tables_and_independent_edits(self):
        memory = self.legacy_config()
        desktop = (
            "# 桌面偏好\n[desktop.open-in-target-preferences.perPath]\n"
            '"~/project" = "editor"\n'
        ).encode()
        tui = b'# UI\n[tui]\ntheme = "blue"\n[tui.keymap.chat]\ncopy = "ctrl+c"\n'
        notice = b'[notice]\nhide_warning = true\n[notice.model_migrations]\na = "b"\n'
        # 旧模块一侧新增三组设置。升级应按模块字段归属回填，保留注释与主目录展开。
        self.base.write_bytes(self.base.read_bytes() + desktop + tui + notice)
        result = config.manage_config("sync")
        self.assertEqual(
            set(result["to_live"]), {"desktop.toml", "tui.toml", "notice.toml"}
        )
        self.assertEqual(self.memories.read_bytes(), memory)
        self.assertEqual((self.directory / "desktop.toml").read_bytes(), desktop)
        self.assertEqual((self.directory / "tui.toml").read_bytes(), tui)
        self.assertEqual((self.directory / "notice.toml").read_bytes(), notice)
        self.assertEqual(set(tomllib.loads(self.base.read_text())), {"model"})
        self.assertIn(str(self.home / "project"), self.live.read_text())
        self.assertFalse(config.manage_config("diff")["files"])

        # 应用侧改终端，文件侧改提示，二者可独立同步。
        self.live.write_bytes(self.live.read_bytes().replace(b"blue", b"green"))
        (self.directory / "notice.toml").write_bytes(notice.replace(b"true", b"false"))
        result = config.manage_config("sync")
        self.assertEqual(result["to_live"], ["notice.toml"])
        self.assertEqual(result["to_modules"], ["tui.toml"])
        self.assertFalse(config.manage_config("diff")["files"])

        self.live.write_bytes(self.live.read_bytes().replace(b"green", b"red"))
        (self.directory / "tui.toml").write_bytes(tui)
        before = self.snapshot()
        self.assertEqual(config.manage_config("sync")["conflicts"], ["tui.toml"])
        self.assertEqual(before, self.snapshot())

    def test_dotted_keys_and_quoted_tables_keep_their_top_level_owner(self):
        raw = (
            b'notice.hide_warning = true\n"desktop".mode = "compact"\n'
            b'["tui".effects]\nenabled = false\n'
            b"[features]\nmemories = true\n[profiles.tui]\nvalue = 1\n"
        )
        parts = config.split_document(raw)
        self.assertEqual(parts["notice.toml"], b"notice.hide_warning = true\n")
        self.assertEqual(parts["desktop.toml"], b'"desktop".mode = "compact"\n')
        self.assertEqual(parts["tui.toml"], b'["tui".effects]\nenabled = false\n')
        self.assertEqual(parts["profiles.toml"], b"[profiles.tui]\nvalue = 1\n")
        self.assertEqual(config.merge_document(raw, parts), raw)

    def test_upgrade_accepts_live_memory_edits_and_protects_untracked_file(self):
        memory = self.legacy_config()
        edited = memory + b"generate_memories = false\n"
        self.live.write_bytes(self.live.read_bytes().replace(memory, edited))
        before = self.snapshot()
        preview = config.manage_config("merge", dry_run=True)
        self.assertTrue(preview["ok"])
        self.assertEqual(preview["to_live"], ["memories.toml"])
        self.assertEqual(self.snapshot(), before)
        self.memories.write_bytes(b"memories.version = 'v1'\n")
        before = self.snapshot()
        for operation in ("merge", "sync"):
            with self.assertRaisesRegex(GlobalAgentsError, "未登记 memories.toml"):
                config.manage_config(operation)
        self.assertEqual(before, self.snapshot())
        self.memories.unlink()
        self.assertTrue(config.manage_config("split")["ok"])
        self.assertEqual(self.memories.read_bytes(), edited)
        self.assertFalse(config.manage_config("diff")["files"])

    def test_interrupted_upgrade_never_treats_extraction_as_deletion(self):
        memory = self.legacy_config()
        original = self.live.read_bytes()
        publish = config._publish_file

        def interrupt(parent, target, *args, **kwargs):
            if target == self.base:
                raise OSError("interrupted")
            publish(parent, target, *args, **kwargs)

        with (
            patch.object(config, "_publish_file", side_effect=interrupt),
            self.assertRaises(GlobalAgentsError),
        ):
            config.manage_config("sync")
        self.assertEqual(self.memories.read_bytes(), memory)
        self.assertIn(memory, self.base.read_bytes())
        with self.assertRaisesRegex(GlobalAgentsError, "未登记"):
            config.manage_config("sync")
        self.assertEqual(self.live.read_bytes(), original)

    def test_documented_memories_example_only_enables_existing_v2_settings(self):
        sample = (ROOT / "docs" / "memories.toml").read_bytes()
        self.assertEqual(config.split_document(sample)["memories.toml"], sample)
        self.assertEqual(
            tomllib.loads(sample.decode()),
            {
                "memories": {
                    "version": "v2",
                    "generate_memories": True,
                    "use_memories": True,
                    "dedicated_tools": True,
                }
            },
        )

    def test_conflicts_both_directions_and_explicit_resolution(self):
        config.manage_config("split")
        self.agents.write_bytes(b"[agents]\nmax_depth=3\n")
        before = self.snapshot()
        self.assertFalse(config.manage_config("split")["ok"])
        self.assertEqual(self.snapshot(), before)
        self.live.write_bytes(EXAMPLE.replace(b"max_depth = 1", b"max_depth = 2"))
        before = self.snapshot()
        for op in ("split", "sync", "diff", "validate"):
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

    def test_merge_overwrites_live_only_base_change_after_backup(self):
        config.manage_config("split")
        edited = EXAMPLE.replace(b"alpha", b"beta")
        self.live.write_bytes(edited)
        before = self.snapshot()
        preview = config.manage_config("merge", dry_run=True)
        self.assertTrue(preview["ok"])
        self.assertFalse(preview["changed"])
        self.assertEqual(preview["conflicts"], [])
        self.assertEqual(preview["to_live"], ["base.toml"])
        self.assertEqual(preview["to_modules"], [])
        self.assertEqual(preview["files"], ["config.toml"])
        self.assertEqual(self.snapshot(), before)

        result = config.manage_config("merge")
        self.assertTrue(result["changed"])
        self.assertEqual(result["to_live"], preview["to_live"])
        self.assertEqual((self.codex / result["backup_name"]).read_bytes(), edited)
        self.assertEqual(self.live.read_bytes(), EXAMPLE)
        after = self.snapshot()
        self.assertFalse(config.manage_config("merge")["changed"])
        self.assertEqual(self.snapshot(), after)

    def test_merge_uses_modules_for_two_sided_edits_and_live_only_tables(self):
        self.live.write_bytes(b'model = "original"\n[agents]\nmax_depth = 1\n')
        config.manage_config("split")
        self.base.write_bytes(b'model = "module"\n')
        self.agents.write_bytes(b"[agents]\nmax_depth = 3\n")
        edited = (
            b'model = "app"\n[agents]\nmax_depth = 2\n[history]\npersistence = "none"\n'
        )
        self.live.write_bytes(edited)
        self.assertEqual(
            config.manage_config("sync")["conflicts"], ["base.toml", "agents.toml"]
        )
        result = config.manage_config("merge")
        self.assertTrue(result["ok"])
        self.assertEqual(result["conflicts"], [])
        self.assertEqual(
            result["to_live"], ["base.toml", "agents.toml", "history.toml"]
        )
        self.assertEqual(result["to_modules"], [])
        self.assertEqual(
            self.live.read_bytes(), b'model = "module"\n[agents]\nmax_depth = 3\n'
        )
        self.assertEqual((self.codex / result["backup_name"]).read_bytes(), edited)
        self.assertFalse(config.manage_config("diff")["files"])
        self.assertFalse(config.manage_config("sync")["changed"])

    def test_split_accepts_app_changes(self):
        config.manage_config("split")
        self.live.write_bytes(EXAMPLE.replace(b"alpha", b"beta"))
        config.manage_config("split")
        self.assertIn(b"beta", self.base.read_bytes())

    def test_merge_keeps_trailing_comments_with_their_module(self):
        for newline in (b"\n", b"\r\n"):
            live = newline.join(
                (b'model = "app"', b"# heading", b"[features]", b"memories = true", b"")
            )
            parts = config.split_document(live)
            base = newline.join((b'model = "module"', b"# first", b"# last"))
            for count in (0, 1, 2):
                with self.subTest(newline=newline, count=count):
                    parts["base.toml"] = base + newline * count
                    merged = config.merge_document(live, parts)
                    self.assertEqual(
                        merged, base + newline * 2 + parts["features.toml"]
                    )
                    split = config.split_document(merged)
                    self.assertEqual(split["features.toml"], parts["features.toml"])
                    self.assertEqual(config.merge_document(merged, split), merged)

    def test_merge_does_not_treat_multiline_string_as_trailing_comment(self):
        live = b'title = """first\n# last"""\n[agents]\nmax_depth = 1\n'
        self.assertEqual(config.merge_document(live, config.split_document(live)), live)

    def test_merge_separator_stays_in_live_and_sync_still_detects_edits(self):
        tail = b"# features\n[features]\nmemories = true\n"
        self.live.write_bytes(b'model = "old"\n' + tail)
        config.manage_config("split")
        module = b'model = "new"\n# keep this with base'
        self.base.write_bytes(module)
        result = config.manage_config("merge")
        self.assertEqual(result["to_modules"], [])
        self.assertEqual(self.base.read_bytes(), module)
        self.assertEqual(self.live.read_bytes(), module + b"\n\n" + tail)
        after = self.snapshot()
        for operation in ("merge", "split", "sync", "diff", "validate"):
            plan = config.manage_config(operation)
            self.assertTrue(plan["ok"])
            self.assertFalse(plan["files"])
        self.assertEqual(self.snapshot(), after)

        # 分隔空行不应把后续的单侧变动变成双向冲突。
        self.base.write_bytes(module + b" updated")
        self.assertEqual(config.manage_config("sync")["to_live"], ["base.toml"])
        self.live.write_bytes(self.live.read_bytes().replace(b"new", b"app"))
        self.assertEqual(config.manage_config("sync")["to_modules"], ["base.toml"])
        self.assertIn(b"app", self.base.read_bytes())

    def test_sync_preserves_intentional_final_newline_changes(self):
        self.live.write_bytes(b'model = "demo"\n')
        config.manage_config("split")
        self.base.write_bytes(b'model = "demo"')
        self.assertEqual(config.manage_config("sync")["to_live"], ["base.toml"])
        self.assertEqual(self.live.read_bytes(), self.base.read_bytes())
        self.live.write_bytes(b'model = "demo"\n')
        self.assertEqual(config.manage_config("sync")["to_modules"], ["base.toml"])
        self.assertEqual(self.base.read_bytes(), self.live.read_bytes())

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
            b"[tools.unrecognized]\ncustom = 123 # leave alone\n"
        )
        parts = config.split_document(data)
        self.assertEqual(config.merge_document(data, parts), data)
        self.assertNotIn(b"my.root", parts["base.toml"])
        self.assertIn(b"my.root", parts["projects.toml"])
        self.assertIn(b"tool", parts["mcp_servers.toml"])
        self.assertIn(b"leave alone", parts["tools.toml"])

    def test_unknown_groups_never_become_filenames_or_base_settings(self):
        for raw in (
            b"[unrecognized]\ncustom = 1\n",
            b'"../escape".item = 1\n',
            b"other = {key = 1}\n",
        ):
            self.live.write_bytes(raw)
            before = self.snapshot()
            with self.assertRaisesRegex(GlobalAgentsError, "未登记的顶层分组"):
                config.manage_config("split")
            self.assertEqual(self.snapshot(), before)
        self.assertEqual(
            config.split_document(b"future = 1\n")["base.toml"], b"future = 1\n"
        )

    def test_restore_rebuilds_inactive_module_even_when_old_file_is_invalid(self):
        result = config.manage_config("split")
        history = self.directory / "history.toml"
        history.write_bytes(b"invalid = !\n")
        with self.assertRaises(GlobalAgentsError):
            config.manage_config("sync")
        restored = config.manage_config("restore", backup_name=result["backup_name"])
        self.assertEqual(
            (self.codex / restored["module_backup_name"] / history.name).read_bytes(),
            b"invalid = !\n",
        )
        self.assertEqual(tomllib.loads(history.read_text()), {})
        self.assertFalse(config.manage_config("diff")["files"])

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
