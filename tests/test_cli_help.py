"""检查各级命令的中文帮助、参数说明和输入错误。"""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from global_instructions_manager import SUBAGENTS, _parser


class CliHelpTests(unittest.TestCase):
    def parse_and_exit(self, *args, code=0):
        parser = _parser()
        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            redirect_stdout(stdout),
            redirect_stderr(stderr),
            self.assertRaises(SystemExit) as result,
        ):
            parser.parse_args(args)
        self.assertEqual(result.exception.code, code)
        if code == 0:
            self.assertEqual(stderr.getvalue(), "")
            return stdout.getvalue()
        self.assertEqual(stdout.getvalue(), "")
        return stderr.getvalue()

    def test_every_help_page_is_in_chinese(self):
        commands = [
            (),
            ("config",),
            ("show",),
            ("update",),
            ("install",),
            *(
                ("config", op)
                for op in (
                    "split",
                    "merge",
                    "sync",
                    "diff",
                    "validate",
                    "backup",
                    "restore",
                )
            ),
        ]
        for command in commands:
            with self.subTest(command=command):
                help_text = self.parse_and_exit(*command, "--help")
                self.assertEqual(help_text, self.parse_and_exit(*command, "-h"))
                self.assertTrue(
                    help_text.startswith("用法：global-instructions-manager")
                )
                self.assertIn("可选参数", help_text)
                self.assertIn("显示本级帮助并退出", help_text)
                self.assertNotRegex(
                    help_text,
                    r"usage:|positional arguments:|options:|show this help message|SOURCE|backup_name",
                )
                if len(command) == 2:
                    self.assertEqual(
                        "--dry-run" in help_text, command[1] not in {"diff", "validate"}
                    )

    def test_legacy_arguments_have_command_and_description(self):
        help_text = self.parse_and_exit("--help")
        for name in ("show", "update", "install"):
            with self.subTest(name=name):
                self.assertRegex(help_text, rf"--agents-{name} +等同于 {name}，[一-鿿]")

    def test_template_and_role_choices_are_explained(self):
        for command in ("show", "update", "install"):
            with self.subTest(command=command):
                help_text = self.parse_and_exit(command, "-h")
                for phrase in (
                    "--source 模板路径",
                    "codex-global.md",
                    "--subagents [角色名]",
                    "all",
                    "全部角色",
                ):
                    self.assertIn(phrase, help_text)
                for name in SUBAGENTS:
                    self.assertRegex(help_text, rf"{name} +[一-鿿]")
                if command != "show":
                    for phrase in (
                        "--adopt",
                        "尚未纳入管理",
                        "--replace-local",
                        "本地修改",
                        "不能同时使用",
                        "--dry-run",
                    ):
                        self.assertIn(phrase, help_text)

    def test_config_values_and_restore_filename_are_explained(self):
        sync = self.parse_and_exit("config", "sync", "--help")
        self.assertIn("--prefer 来源", sync)
        self.assertIn("停止写入", sync)
        self.assertRegex(sync, r"live +采用 ~/.codex/config\.toml")
        self.assertRegex(sync, r"modules +采用 ~/.codex/config\.d/")
        restore = self.parse_and_exit("config", "restore", "--help")
        for phrase in ("位置参数", "备份文件名", "config.toml.bak.", "不含目录路径"):
            self.assertIn(phrase, restore)

    def test_invalid_arguments_keep_exit_code_and_point_to_local_help(self):
        for args, message, command in (
            (["config"], "缺少必填参数：操作", "config"),
            (["config", "restore"], "缺少必填参数：备份文件名", "config restore"),
            (
                ["config", "sync", "--prefer", "other"],
                "取值 'other' 无效",
                "config sync",
            ),
            (["show", "--source"], "--source 需要提供一个值", "show"),
            (["show", "--subagents", "other"], "取值 'other' 无效", "show"),
            (
                ["update", "--source", "a.md", "--subagents"],
                "不能与 --source 同时使用",
                "update",
            ),
            (["update", "--dry-run=yes"], "不接受参数值", "update"),
            (["--unknown", "show"], "无法识别的参数", ""),
            (["show", "--s"], "选项不明确", "show"),
        ):
            with self.subTest(args=args):
                diagnostic = self.parse_and_exit(*args, code=2)
                self.assertIn(message, diagnostic)
                self.assertIn(f"{command} --help 查看帮助", diagnostic)
                self.assertNotRegex(
                    diagnostic, r"usage:|error:|argument |invalid choice|could match"
                )
