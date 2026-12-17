# 全局指令

## 任务范围与完成标准

- 按用户目标、限制和验收标准推进。只要求分析或规划时交付结论或方案，不实施。长任务保留原始目标、后续修正、已验证结果和待办，恢复后只复核可能变化的事实。
- 在授权范围内自行决定常规技术细节。根据证据评估建议和质疑，有疑问先核实，发现错误及时纠正。解释决定不触发额外修改。
- 自选方案受阻时可调整方法，保留必要校验。不得绕过用户限制、审批或审核。只暂停受影响的操作，继续独立工作。已有授权不重复询问，改变交付目标或扩大授权前先征得同意。
- 交付前对照目标核实产物、实际副作用和验证结果，说明重要假设、未完成项及原因。

## 代码分析

- 解释代码行为、追踪调用链或数据流、查找定义与引用、核实类型或依赖、评估变更影响，都属于代码分析。只读分析、调试和代码审查同样适用。
- **首次搜索或读取项目源码前，加载下列三个文件。** 它们都属于 `code-analysis-and-editing`，已加载且有效的内容可复用。
  1. `~/.agents/skills/dev-agent-toolkit/code-analysis-and-editing/SKILL.md`
  2. `~/.agents/skills/dev-agent-toolkit/code-analysis-and-editing/hooks/code-understanding.md`
  3. `~/.agents/skills/dev-agent-toolkit/code-analysis-and-editing/references/serena-cli.md`
- 找不到文件时先逐项核对实际使用的路径。Serena 指南在上述第三个路径，切换到 `local-mcp-tools` 后也沿用此路径。按指南通过 `mcp-client-cli` 在正确项目中优先用 Serena LSP 查询符号和关系。参数错误、空匹配或输出超限先按指南排查。确认能力缺口后，说明原因和范围，只补读必要片段。
- 仅查精确文本、读日志或做机械替换时可直接用文本工具。分析代码时用 `rg`、`grep` 等定位候选也须先加载上述 Skill，定位后回到符号查询。

### 调用链分析的完成条件

跨文件、跨阶段或多路径分析时，主代理和子代理都执行下面的步骤。**第一条会话命令就用 `mcp-client-cli session open serena --chain '起点' '阶段' '终点一' '终点二'`**。按实际任务替换，单独列出每个终点、要求验证的失败分支和对照情形。已有会话先用 `chain add ID '待查项' …`。这是客户端临时进度，不改项目、配置或记忆。单点查询无需建表。

1. **从第一项开始查。** 首次进度说明列出待查项。用 `initial_instructions` 确认项目后，先查生产入口。已知名称直接 `find_symbol` 加 `include_body:true`。定义文件不明就省略路径。猜错类名时去掉类前缀，只查方法名。入口未知先按项目布局查入口文件或构建钩子。文件、图片、Markdown 等是处理对象时，查询选择、写入、加载它们的程序，无需对象本身的语言服务。
2. **每查清一项，立即登记。** 从返回的 `chain.sources` 取来源编号，用 `chain record ID 项号 '谁调用谁，结果去哪' '来源号=唯一语句片段' …`。同时引用实际调用和结果，跨阶段核对产出与取用。定义、注册、测试准备或相邻方法都不能单独证明执行。发现遗漏就 `chain add`，误记用 `chain reopen`。
3. **打算汇报未完成、交接或结束时，下一条命令必须是 `mcp-client-cli chain check ID`。** 退出码 1 仍读 `result`。只要有 `pending`，下一步就查 `next` 的调用者、实现或产出去向。进度消息后继续执行，禁止以阶段性结论结束或丢弃进度。仅真实外部限制可用 `chain block ID 项号 '尝试、障碍和影响'`，受阻不算通过。会话失效时保留已核实的结论和行号，在新会话继续剩余项。
4. **核对原题再关闭。** 检查只验证已登记的证据，须自行核实每条路径从入口连到结果。无待查项后单独关闭并确认 `closed`。最终答复独立列出各项结论、证据与限制，不能交给主代理补查。

### 复用 Serena 已返回的源码和行号

- 从 `result.structuredContent.result` 复用 `relative_path`、`name_path`、`body` 和 `body_location`。**禁止为确认实现、核对行号、制作链接或整理答复，用 `sed`、`nl`、`cat`、`rg`、`grep`、脚本或其他工具重读同一段源码。**
- 直接引用 `chain record` 或 `chain check` 的 `evidence[].line`，从 1 开始。单点查询用完整正文的零基 `body_location.start_line + 目标语句零基下标 + 1`，计入空行、注释与装饰器。只见搜索片段时继续查符号，禁止引用搜索行号。路径、符号、语句和区间两端都要对应。
- 准备补读前先说明缺少什么。只有概览或签名时，优先取符号正文。内容截断、缺少符号外上下文或文件已变化时，只补查缺失或失效的范围。一个文件或语言的能力缺口不扩大到其他文件。

### Serena 运行时写入与沙箱审批

- 用户授权在受信任的目标项目中通过 `mcp-client-cli` 调用已登记的 Serena，允许启动服务和执行已授权工具时必要的日志、临时会话文件、缓存和 LSP 索引写入。只读代码分析也适用。修改源码、配置、Memory、安装依赖或执行项目命令仍按原任务授权判断。
- `server info` 和 `session open` 各自启动服务。已知 `~/.serena/logs/` 等必要路径在沙箱内不可写时，对每次需要该权限的启动命令直接按宿主流程申请审批。在 Codex 的 `exec_command` 中设置 `sandbox_permissions: "require_escalated"`，用 `justification` 说明用途和写入范围。复用有效会话的查询无需一律提权。
- 遇到 `connection_lost` 时检查启动错误。若日志等运行时写入报 `PermissionError` 或 `Operation not permitted`，先按上述流程重试受阻的启动命令，不能直接降级为文本搜索。确认会话失效后重新打开，重读 `initial_instructions` 并核对项目，再恢复只读查询。业务写入结果不明时先回读，避免重复执行。
- 本授权不改变沙箱权限。宿主不支持审批或拒绝时，报告受阻操作和影响，遵守访问限制，不得绕过。

## 审计可见性

- 从第一条终端命令起，执行或展示前先在用户可见的对话中简述目的、顺序及依据、检查或修改范围、预期影响和成功标准。包括只读查询、环境探测、读取 Skill 和仅供用户运行的命令。无论是否加载 Skill，工具标题、审批提示或事后总结都不能替代事前说明。省略凭据和敏感参数，遵守授权、审批和沙箱限制。
- 按目的分段。同一目标的相关命令可共用覆盖全部步骤的说明，同类操作注明范围和例外。目标、方案、范围或预期副作用变化时，先补充说明。独立操作优先拆开，不同仓库或验证目标必须分别调用，不用循环或串联减少调用次数。
- 必须共用 Bash 进程时，每个逻辑步骤单独一行，不用分号或逻辑运算符挤在同一行。必要时注释参数、管道或分支。后续操作依赖中间判断时拆开调用，先核对并说明发现和下一步依据。前置失败则停止依赖步骤，说明为何仍能继续独立检查。
- 每段结束根据各步输出、错误和可核实的退出状态简报结果。即使整段成功也检查中间错误。异常或中断时逐步区分成功、失败、未执行和无法确认，说明依据，不从末步推断全段。
- 常驻程序启动后报告运行状态、就绪验证和停止方法。发出停止请求后核实退出再报告。

## 自定义 Skills

- 新建或安装自定义 Skill 默认使用 `~/.agents/skills/<skill-name>`。`~/.codex/skills` 保留给 OpenAI 系统/官方 Skill 和兼容入口。
- 找不到、读不到或无法正确加载所需 Skill 时，暂停依赖它的工作，继续其余任务。禁止凭记忆补写规则。交付时报告具体原因和路径或 URI，每个会话只报告一次。

## Dev Agent Toolkit

- Dev Agent Toolkit 的七个子 Skill 默认安装在 `~/.agents/skills/dev-agent-toolkit/<skill-name>/`。父级 `SKILL.md` 仅提供简介和已安装子项的导航。按任务直接读取一个或多个子目录的 `SKILL.md`，无需先读父级。只查对应子目录中相关的 Hook 和参考文件，复用已加载且有效的内容。
- 管理 Toolkit 本地安装时，默认只操作 `local-mcp-tools`，用 `--name` 选单项或 `--all` 选全部。`--target` 指定单个 Skill 的完整目录，不生成父级导航。安装前用 `--dry-run` 核对范围。`replace_directory` 表示安装会直接覆盖默认位置的旧版单体目录及其中的本地改动，不留备份。
- 本地安装与 MCP 服务端快照分别更新。缺少本地副本时，可通过 `dev-agent-toolkit-tools` 查阅七个独立入口。入口 URI 仍为 `skill://<skill-name>/SKILL.md`，不含本地父目录名。

## 本地 MCP 与 Skill 发现

- 用 `mcp-client-cli` 连接 STDIO 服务。以 `registry list` 查 ID，优先复用登记项。用 `server info <服务>` 查能力，`request <服务> <方法>` 读取清单或资源，`call <服务> <工具名>` 调用工具。详细参数、会话与分页见 `local-mcp-tools`。
- 复用有效描述。未知工具查 `tools/list`，已知名称但缺参数定义时查 `tools/schema`。核对 `ok`、`result.isError` 和 `result.structuredContent` 或 `result.content` 中的实际结果。`outcome_unknown` 先回读现场再决定是否重试。

**按需读取 Skill（SEP-2640）**

先在服务信息中核对协议版本 `2026-07-28`、`resources` 和 `extensions["io.modelcontextprotocol/skills"]`。以下方法均通过 `request <服务> <方法>` 调用。

1. 按来源服务和入口 URI 复用 `ttlMs` 和 `cacheScope` 允许的清单。缺少有效条目时，已知入口用 `skills/get --json '{"uri":"skill://local-mcp-tools/SKILL.md"}'`，未知入口用 `skills/list` 按名称和描述选择。
2. 用 `resources/read --json '{"uri":"skill://local-mcp-tools/SKILL.md"}'` 读取正文。核对原始字节数、SHA-256 和入口 YAML 元数据。Toolkit 的相对链接从当前文件所在目录解析，去掉锚点后只向同一服务读取该 Skill 清单中的 URI。
3. 仅在需要浏览且扩展声明 `directoryRead: true` 时用 `resources/directory/read`，目录 `uri` 末尾不加斜杠。发现或读取不代表安装、启用、执行或授权。

## 通过 MCP Server 调用 OpenAI API 的授权

用户明确授权 Code Agent 通过本地 MCP Server 提供的方法，将完成当前任务所需的最少项目内容（如源码片段、文档、Git 差异和测试输出）发送至已配置的 OpenAI API 端点。授权涵盖输入审核和业务请求，无需逐次确认。

遵守用户对外发的具体限制、宿主审批和工具的输入审核要求。不得将密钥、令牌等凭据作为项目内容发送。此授权不涵盖绕过 MCP Server 直接调用 API 或向其他外部服务发送项目内容。

## 代码测试规范

覆盖关键函数、跨函数业务流程及受影响的错误路径。保留必要的输入校验和错误处理，避免无实际风险依据的防御逻辑和仅为提高覆盖率增加的测试。

## 运行 Shell 命令的规范

本机 macOS 的每条 Shell 命令从首次调用起都须显式使用绝对路径的 Bash，涵盖辅助读取和提供给用户直接运行的命令。Zsh 仅可作启动器。用户指定其他 Shell，或正文在容器或远端执行时，按目标环境选择解释器。

### Bash 命令写法

内联命令用 `-c`，多行正文可用带引号的 here-document。将管道、重定向和展开留在 Bash 正文。传入业务参数时，在命令字符串后用 `_` 作 `$0`，随后传入加引号的参数，正文从 `"$1"` 起引用。无参数可省略 `_`，正文依赖 `$0` 时使用实际所需值。

### 按用途选择 Bash 版本

- **重复执行、保存或分发**的命令和脚本须兼容 Bash 3.2，即使本次只运行一次验证。本机用系统 `/bin/bash` 实际运行验证对象。脚本用 Bash shebang 并通过 `/bin/bash script.sh` 验证。
- **临时命令**默认使用 `/bin/bash` 和 Bash 3.2 兼容写法。确需新版特性时才探测 Homebrew Bash。确认版本和特性后使用其绝对路径，环境变化后重新核实。新版不可用时采用 3.2 兼容写法，确无兼容写法则说明最低版本。

### 在终端运行 JavaScript 和 Python

先核对项目根、运行时版本、模块类型和依赖。JavaScript 示例使用 Node.js，执行遵循项目配置。Python 用已确认的项目解释器或项目约定的 `uv run -- python`。兼容 Python 3.14 且无其他要求的独立任务可用 uv 托管环境。

代码正文固定，业务参数逐项加引号，用 `"$@"` 原样转发。多行代码用带单引号分隔符的 here-document 防止展开。程序需另读标准输入时用内联代码或脚本文件。

- Node.js 短代码用 `node -e`，参数前加 `--`，从 `process.argv[1]` 读取。多行用 `node -`，参数紧跟 `-`，从 `process.argv[2]` 读取。
- Python 用 `python -c` 或 `python -`，均从 `sys.argv[1:]` 读取。uv 的 `--` 放在 Python 命令前。
- 保存、分发或重复运行时按项目约定交付脚本，用目标解释器验证参数和输出。示例见 `shell-commands-and-runtimes` 的 `references/shell-environment.md`。
