# Global Instructions Manager

管理 Codex 的 `~/.codex/AGENTS.md`，支持预览差异、检测本地修改和更新前备份。运行时只需要 Python 3.11 或更新版本的标准库。写入支持 macOS 和提供 `renameat2` 的 Linux。

## 安装与预览

用 Git 和 uv 安装命令行工具。安装本身不会写入 Codex 配置。

```bash
/bin/bash -c 'uv tool install --managed-python git+https://github.com/john-z-huang/global-instructions-manager.git'
/bin/bash -c 'global-instructions-manager show'
/bin/bash -c 'global-instructions-manager update --dry-run'
```

`show` 输出 JSON，包含目标路径、状态和 SHA-256 指纹。预览还返回 `plan_action`、`conflict`、`backup_name` 和 `diff`。预览不会创建目录、锁或文件。差异可能包含私有指令，请在本地审阅。预览成功仅表示已完成检查，写入前还需确认 `conflict` 为空。

## 更新

先阅读[默认模板](src/global_instructions_manager/codex-global.md)，确认适合自己的环境。该模板包含作者的 macOS 命令约定和 MCP 外发授权。使用自定义模板时，为预览、更新和核对传入同一个 `--source` 路径。

```bash
/bin/bash -c 'global-instructions-manager update --dry-run --source "$1"' _ './my-instructions.md'
/bin/bash -c 'global-instructions-manager update --source "$1"' _ './my-instructions.md'
/bin/bash -c 'global-instructions-manager show --source "$1"' _ './my-instructions.md'
```

省略 `--source` 即使用工具随附的模板。`install` 是 `update` 的别名。更新按整个文件替换，重复运行且内容一致时不重写。更新后从新会话读取指令。

| `show` 状态 | 含义与处理 |
|---|---|
| `missing` | 目标不存在，可用 `update` 创建。 |
| `up_to_date` / `managed_outdated` | 文件受管且与候选一致 / 需要更新。 |
| `unmanaged` / `unchanged_unmanaged` | 现有文件没有受管记录。确认接管后给 `update` 加 `--adopt`，内容相同时只登记指纹。 |
| `locally_modified` | 受管文件有本地修改。先保存需要保留的内容，确认替换后加 `--replace-local`。 |

两个接管或替换选项互斥。模板使用 UTF-8 Markdown，最大 2,000,000 字节。`{{HOME}}` 会替换为当前用户主目录。模板中以绝对路径引用的本地文件须位于主目录内且可安全读取。

## 从 Dev Agent Toolkit 迁移

本项目从 [Dev Agent Toolkit](https://github.com/john-z-huang/dev-agent-toolkit/tree/7193a2e71a38fdd83b1281885c63943be253b42b) 拆出。将 `dev-agent-toolkit agents show` 和 `dev-agent-toolkit agents update` 的命令前缀换成 `global-instructions-manager`。先用 `show` 核对旧记录，无需重新接管已受管文件。独立工具不依赖 Toolkit、Skill、MCP 或 API 密钥。

- 继续使用 `~/.codex/.AGENTS.md.dev-agent-toolkit.json` 的版本 1 格式、原有的 owner 值和 `.AGENTS.md.global-agents.lock` 合作锁，旧备份无需迁移。
- 替换已有内容前，把原始字节写入同目录的 `AGENTS_BAK_<Unix秒时间戳>.md` 并校验。备份失败或同秒重名会停止更新。
- 目标文件和管理记录分别原子发布。合作锁无法阻止外部编辑器写入。若更新中断或报告状态不确定，请先核对目标、记录与备份，再决定如何恢复。

## 从源码运行

在仓库根目录运行，启动器用 uv 查找已有的 Python，不安装工具。也可从其他目录用启动器的绝对路径运行。

```bash
/bin/bash ./global-instructions-manager show
/bin/bash ./global-instructions-manager update --dry-run
```

原 Bash 启动器的 `--agents-show`、`--agents-install`、`--agents-update` 参数在新启动器中仍可用。默认模板、源码和发行包共用同一份文件。修改模板后，已安装的工具需要重新安装或显式传入 `--source` 才能使用新内容。

## 开发与验证

从仓库根目录运行。测试使用临时主目录，发行测试从 sdist 重建 wheel 并在独立环境验证命令行。

```bash
/bin/bash -c 'uv sync --locked --managed-python'
/bin/bash -c 'uv run --locked -- ruff format'
/bin/bash -c 'uv run --locked -- ruff format --check && uv run --locked -- ruff check --no-fix && uv run --locked -- ty check'
/bin/bash -c 'uv run --locked -- python -m unittest discover -s tests -v'
/bin/bash -c 'uv build --managed-python'
```
