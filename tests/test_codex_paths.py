"""Use synthetic homes and configuration data only."""

import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import codex_config as config
from codex_paths import home_paths
from global_instructions_manager import GlobalAgentsError


class HomePathTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.home = Path(directory).resolve() / "样例 User"
        self.enterContext(patch.dict(os.environ, {"HOME": str(self.home)}))
        self.codex = self.home / ".codex"
        self.codex.mkdir(parents=True)
        self.live = self.codex / "config.toml"
        self.modules = self.codex / "config.d"
        self.skills = self.modules / "skills.toml"
        self.state = self.modules / config.STATE
        self.raw = (
            f'# keep\n[[skills.config]]\npath = "{self.home}/a"  # skill\n'.encode()
        )
        self.live.write_bytes(self.raw)

    def test_toml_keys_literals_and_nested_paths_preserve_layout(self):
        template = r'''# Keep HOME/comment and ~/comment
notify = ["PATH/bin/notify", "--config=PATH/settings.json"]
model_instructions_file = 'PATH/instructions.md'
agents."role.1".config_file = 'PATH/agent.toml'
[desktop.open-in-target-preferences.perPath]
"PATH/project" = "HOME/editor"
[projects.'PATH/a.b # 中文']
trust_level = "trusted"
[sandbox_workspace_write]
writable_roots = [
    "PATH",   # HOME and ~/literal
    'PATH/a b',
    """PATH/escaped\"quote""",
    "/system/path",
]
[[skills.config]]
path = "PATH/tools/#demo\u0020file"
enabled = false
[marketplaces.local]
source = 'PATH/plugins'
source_type = "local"
[mcp_servers."a.b"]
command = "PATH/bin/run"
cwd = 'PATH/src'
args = ["PATH/index.js", "--root=PATH/lib", "--label=HOME/example"]
env = { CODEX_HOME = "PATH/.codex", NODE_REPL_TRUSTED_CODE_PATHS = "/bin:PATH/a::PATH/b:", NODE_REPL_TRUSTED_SERVICES = '{"service" : "PATH/app", "HOME/key":"/usr/bin/foo"}' }
[mcp_servers.second.env]
NODE_REPL_TRUSTED_SERVICES = "{ \"app\": \"PATH/bin/app\" }"
PATH_KEY = "HOME/key"'''
        # 只标记预期转换的位置，其他字段中相同的文字必须保留。
        template = template.replace("HOME/", f"{self.home}/").replace(
            " HOME ", f" {self.home} "
        )
        template = template.replace("\n", "\r\n")
        original = (
            template.replace("PATH/", f"{self.home}/")
            .replace('"PATH"', f'"{self.home}"')
            .encode()
        )
        expected = template.replace("PATH/", "~/").replace('"PATH"', '"~"').encode()
        parts = config.split_document(original)
        self.assertEqual(parts, config._raw_parts(expected))
        self.assertEqual(config.merge_document(original, parts), original)
        self.assertEqual(home_paths(expected, expand=False), expected)
        self.assertEqual(home_paths(original, expand=True), original)

    def test_skip_comments_prose_secrets_urls_and_similar_names(self):
        raw = (
            r'''# "~/comment" and "HOME/files"
instructions = """
[[skills.config]]
path = "HOME/fake"
# ~/fake
"""
description = 'HOME/text'
[projects."HOME2/repo"]
trust_level = "trusted"
[[skills.config]]
path = "~other/skill"
[marketplaces.remote]
source_type = "git"
source = "HOME/source"
[mcp_servers.example]
args = ["$HOME", "https://example.invalid/~/", "literal HOME/a", "--label=~/example"]
url = "https://example.invalid/HOME/path"
env = { ACCESS_TOKEN = "not_a_real_token", SECRET_PATH = "~/key", PRIVATE_TOKEN_PATH = "HOME/example", TEXT = "HOME/text", NODE_REPL_TRUSTED_SERVICES = "invalid HOME/json" }
'''.replace("HOME/", f"{self.home}/")
            .replace("HOME2", f"{self.home}2")
            .encode()
        )
        for expand in (True, False):
            self.assertEqual(home_paths(raw, expand=expand), raw)

    def test_module_is_portable_between_homes(self):
        parts = config.split_document(self.raw)
        other = self.home.parent / 'another "user"'
        with patch.dict(os.environ, {"HOME": str(other)}):
            merged = config.merge_document(b"", parts)
            self.assertEqual(
                config._parse(merged, "test")["skills"]["config"][0]["path"],
                str(other / "a"),
            )
            self.assertEqual(config.split_document(merged), parts)

    def test_live_and_module_edits_round_trip_without_churn(self):
        config.manage_config("split")
        self.assertIn(b'"~/a"', self.skills.read_bytes())
        self.skills.write_bytes(self.skills.read_bytes().replace(b"~/a", b"~/b"))
        preview = config.manage_config("merge", dry_run=True)
        self.assertEqual(preview["to_live"], ["skills.toml"])
        self.assertEqual(self.live.read_bytes(), self.raw)
        result = config.manage_config("merge")
        self.assertEqual((self.codex / result["backup_name"]).read_bytes(), self.raw)
        self.assertEqual(self.live.read_bytes(), self.raw.replace(b'/a"', b'/b"'))
        self.live.write_bytes(self.raw.replace(b'/a"', b'/c"'))
        self.assertEqual(config.manage_config("sync")["to_modules"], ["skills.toml"])
        self.assertIn(b'"~/c"', self.skills.read_bytes())
        for op in ("split", "merge", "diff", "sync"):
            self.assertEqual(config.manage_config(op)["files"], [])
        self.skills.write_bytes(self.skills.read_bytes().replace(b"~/c", b"~/new"))
        self.live.write_bytes(self.raw)
        self.assertEqual(config.manage_config("sync")["conflicts"], ["skills.toml"])

    def test_live_tilde_is_expanded_on_merge_only(self):
        self.live.write_bytes(self.raw.replace(bytes(self.home), b"~"))
        config.manage_config("split")
        self.assertIn(b'"~/a"', self.live.read_bytes())
        self.assertEqual(config.manage_config("diff")["to_live"], ["skills.toml"])
        config.manage_config("merge")
        self.assertEqual(self.live.read_bytes(), self.raw)

    def old_state(self):
        parts = config._raw_parts(self.raw, version=1)
        self.modules.mkdir()
        for name, data in parts.items():
            (self.modules / name).write_bytes(data)
        record = {
            "version": 1,
            "modules": {n: config._digest(v) for n, v in parts.items()},
        }
        self.state.write_text(json.dumps(record), encoding="utf-8")
        return {p.name: p.read_bytes() for p in self.modules.iterdir()}

    def test_upgrade_backs_up_both_sides_before_first_write(self):
        old = self.old_state()
        before = self.live.stat().st_mtime_ns
        plan = config.manage_config("split", dry_run=True)
        self.assertEqual(set(plan["to_modules"]), config.GROUPS.keys() - {"base.toml"})
        self.assertEqual(list(self.codex.glob("*.bak.*")), [])
        result = config.manage_config("split")
        self.assertEqual(self.live.stat().st_mtime_ns, before)
        self.assertEqual((self.codex / result["backup_name"]).read_bytes(), self.raw)
        backup = self.codex / result["module_backup_name"]
        self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o700)
        self.assertEqual({p.name: p.read_bytes() for p in backup.iterdir()}, old)
        for path in backup.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(json.loads(self.state.read_bytes())["version"], 4)
        self.assertIn(b'"~/a"', self.skills.read_bytes())
        self.assertFalse(config.manage_config("sync")["changed"])

    def test_failed_module_backup_keeps_both_sides(self):
        old = self.old_state()
        backup = config._backup

        def fail(path, original):
            if path.name == "skills.toml":
                raise OSError("backup failed")
            return backup(path, original)

        with (
            patch.object(config, "_backup", side_effect=fail),
            self.assertRaises(GlobalAgentsError),
        ):
            config.manage_config("split")
        self.assertEqual({p.name: p.read_bytes() for p in self.modules.iterdir()}, old)
        self.assertEqual(self.live.read_bytes(), self.raw)

    def test_upgrade_respects_unsynced_edits(self):
        self.old_state()
        self.skills.write_bytes(self.raw + b"# module\n")
        self.assertEqual(config.manage_config("split")["conflicts"], ["skills.toml"])
        self.assertEqual(config.manage_config("diff")["to_live"], ["skills.toml"])
        self.live.write_bytes(self.raw + b"# app\n")
        self.assertEqual(config.manage_config("sync")["conflicts"], ["skills.toml"])
        self.assertEqual(json.loads(self.state.read_bytes())["version"], 1)
        self.assertEqual(list(self.codex.glob("*.bak.*")), [])

    def test_explicit_restore_preserves_broken_state_and_rebuilds_paths(self):
        backup = config.manage_config("split")["backup_name"]
        self.state.write_bytes(b"broken")
        self.live.write_bytes(b"# new\n")
        with self.assertRaises(GlobalAgentsError):
            config.manage_config("sync")
        result = config.manage_config("restore", backup_name=backup)
        saved = self.codex / result["module_backup_name"]
        self.assertEqual((saved / config.STATE).read_bytes(), b"broken")
        self.assertEqual(self.live.read_bytes(), self.raw)
        self.assertIn(b'"~/a"', self.skills.read_bytes())
        self.assertEqual(config.manage_config("diff")["files"], [])

    def test_dotted_keys_cannot_collapse_distinct_tables(self):
        raw = f'projects."{self.home}/a".x = 1\nprojects."~/a".y = 2\n'.encode()
        with self.assertRaises(GlobalAgentsError):
            config.split_document(raw)

    def test_colliding_path_keys_stop_before_writes(self):
        raw = f'[projects."{self.home}/a"]\nx = 1\n[projects."~/a"]\ny = 2\n'.encode()
        self.live.write_bytes(raw)
        with self.assertRaises(GlobalAgentsError) as exc:
            config.manage_config("split")
        self.assertNotIn(str(self.home), str(exc.exception))
        self.assertEqual(self.live.read_bytes(), raw)
        self.assertFalse(self.modules.exists())
