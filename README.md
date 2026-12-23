# Global Instructions Manager

管理 Codex 的 `~/.codex/AGENTS.md`，支持预览差异、检测本地修改和更新前备份。运行时只需要 Python 3.11 或更新版本的标准库。写入支持 macOS 和提供 `renameat2` 的 Linux。

## 运行与预览

将仓库放在本地，在仓库根目录执行以下命令。Bash 启动器直接调用 PATH 中的 `python3`，无需安装、构建或使用 uv。也可以从其他目录用启动器的绝对路径运行。

先用 `bash --version` 核实解释器。原名入口通过 PATH 选择 Bash，4.4 及以上运行现代版，3.2 至 4.3 在调用 Python 前转交同目录的 `global-instructions-manager_compatible`。仅有 Bash 3.2 时也可直接用 `/bin/bash ./global-instructions-manager_compatible show`。指定其他解释器时用其绝对路径调用脚本。业务失败不会触发换版重试。

```bash
./global-instructions-manager show
./global-instructions-manager update --dry-run
```

启动器保留 `--agents-show`、`--agents-install`、`--agents-update`。也可直接运行 Python 脚本，使用标准子命令。

```bash
python3 ./global_instructions_manager.py show
```

`show` 输出 JSON，包含目标路径、状态和 SHA-256 指纹。预览还返回 `plan_action`、`conflict`、`backup_name` 和 `diff`。预览不会创建目录、锁或文件。差异可能包含私有指令，请在本地审阅。预览成功仅表示已完成检查，写入前还需确认 `conflict` 为空。

## 更新

先阅读[默认模板](codex-global.md)，确认适合自己的环境。该模板包含作者的 macOS 命令约定、Dev Toolkits 两种入口的选择规则和 MCP 外发授权。使用自定义模板时，为预览、更新和核对传入同一个 `--source` 路径。

```bash
./global-instructions-manager update --dry-run --source './my-instructions.md'
./global-instructions-manager update --source './my-instructions.md'
./global-instructions-manager show --source './my-instructions.md'
```

省略 `--source` 即使用脚本同目录的模板，编辑后下次运行即生效。`install` 是 `update` 的别名。更新按整个文件替换，重复运行且内容一致时不重写。更新后从新会话读取指令。

| `show` 状态 | 含义与处理 |
|---|---|
| `missing` | 目标不存在，可用 `update` 创建。 |
| `up_to_date` / `managed_outdated` | 文件受管且与候选一致 / 需要更新。 |
| `unmanaged` / `unchanged_unmanaged` | 现有文件没有受管记录。确认接管后给 `update` 加 `--adopt`，内容相同时只登记指纹。 |
| `locally_modified` | 受管文件有本地修改。先保存需要保留的内容，确认替换后加 `--replace-local`。 |

两个接管或替换选项互斥。模板使用 UTF-8 Markdown，最大 2,000,000 字节。`{{HOME}}` 会替换为当前用户主目录。模板中以绝对路径引用的本地文件须位于主目录内且可安全读取。

## 使用 Dev Toolkits

默认模板支持同一个 `dev-toolkits-cli` 发行包提供的两个命令。管理器只分发指令，工具和十个子 Skill 由 [Dev Toolkits](https://github.com/john-z-huang/dev-toolkits) 独立安装。仓库更名后，本地 Skill 仍使用 `~/.agents/skills/dev-agent-toolkit/` 目录。

| 使用场景 | 命令和对应 Skill | 核对结果 |
|---|---|---|
| 直接调用本地工具（支持管道） | `dev-toolkits-cli`、`local-cli-tools` | 看退出码和标准输出的 JSON 业务对象。 |
| 通过 MCP 客户端发现和调用工具、读取 Skill 快照（支持管道） | `dev-toolkits-mcp-server-cli`、`local-mcp-tools` | 无参数启动 stdio，核对握手标识、协议状态和 `result.structuredContent`。 |

MCP 的默认登记 ID 与 `serverInfo.name` 都是 `dev-toolkits-mcp-server-cli`。使用自定义 ID 时应核对它指向的可执行文件。更新模板不会改写客户端注册表。两种入口均保留原工具的副作用和审核要求，模板里的 MCP 外发授权仅适用于该授权明确覆盖的调用。

编写或审计提交命令时，模板会引导代理使用 `git-repository-workflows` 的提交说明。使用纯 CLI 时同时查阅 `local-cli-tools` 的管道约定。只生成命令不会执行暂存、审核或提交。实际执行前须核对分批范围，首次可能联网的分支检查也需要该入口的外发授权。

## 从旧版 Dev Toolkits 迁移

本项目从 [Dev Toolkits 的前身 Dev Agent Toolkit](https://github.com/john-z-huang/dev-toolkits/tree/7193a2e71a38fdd83b1281885c63943be253b42b) 拆出。将 `dev-agent-toolkit agents show` 和 `dev-agent-toolkit agents update` 的命令前缀换成 `./global-instructions-manager`。先用 `show` 核对旧记录，无需重新接管已受管文件。独立工具不依赖 Dev Toolkits、Skill、MCP 或 API 密钥。

- 继续使用 `~/.codex/.AGENTS.md.dev-agent-toolkit.json` 的版本 1 格式、原有的 owner 值和 `.AGENTS.md.global-agents.lock` 合作锁，旧备份无需迁移。
- 替换已有内容前，把原始字节写入同目录的 `AGENTS_BAK_<Unix秒时间戳>.md` 并校验。备份失败或同秒重名会停止更新。
- 目标文件和管理记录分别原子发布。合作锁无法阻止外部编辑器写入。若更新中断或报告状态不确定，请先核对目标、记录与备份，再决定如何恢复。

## 开发与验证

在仓库根目录运行测试。测试使用临时主目录。Ruff 和 ty 仅用于开发检查。

```bash
python3 -m unittest discover -s tests -v
ruff format --check
ruff check --no-fix
ty check
```

### 双版本 Bash 验证

测试读取 `BASH_MODERN` 和 `BASH32` 指定的解释器，默认分别为 `bash` 和 `/bin/bash`。先用各自的 `--version` 核实实际版本。若默认解释器相同，只能验证两份脚本在当前版本的行为。要验证兼容性，请将这两个环境变量分别设为 Bash 4.4 以上和真实 Bash 3.2 的绝对路径，再运行上述测试。修改时先维护原名现代版，再同步同目录的 `_compatible` 版。
