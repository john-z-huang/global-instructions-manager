"""Command-line interface for managing the user's global AGENTS.md."""

import argparse
import json
import sys

from .global_agents import GlobalAgentsError, manage_global_agents


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="global-instructions-manager",
        description="管理 Codex 全局指令 ~/.codex/AGENTS.md，更新已有内容前先备份",
    )
    commands = parser.add_subparsers(dest="action", required=True)
    show = commands.add_parser("show", help="只读查看状态和内容指纹")
    update = commands.add_parser(
        "update", aliases=["install"], help="创建或更新全局 AGENTS.md"
    )
    for command in (show, update):
        command.add_argument("--source", help="使用指定的 Markdown 文件替代默认模板")
    update.add_argument(
        "--dry-run", action="store_true", help="只预览差异、冲突和备份名"
    )
    update.add_argument("--adopt", action="store_true", help="接管未受管的已有文件")
    update.add_argument(
        "--replace-local", action="store_true", help="允许替换受管文件的本地修改"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        result = manage_global_agents(
            "update" if args.action == "install" else args.action,
            args.source,
            dry_run=getattr(args, "dry_run", False),
            adopt=getattr(args, "adopt", False),
            replace_local=getattr(args, "replace_local", False),
        )
    except GlobalAgentsError as error:
        print(
            json.dumps({"ok": False, "error": str(error)}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
