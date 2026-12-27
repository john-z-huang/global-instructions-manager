# Global Instructions Manager

管理 Codex 的全局指令 `~/.codex/AGENTS.md`、[本机 TOML 配置](#管理-codex-toml-配置)和[自定义子代理](#同步-codex-子代理)，支持预览差异、检测本地修改和更新前备份。运行时只需要 Python 3.11 或更新版本的标准库。写入支持 macOS 和提供 `renameat2` 的 Linux。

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

## 管理 Codex TOML 配置

Codex 读取完整的 `~/.codex/config.toml`。日常可编辑 `~/.codex/config.d/` 中的小文件，再手动运行 `config sync`。管理器也会把 Codex 界面写回的变化同步到相应模块。没有后台监听，不会重启应用或改动项目级配置、其他 Profile、全局指令和子代理角色文件。

### 首次拆分

在仓库根目录运行。以下示例采用 macOS 的 Homebrew Bash，其他环境按上文选择解释器。

```bash
# 只读预览首次拆分，不创建目录、锁或备份
/opt/homebrew/bin/bash ./global-instructions-manager config split --dry-run
# 确认 ok 为 true 后，先备份现有 config.toml，再生成本机模块和同步记录
/opt/homebrew/bin/bash ./global-instructions-manager config split
```

首次拆分要求已有可解析的用户配置，保留运行文件的每个字节。第 4 版同步记录管理 42 个文件。根级选项写入 `base.toml`，41 个可写成表的顶层键各自对应同名文件。保留完整表头，例如 `[[skills.config]]` 和 `[mcp_servers.example]`。子表、点分键和内联表按最外层键归组。

未配置分组的文件只含中文用途注释。管理器不会为它写入表头、示例值或默认值，也不会把纯注释模块合并到运行文件。删除最后一项设置时也要移除空表头，保留模块文件。字符串形式的 `approval_policy` 属于根级选项，分项表形式归入 `approval_policy.toml`，两种写法不能同时存在。

查阅配置项时，可在 `~/.codex/config.d/config-templates/` 中打开与根目录模块同名的 TOML 文件。各模块列出配置项的用途、默认值、可选值和示例。互斥或兼容写法可查阅 `alternatives/` 子目录，按需选择一种写法。

管理器只同步 `config.d` 根目录的模块，不会递归加载模板。要启用某项设置，将所需配置项和对应表头复制到根目录的同名模块，避免重复定义。`config-templates/requirements.toml` 单独说明管理员策略，不应合并到用户的 `config.toml`。

| `~/.codex/config.d/` 中的文件 | 用途 |
|---|---|
| `base.toml` | 根级选项，如 `model`、`developer_instructions`、`notify`。 |
| `agents.toml` | 管理子代理角色、并发数、嵌套深度和默认模型。 |
| `analytics.toml` | 控制是否向 OpenAI 发送产品分析数据。 |
| `approval_policy.toml` | 设置分项审批策略。使用 granular 表时，不能同时设置同名的字符串策略。 |
| `apps.toml` | 管理连接器及其账号、工具的默认策略和单独权限。 |
| `audio.toml` | 选择实时语音使用的麦克风、输入声道和扬声器。 |
| `auto_review.toml` | 配置自动审批的审核策略、历史检索预算和超时时间。 |
| `browser_use.toml` | 设置浏览器历史访问权限和各网站来源的访问规则。 |
| `cloud.toml` | 管理云端提供的功能，包括云端技能的可用性。 |
| `code_mode.toml` | 设置 Code Mode 会话的心跳间隔。 |
| `computer_use.toml` | 指定桌面自动化可以访问的应用及各平台的访问规则。 |
| `desktop.toml` | 保存桌面客户端偏好，包括按路径选择的打开方式。 |
| `experimental_thread_store.toml` | 选择实验性会话存储后端。 |
| `features.toml` | 管理 Codex 功能开关和各功能的运行参数。 |
| `feedback.toml` | 控制 Codex 的产品反馈收集功能。 |
| `ghost_snapshot.toml` | 保留旧版快照的文件忽略规则和警告选项，供兼容读取。 |
| `goals.toml` | 限制目标任务可设置的最大令牌预算。 |
| `history.toml` | 设置本地输入历史文件 history.jsonl 的保存方式和大小上限。 |
| `hooks.toml` | 按生命周期事件配置钩子的匹配规则、处理程序和启用状态。 |
| `marketplaces.toml` | 按名称登记插件市场及其来源。 |
| `mcp_enterprise_managed_auth.toml` | 为采用企业托管认证的 MCP 服务与插件配置共享身份提供商。 |
| `mcp_servers.toml` | 按服务名配置 MCP 的本地启动命令或远程连接方式。 |
| `memories.toml` | 控制跨会话记忆的存储版本、提取、整合和使用。 |
| `model_providers.toml` | 注册自定义模型提供商，配置接口地址、认证方式和请求参数。 |
| `notice.toml` | 记录产品提示的显示偏好和模型迁移状态。 |
| `orchestrator.toml` | 控制编排器可用的 MCP 和技能集成。 |
| `otel.toml` | 设置 OpenTelemetry 日志、指标与追踪数据的导出方式。 |
| `permissions.toml` | 定义可按名称选用的权限方案，包括文件系统和网络访问边界。 |
| `plugins.toml` | 配置插件的默认启用状态及单个插件的设置。 |
| `profiles.toml` | 定义内嵌配置档案，按所选档案覆盖模型、功能和界面设置。 |
| `projects.toml` | 按本地项目路径保存信任级别等项目设置。 |
| `realtime.toml` | 选择实时会话的传输协议、版本、语音和会话类型。 |
| `responses.toml` | 控制模型响应的处理时机，包括流式处理和收到完整响应后再处理。 |
| `responses_api_metadata.toml` | 设置随 Responses API 请求发送的元数据。请勿在此填写凭据。 |
| `rollout_trace.toml` | 限制本地会话轨迹的总大小和单条记录的载荷大小。 |
| `sandbox_workspace_write.toml` | 设置工作区写入沙箱的附加可写目录、临时目录和网络访问权限。 |
| `shell_environment_policy.toml` | 控制 Shell 子进程继承、过滤和显式设置的环境变量。 |
| `skills.toml` | 管理技能的启用状态、目录展示、指令注入和上下文预算。 |
| `tool_suggest.toml` | 设置可向用户推荐的连接器和插件，以及推荐排除规则。 |
| `tools.toml` | 配置内置工具的可用性和行为，包括网页搜索及图像生成等工具。 |
| `tui.toml` | 设置终端界面的主题、快捷键、渲染方式和交互偏好。 |
| `windows.toml` | 配置 Windows 专用的沙箱后端和 MXC 选项。 |

### 升级旧版模块

管理器按第 1、2 版的八个模块或第 3 版的十二个模块比较两端改动。首次升级时，共享模块内的改动仍按整个旧文件判断冲突。确认没有冲突后，使用 `config split` 从运行文件单向拆分，或使用 `config sync` 合并两端的编辑。第 4 版格式只涉及本地同步记录，保留原有的 Codex 记忆版本。

升级会从 `permissions.toml` 拆出 `sandbox_workspace_write` 和 `shell_environment_policy`，从 `plugins.toml` 拆出 `apps` 和 `marketplaces`，并将 `mcp-servers.toml` 迁移为 `mcp_servers.toml`。旧文件保留为隐藏的 `.bak` 备份。若发现旧记录未登记的文件或遇到未登记的顶层分组，管理器会在写入前停止。核对已有改动和备份后再处理，勿手工修改同步指纹。

### 记忆设置与中文写作偏好

[V2 中文注释示例](docs/memories.toml)列出了 15 个记忆字段。只需按需选取设置，保留已有的个性化值。要表达写作语言偏好，可在 `base.toml` 第一个表头之前加入下列内容。已有 `developer_instructions` 时，将要求并入现有文本，避免重复定义。

```toml
# 记忆写作偏好。此项是顶层开发者指令，放在第一个表头之前。
developer_instructions = """
创建或更新 Codex 记忆文档时，用简体中文撰写自然语言正文，包括会话摘要、全局摘要和用户明确要求保存的笔记。
保留系统规定的标题、字段名、文档结构和文件名。代码、命令、路径、标识符、错误信息和必要的原文引用保持原样。
仅在记忆任务中应用这项语言偏好，不改变其他任务的输出语言。
"""
```

这是会话级开发者指令。它可以引导主动记忆笔记和收到该指令的整合任务。后台逐会话提取使用独立的内置提示词，无法保证 `rollout_summaries/` 的正文语言。配置同步不会翻译已有文件。

### 主目录路径

在模块里用 `~/` 表示当前用户的主目录，例如 `path = "~/tools/demo/SKILL.md"` 或 `[projects."~/work/demo"]`。单独的 `~` 表示主目录本身。管理器按执行同步的用户解析路径，和仓库位置无关。

- `split` 将运行文件中当前用户的主目录前缀缩写为 `~`，只更新模块和同步记录。`merge` 把模块中的 `~` 展开为绝对路径后再写入运行文件。`sync` 按改动方向执行相应转换。
- 转换覆盖项目和桌面偏好的路径键、沙盒可写目录、技能路径、本地插件市场、角色配置文件、通知程序、MCP 命令和工作目录等。命令参数支持独立路径和常用的路径选项，如 `--root=~/work`。MCP 环境变量支持 `CODEX_HOME` 等目录、`PATH` 等路径列表以及 `NODE_REPL_TRUSTED_SERVICES` 的 JSON 路径映射。
- 保留注释、普通说明文字、其他用户的目录、URL 和未识别字段。不展开 `$HOME` 或 `~其他用户`。路径缩写无法隐藏所有个人信息。需要远端保存时，请先阅读[私有仓库备份说明](#用私有仓库保存配置模块)。

从旧版升级时，先用下方的 `config diff` 预览。确认没有冲突再运行 `config sync`。升级会先逐字节校验主文件备份和 `~/.codex/config.d.bak.<时间戳>/` 中的整套模块与原同步记录。返回的 `backup_name` 和 `module_backup_name` 分别给出备份名称。新记录按缩写后的模块计算指纹，路径写法的差异不会触发双向冲突。

### 日常同步

```bash
# 预览两端改动，只显示文件名和流向，不打印私人内容
/opt/homebrew/bin/bash ./global-instructions-manager config diff
# 确认没有冲突后，备份将被替换的文件并双向同步
/opt/homebrew/bin/bash ./global-instructions-manager config sync
# 只读检查 TOML 语法、模块归属和合并计划
/opt/homebrew/bin/bash ./global-instructions-manager config validate
```

JSON 中的 `to_live` 表示模块写回运行文件，`to_modules` 表示运行文件拆回模块。`files` 为空且 `ok` 为 true 表示已经同步。校验不检查具体 Codex 版本支持哪些字段。写操作均接受 `--dry-run`。

- `config split` 将运行文件拆分到模块目录。若拆分会覆盖模块中尚未合并的改动，操作会停止。
- `config merge` 以 `~/.codex/config.d/` 中的模块为准，合并后写入 `~/.codex/config.toml`。即使两侧都修改了同一模块，也采用模块内容。**只在运行文件中新增的设置会被移除，修改或删除的设置会恢复为模块中的内容。** 写入前会备份原运行文件。可先用 `config merge --dry-run` 核对 `to_live` 和 `backup_name`。
- `config sync` 双向同步两侧的改动，同一模块出现不同改动时默认停止。

管理器用 `.sync.json` 中的模块指纹判断变化。已配置模块的注释、空行和换行也算修改。合并时为分隔相邻模块补上的换行只保留在运行文件中，防止末尾注释被归给下一张表。只有说明的分组按空配置比较，单独编辑说明不会触发运行文件写入。

例如，在界面修改技能开关，同时编辑 `agents.toml`，可用一次 `sync` 合并。若同一模块两端改成不同内容，`sync` 默认退出 1，`conflicts` 列出冲突模块，本次不写入。优先手动对照并统一双方内容。确认可以舍弃冲突一侧的修改时，可为 `config sync` 加 `--prefer live` 或 `--prefer modules`，先搭配 `--dry-run` 预览。这一选择对全部冲突模块生效，其他模块仍按各自的变化方向同步。

编辑模块时把整行注释放在对应表头或字段的正上方，保留表头。删除设置时清空对应内容并保留文件。缺文件、未登记的 TOML、跨模块放置字段、无效 TOML 或不安全的链接会阻止正常同步。

### 备份和恢复

- `config backup` 单独保存完整运行文件。首次拆分和每次替换运行文件前都会创建并逐字节校验 `~/.codex/config.toml.bak.<时间戳>`。以实际写入返回的 `backup_name` 为准。
- `config restore` 接受一个运行文件备份名，仅从 `~/.codex/` 读取。先加 `--dry-run` 预览。恢复会按备份原文重建运行文件，并将路径缩写后写入模块。已有同步记录时，恢复前会将现有模块和记录一并备份到 `config.d.bak.<时间戳>/`，即使记录损坏也能恢复。常规同步将被替换的模块备份为 `config.d/.<模块文件名>.<时间戳>.bak`。
- 管理器只在本机读写配置、同步记录和备份，不会自动提交或推送到 Git 远端。新建目录权限为 `0700`，发布的文件权限为 `0600`。
- 文件按模块、运行文件、同步记录的顺序逐个原子发布。合作锁无法阻止外部程序同时编辑。发生中断时，先检查备份和 `config diff`，确认状态后再同步。首次拆分中断时会复用与原件一致的模块。

### 用私有仓库保存配置模块

本项目维护者使用私有仓库 [private-codex-config-file](https://github.com/john-z-huang/private-codex-config-file) 保存本机 `~/.codex/config.d/` 中的 TOML 模块。只有获授权的账号可以访问该仓库。

你也可以为自己的 `~/.codex/config.d/` 单独建立 Git 仓库，将需要保留的模块推送到**自己的私有远端仓库**。管理器的 `config sync` 只负责模块与 `~/.codex/config.toml` 之间的本地同步。远端保存和取回由你通过 Git 完成。

**请始终将配置仓库设为私有，不要公开。** 即使主目录已缩写为 `~`，项目路径、技能清单和 MCP 服务设置仍可能暴露个人信息。提交前逐项检查差异，排除密钥、令牌和自动生成的备份。不要把个人配置提交到本项目。

## 同步 Codex 子代理

`--subagents` 将仓库 [agents/](agents/) 中的角色同步到 `~/.codex/agents/`。这是 [Codex 的用户级目录](https://learn.chatgpt.com/docs/agent-configuration/subagents)，同一用户的其他项目也能使用这些角色。省略该选项时，管理器只处理 `~/.codex/AGENTS.md`。子代理配置与 `--source` 互斥。

按任务选择角色。每份 TOML 通过 `model` 和 `model_reasoning_effort` 固定模型和推理强度。

| 角色 | 模型 | 推理强度 | 适用任务与边界 |
|---|---|---|---|
| [tio-primary-output](agents/tio-primary-output.toml) | `gpt-6.3-astra` | 轻度 `low` | 实现功能、修复缺陷、修改配置和自测。仅改动指定范围，独立审查由其他人负责。 |
| [tio-change-verification](agents/tio-change-verification.toml) | `gpt-6.3-astra` | 轻度 `low` | 只读审查变更，复现问题并复验修复，报告回归风险和未验证项。 |
| [tio-codebase-explorer](agents/tio-codebase-explorer.toml) | `gpt-6-luna` | 极强 `xhigh` | 只读追踪入口、调用关系、数据流和配置来源，标明证据和受影响范围。 |
| [tio-git-operations](agents/tio-git-operations.toml) | `gpt-6-luna` | 极强 `xhigh` | 执行明确授权的版本控制操作，核实提交范围及远端结果，保留无关改动。 |

安装配置不会启动子代理。委派时由父代理明确目标、可读写路径和返回条件。`tio-change-verification` 和 `tio-codebase-explorer` 的角色文件显式设置了 `sandbox_mode = "read-only"`。

旧版的上下文检索角色已更名为 `tio-codebase-explorer`。已有调用请改用新名称。同步只管理上表中的文件，已安装的旧文件会保留。

在仓库根目录先预览。下例使用 macOS 的 Homebrew Bash，其他环境按上文选择本机解释器。

```bash
# 只预览四个角色的差异、备份名与冲突
/opt/homebrew/bin/bash ./global-instructions-manager update --subagents --dry-run
```

查看 JSON 中 `subagents` 数组的差异，确认每项的 `conflict` 都是 `null` 后，可同步全部四个角色并核对状态。

```bash
# 确认各项 conflict 均为空后，写入所选配置和管理记录
/opt/homebrew/bin/bash ./global-instructions-manager update --subagents
# 只读核对四个角色的状态和指纹
/opt/homebrew/bin/bash ./global-instructions-manager show --subagents
```

若只处理一个角色，在 `--subagents` 后指定名称。例如，以下预览只检查独立验证角色。确认后保留角色名，去掉 `--dry-run` 即可单独同步。遇到冲突时，按[更新](#更新)中的说明核对是否接管或替换。

```bash
# 只预览独立验证角色
/opt/homebrew/bin/bash ./global-instructions-manager update --subagents tio-change-verification --dry-run
```

每个 TOML 按原始字节同步，独立记录指纹。替换前在同目录保存以 `.bak` 结尾的备份。管理器只处理上表中的文件，保留其他角色。更新先检查整批配置和冲突，再逐文件发布。若写入中断，已发布的文件会保留。先用 `show` 配合 `--subagents` 核对各角色状态，并在目标目录检查备份。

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
