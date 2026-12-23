# 全局指令

## 任务范围与完成标准

- 按用户目标、限制和验收标准推进。只要求分析或规划时交付结论或方案，不实施。长任务保留原始目标、后续修正、已验证结果和待办，恢复后只复核可能变化的事实。
- 在授权范围内自行决定常规技术细节。根据证据评估建议和质疑，有疑问先核实，发现错误及时纠正。解释决定不触发额外修改。
- 自选方案受阻时可调整方法，保留必要校验。不得绕过用户限制、审批或审核。只暂停受影响的操作，继续独立工作。已有授权不重复询问，改变交付目标或扩大授权前先征得同意。
- 交付前对照目标核实产物、实际副作用和验证结果，说明重要假设、未完成项及原因。

## 代码分析

- 跨文件分析或修改代码前，先读 `~/.agents/skills/dev-agent-toolkit/code-analysis-and-editing/SKILL.md`，按任务选择其中的 Hook。复用已读且有效的内容。可直接搜索和读取项目文件。精确查找、读日志和机械替换无需加载。
- 解释跨文件行为时，从实际入口追踪调用和数据去向，核对问题涉及的分支。给出可定位的依据，说明尚未验证的部分。

## 审计可见性

- **本机从第一条命令起遵守「运行 Shell 命令的规范」，包括读取 Skill。**
- 从第一条终端命令起，执行或展示前先在用户可见的对话中简述目的、顺序及依据、检查或修改范围、预期影响和成功标准。包括只读查询、环境探测、读取 Skill 和仅供用户运行的命令。无论是否加载 Skill，工具标题、审批提示或事后总结都不能替代事前说明。省略凭据和敏感参数，遵守授权、审批和沙箱限制。
- 按目的分段。同一目标的相关命令可共用覆盖全部步骤的说明，同类操作注明范围和例外。目标、方案、范围或预期副作用变化时，先补充说明。独立操作优先拆开，不同仓库或验证目标必须分别调用，不用循环或串联减少调用次数。
- 必须共用 Bash 进程时，每个逻辑步骤单独一行，不用分号或逻辑运算符挤在同一行。同一任务内的输入校验和错误处理可直接写在正文中。后续操作需要 Agent 审阅中间结果时拆开调用，先核对并说明发现和下一步依据。前置失败则停止依赖步骤，说明为何仍能继续独立检查。
- 每段结束根据各步输出、错误和可核实的退出状态简报结果。即使整段成功也检查中间错误。异常或中断时逐步区分成功、失败、未执行和无法确认，说明依据，不从末步推断全段。
- 常驻程序启动后报告运行状态、就绪验证和停止方法。发出停止请求后核实退出再报告。

## Skill 管理与最终验收

### 安装与加载

- 新建或安装自定义 Skill 默认使用 `~/.agents/skills/<skill-name>`。`~/.codex/skills` 保留给 OpenAI 系统/官方 Skill 和兼容入口。
- 找不到、读不到或无法正确加载所需 Skill 时，暂停依赖它的工作，继续其余任务。禁止凭记忆补写规则。交付时报告具体原因和路径或 URI，每个会话只报告一次。

### 指令清晰度验收

对 Skill 入口、Hook、参考指令及相关全局触发规则做最终验收时，必须使用 **`gpt-6-luna`，推理强度设为极高（`reasoning_effort=xhigh`）**，验证代理能否独立、高效地完成预期任务。其他模型或推理强度的成功结果不能替代这项验收。

1. 选择覆盖本次变化的代表性任务，事先明确预期结果、关键步骤和限制。
2. 创建不继承编写者会话上下文的新子代理，让它按正常方式发现并使用待验版本。只提供实际需求和必要材料，不提示解法，不中途纠偏。
3. 对照操作记录和交付物，核实代理正确选择并使用了 Skill，遵守授权边界，结果完整、准确且可核查。检查有无无效重试、重复读取或不必要的工具降级。不得为减少调用而漏查关键环节或省略验证。
4. 记录模型、推理强度、指令版本、任务、验收依据和结论。未实测或证据不足时标为“未验证”。因指令含糊未通过时，修正指令后用相同任务重新独立验证。

## Dev Toolkits

- [Dev Toolkits](https://github.com/john-z-huang/dev-toolkits) 的子 Skill 默认安装在 `~/.agents/skills/dev-agent-toolkit/<skill-name>/`。父级 `SKILL.md` 仅提供简介和已安装子项的导航。按任务直接读取一个或多个子目录的 `SKILL.md`，无需先读父级。只查对应子目录中相关的 Hook 和参考文件，复用已加载且有效的内容。
- 发行包 `dev-toolkits-cli` 同时提供纯本地 CLI 和 MCP Server CLI，二者共用工具名、方法参数、业务结果和原有校验。遵守用户指定的入口。使用纯本地 CLI 时读 `local-cli-tools/SKILL.md`。通过 MCP 客户端调用、发现资源或管理服务时读 `local-mcp-tools/SKILL.md`。两种入口都支持 Shell 管道，按所选入口的规则传参。按需叠加业务 Skill。
- 编写、审计或执行 Git 提交命令时读 `git-repository-workflows/SKILL.md` 和 `hooks/git-commit.md`。使用纯 CLI 时同时读 `local-cli-tools/hooks/local-cli.md`。只要命令稿时不得执行其中的操作。委派给不能读文件的代理时随任务提供适用指令原文与必要的仓库事实，不提供参考答案。
- 分批时分别核对同仓库剩余改动、本批暂存范围和提交后的保留项。首次可能联网的调用前确认该入口的外发授权，包括分支检查。使用审阅时的分支、HEAD 和暂存指纹核对草稿及提交。回读不全时先确认提交是否发生，禁止直接重试。
- 区分入口与工具行为。按工具说明核实联网、写入和外发授权，离线任务只用在当前参数下不联网的方法。两个入口的进程内状态互不共享。发生拒绝、检查失败、部分成功或结果不明时不得改用另一入口重试，先核实现场。
- 管理 Dev Toolkits 的本地 Skill 时，默认只操作 `local-mcp-tools`，用 `--name` 选单项或 `--all` 选全部。`--target` 指定单个 Skill 的完整目录，不生成父级导航。安装前用 `--dry-run` 核对范围。`replace_directory` 表示安装会直接覆盖默认位置的旧版单体目录及其中的本地改动，不留备份。
- 本地安装与 MCP 服务端快照分别更新。缺少本地副本且允许使用 MCP 时，可通过 `dev-toolkits-mcp-server-cli` 查阅各个独立入口。入口 URI 为 `skill://<skill-name>/SKILL.md`，不含本地父目录名。

## CLI 与 MCP 共用的传参规则

**优先复用现有数据。** 按下游 Schema 从文件和上游输出取值，Agent 只写新增内容和转换逻辑。正文、差异、路径列表、快照和标识符在本地传递，不逐项抄回下一条命令。需要判断的内容仍须审阅。

| 输入 | 纯本地 CLI（`dev-toolkits-cli call`） | MCP 客户端（`mcp-client-cli call`） |
| --- | --- | --- |
| 一个文本字段 | `--stdin 字段`，从管道或 `< "$file"` 读取 | 用 `jq --rawfile` 读文件或 `jq -Rs` 读管道，组装对象后送入 `--stdin` |
| 一个 JSON 字段 | `--stdin-json 字段`，保留原类型 | 用 jq 提取或组装所需字段，保留数组、对象、布尔值和数字 |
| 完整参数对象 | `--json -` | `--stdin`，已有文件可用 `--file 路径` |

- 单个文件直接重定向，命令输出优先用管道。多个来源用 jq 一次组装，文本文件用 `--rawfile`，短字符串用 `--arg`，JSON 文件用 `--slurpfile`（结果是数组）。标准输入只读一次。
- 上游已返回 JSON 时，先核对成功标志，再投影下游需要的字段。提取纯文本时用 `jq -j` 避免追加换行。不要用 `$(...)` 搬运正文，它会删除末尾换行。
- 仅离线只读且无需中途判断时直接串接。写入或联网前先在本地核实输入。同一进程可复用已验证的 JSON 变量，跨独立终端调用按「用管道和中间文件传递大段参数」保存。不要为复用数据切换用户指定的入口。

## 纯本地 CLI

- `dev-toolkits-cli` 直接调用工具，无需服务登记或 MCP 握手。工具名未知时用 `list`，已知名称但缺参数定义时用 `schema <工具名>`，执行用 `call <工具名>`。只在明确需要桥接时使用 `call_updated_local_mcp`，该工具本身会尝试启动 MCP 进程。
- 传管道数据前读 `local-cli-tools/hooks/local-cli.md`。可用重复的 `--arg 字段=文本` 或 `--json 对象` 补充固定参数，嵌套字段用点分隔，同一字段只赋值一次。授权输入与业务管道分开。
- 例如提交消息已在文件中，完成内容审核和联网授权核对后，用 `dev-toolkits-cli call check_commit_message --stdin message < "$file"` 原样送检。该检查可能联网，须核对最终 `passed`。
- 退出码 0 时直接读标准输出的 JSON 业务对象并核对 `ok`、`passed`、`status` 等实际结果。退出码 2 表示参数或输入错误，1 表示执行或输出错误，检查标准错误中的错误码。多轮草稿见「运行交互式脚本和命令」。

## 使用 MCP Server 的规范

### 选择服务和工具

- 用 `mcp-client-cli registry list` 查服务 ID。首次使用或配置变化时，用 `registry get <ID>` 核对候选项的启动程序 `result.config.command`，不要回显环境变量或敏感参数。只复用指向目标程序的登记项。没有匹配项时，直接用可信程序的绝对路径，无需修改登记。
- Dev Toolkits 用 `dev-toolkits-mcp-server-cli` 无参数启动 stdio，默认 ID 与程序同名。自定义 ID 也须指向该程序。可用 `command -v dev-toolkits-mcp-server-cli` 定位本机程序。不要把纯本地 CLI 登记为 MCP 服务。
- 先用 `server info <服务>` 确认身份。Dev Toolkits 的 `result.serverInfo.name` 必须是 `dev-toolkits-mcp-server-cli`。名称不符时停止使用该服务，即使版本和工具名相同。后续 `request <服务> <方法>` 和 `call <服务> <工具名>` 沿用核实过的同一 ID 或绝对路径。详细参数、会话与分页见 `local-mcp-tools`。
- 复用有效描述。未知工具查 `tools/list`，已知名称但缺参数定义时查 `tools/schema`。核对 `ok`、`result.isError` 和 `result.structuredContent` 或 `result.content` 中的实际结果。`outcome_unknown` 先回读现场再决定是否重试。

### 用 Shell 管道构造 MCP 工具参数

- 通过客户端调用已核实的服务。把参数对象送给 `mcp-client-cli call <服务> <工具名> --stdin`，不要直接向 stdio 服务进程写业务文本。`--stdin` 不带字段名，不包 `arguments` 或 JSON-RPC 外层，与 `--json`、`--file`、`--arg` 互斥。少量固定文本可单独用 `--arg 名称 值`。
- 客户端成功后按工具 Schema 读取业务结果。复用时只提取所需字段，失败时保留错误码、原因和已发生的操作。不要把服务响应外层传给下一工具。

### 按需读取 Skill（SEP-2640）

先在服务信息中核对协议版本 `2026-07-28`、`resources` 和 `extensions["io.modelcontextprotocol/skills"]`。以下方法均通过 `request <服务> <方法>` 调用。

1. 按来源服务和入口 URI 复用 `ttlMs` 和 `cacheScope` 允许的清单。缺少有效条目时，已知入口用 `skills/get --json '{"uri":"skill://local-mcp-tools/SKILL.md"}'`，未知入口用 `skills/list` 按名称和描述选择。
2. 用 `resources/read --json '{"uri":"skill://local-mcp-tools/SKILL.md"}'` 读取正文。核对原始字节数、SHA-256 和入口 YAML 元数据。Dev Toolkits 的相对链接从当前文件所在目录解析，去掉锚点后只向同一服务读取该 Skill 清单中的 URI。
3. 仅在需要浏览且扩展声明 `directoryRead: true` 时用 `resources/directory/read`，目录 `uri` 末尾不加斜杠。发现或读取不代表安装、启用、执行或授权。

## 使用工具调用 OpenAI API 的授权

用户明确授权 Code Agent 通过本地 MCP Server 和 CLI 程序提供的方法，将完成当前任务所需的最少项目内容（如源码片段、文档、Git 差异和测试输出）发送至已配置的 OpenAI API 端点。授权涵盖输入审核和业务请求，无需逐次确认。

MCP Server 和 CLI 两种入口都须遵守用户对外发的具体限制、宿主审批和工具的输入审核要求。不得将密钥、令牌等凭据作为项目内容发送。上述授权不涵盖自行直接调用 API 或向其他外部服务发送项目内容。

## 代码测试规范

覆盖关键函数、跨函数业务流程及受影响的错误路径。保留必要的输入校验和错误处理，避免无实际风险依据的防御逻辑和仅为提高覆盖率增加的测试。

## Git 提交：一份草稿贯穿检查和提交

- 已有完整消息时跳过起草。否则让 `generate_git_commit_message` 自行读取暂存差异，默认只传 `repo_path`。已核实路径时可加布尔值 `compact=true`，用路径数代替重复清单。它只精简回执，不缩减模型输入。不要再生成差异、模板、路径列表、提交正文或指纹。
- 起草和消息检查可能联网，提交会写仓库。按 `hooks/git-commit.md` 核对入口、授权和每步状态。候选及 `review_notes` 只展示一次。保留 JSON 编码，避免用 `$(jq -r …)` 解码消息丢失末尾换行。检查回执只给出结论，提交仍取同一份已审阅的草稿。

### 纯 CLI：复用审阅库的输出

以下是整文件分批脚本的**主体片段**，不能单独执行。按 Hook 在可信本地脚本中启用 `set -euo pipefail`，加载 `git-repository-workflows/scripts/commit-review.sh` 并通过 `review_start`。各 `review_*` 函数在当前 Shell 顶层独立执行，不能放进管道、条件或子 Shell。授权由审阅库从终端读取。复用库中的校验，不重写 Git 和 jq 逻辑。

```bash
# 本批仓库参数只定义一次，路径数组直接取自已审阅清单
repo_arg=(--arg "repo_path=$CR_REPO")
staged=$(printf '%s\n' "$CR_PATHS" | dev-toolkits-cli call stage_repository_paths "${repo_arg[@]}" --stdin-json paths)
review_staged "$staged"

# 核实暂存内容和外发授权，再检查分支
diff_check=$(dev-toolkits-cli call check_staged_changes "${repo_arg[@]}")
review_diff "$diff_check"
branch_check=$(dev-toolkits-cli call check_branch_names "${repo_arg[@]}")
review_branch "$branch_check"

# 审阅库检查草稿和快照，生成 CR_MESSAGE 和 CR_PAYLOAD
draft=$(dev-toolkits-cli call generate_git_commit_message "${repo_arg[@]}" --json '{"compact":true}')
review_draft "$draft"

# 仅传 JSON 字符串，不传仓库路径，也不重新拼接标题和正文
checked=$(printf '%s\n' "$CR_MESSAGE" | dev-toolkits-cli call check_commit_message --stdin-json message)
review_message "$checked"

# 确认通过且获准提交后，复用原消息和原快照
result=$(printf '%s\n' "$CR_PAYLOAD" | dev-toolkits-cli call commit_repository_changes "${repo_arg[@]}" --json -)
review_result "$result"
```

### MCP：从同一次起草回执提取两个对象

以下片段须分步审阅，启用 `set -euo pipefail`。外层 `ok=true` 只说明 MCP 调用成功，例如空暂存区仍会返回业务错误 `no_staged_changes`。在同一 Bash 进程中复用已核实的服务 `server` 和仓库绝对路径 `repo`。跨终端调用时用任务私有文件保存 JSON，后续用 `<` 读取，不复制回对话。

```bash
# 路径、差异、分支检查和外发授权已通过，仅请求精简回执
client=(mcp-client-cli call "$server")
input=$(jq -nec --arg repo "$repo" '
  # compact 是布尔值
  {repo_path:$repo, compact:true}
')
draft=$(printf '%s\n' "$input" | "${client[@]}" generate_git_commit_message --stdin | jq -ec '
  # 保留整份业务草稿用于审阅，拒绝不可采用的结果
  if .ok == true and .result.isError != true then .result.structuredContent
  else error(.error.code // "起草调用失败") end |
  if .ok == true and .adoptable == true then .
  else error(.error_code // "草稿不可采用，核实缺失事实") end')
```

核对 `staged_path_count`、消息和审阅提示，将 `snapshot` 的 `branch`、`head_oid`、`staged_sha256` 与已审阅状态比对。确认可外发后再检查消息。

```bash
# 只发送原消息，不重写正文，不把整个草稿交给检查工具
input=$(jq -ec '
  # 保留 JSON 编码和末尾换行
  {message}
' <<< "$draft")
printf '%s\n' "$input" | "${client[@]}" check_commit_message --stdin | jq -e '
  # 同时检查客户端、工具和最终业务结论
  .ok == true and .result.isError != true and .result.structuredContent.passed == true'
```

检查通过后，另行核实提交授权、消息和快照均未改变，才可执行提交片段。

```bash
# 从原草稿取值，检查工具的回执不能替代快照
input=$(jq -ec --arg repo "$repo" '
  # 仅改字段名，保留完整快照
  {repo_path:$repo, message, expected_snapshot:.snapshot}
' <<< "$draft")
result=$(printf '%s\n' "$input" | "${client[@]}" commit_repository_changes --stdin)
```

输入准备失败立即停止。消息变化须重检，快照变化须重审并重新起草。提交后核对业务层的 `committed`、`ok` 和实际仓库状态。`committed=true` 但 `ok=false` 表示已提交、回读不全，禁止直接重试。

### 离线只读：直接串接两个工具

在仓库根目录按分支查找唯一工作树，再检查其暂存区空白错误。只返回检查结论，不复制路径。此预检不代替提交时的批次审阅。

```bash
/opt/homebrew/bin/bash -s -- 'main' <<'BASH'
# 取工作树清单，任一段失败都不采信结果
set -o pipefail
dev-toolkits-cli call list_repository_worktrees --arg "repo_path=$PWD" |
  jq -ec --arg branch "$1" '
    # 只传唯一匹配的绝对路径
    if .ok != true then error(.error // "工作树查询失败") else .worktrees end |
    map(select(.branch == $branch)) |
    if length == 1 then {repo_path:.[0].path} else error("未唯一匹配分支") end
  ' |
  dev-toolkits-cli call check_staged_changes --json - |
  jq -ec '
    # 此工具的业务结论为 passed
    if .passed == true then {passed} else error(.error // .diagnostics[0] // "暂存检查失败") end'
BASH
```

## 运行 Shell 命令的规范

### 命令权限与副作用

- 从首次查询起，核对目标主机、工作目录、命令、参数、辅助程序、输入来源与宿主权限。使用 `shell-commands-and-runtimes` 时按 `hooks/environment.md` 检查前提，失败时按 `hooks/recovery.md` 恢复，交付前按 `hooks/completion.md` 核对结果。具体执行规则以本文为准。
- 只读查询也可能联网。Git 的 `fetch`、索引、引用和配置更新会写入本地。用 `stage_repository_paths` 暂存指定路径，用 `commit_repository_changes` 提交。`check_staged_changes` 接收仓库绝对根路径 `repo_path`，只检查暂存内容的空白问题，项目测试另行执行。
- 仅工具缺少能力时才在授权范围内等效补足，保留原有检查。遇到拒绝、失败或结果不明时先核实现场。仓库要求与上层限制冲突时说明冲突，不自动修改全局配置。源码验证和已安装服务的重载分别核实。

### 选择解释器

- **本机内联命令**。Agent 自用和交给用户粘贴的命令，包括首次读取和一次性 here-document，使用 Homebrew Bash 5.x（`/opt/homebrew/bin/bash`）。终端工具有 `shell` 参数时也设为该路径。Zsh 仅作启动器。用 `/opt/homebrew/bin/bash --version` 核对版本，使用依赖小版本的特性前确认支持。用户明确指定其他 Shell 时遵从用户要求。
- **脚本文件**。由 Agent 在实际运行环境中探测 Bash 并选择下述版本。容器或远端任务在目标环境内探测，不能沿用宿主机的结果。
- **已有脚本**。遵守项目约定和 shebang。Zsh 脚本核实本机 5.9 兼容性，不擅自升级或改写。容器和远端的通用命令优先用 `sh`，仅在确认目标解释器及版本后使用专属语法。需要 Bash 的文件按下节选版，不用 `sh` 强行执行。

### 生成和运行双版本 Bash 脚本

每次生成 Bash 脚本文件都要同时提供两个版本，包括临时落盘的脚本。直接内联执行且不生成文件的命令无需另写兼容版。

1. **先写现代版**。沿用原名，如 `export.sh`，使用 `#!/usr/bin/env bash`。充分利用 Bash 4.0 以来直至最新稳定版的语法和内建命令。按数据含义选择结构，例如用关联数组表达键值映射、用 `mapfile` 读取清单、用具名函数划分操作。优先保证可读性、结构清晰和语义明确。按实际使用的特性在文件头注明最低 Bash 主、次版本，不能一律标成 4.0。
2. **再派生兼容版**。以写好的现代版为准，逐项将高版本特性改写为 Bash 3.2 支持的等价写法。保留现代版，在同目录的扩展名前加 `_compatible`，如 `export_compatible.sh`。无扩展名时直接追加，如 `export_compatible`。兼容版使用 `#!/bin/bash`，可独立运行，不依赖现代版。后续修改也按此顺序同步两版。
3. **由 Agent 选版**。检查 `command -v bash`、`/opt/homebrew/bin/bash`、`/usr/local/bin/bash` 和 `/bin/bash` 等可执行路径。分别用候选解释器读取自身的 `BASH_VERSINFO`，按主、次版本数值比较。优先用满足现代版最低要求的 Bash 运行原名脚本。若均不满足，使用可用的 Bash 3.2 或更高版本运行兼容版。均不可用时停止并说明原因。显式执行 `"$bash_path" "$script_path" "${args[@]}"`，不得因业务执行失败而换版重跑。
4. **验证两版一致性**。分别用对应解释器执行 `-n` 检查，在隔离环境用相同输入核对参数、标准输出、标准错误、退出状态和副作用。不要重复执行真实写入。缺少真实 Bash 3.2 时说明验证范围，不能把新版的语法检查当作 3.2 实测。

### Bash 命令写法

将下方格式的完整命令直接传给 `cmd`，即使只有一行也不再套 `-c`、`eval` 或外层引号。

```bash
/opt/homebrew/bin/bash -s -- 'AGENTS.md' <<'BASH'
# 输出一级、二级标题及原始行号，保留 grep 的无匹配和读取错误状态
grep -nE '^#{1,2} ' -- "${1:?缺少指令文件路径}"
BASH
```

- `<<'BASH'` 阻止外层展开。结束标记 `BASH` 顶格独占一行。`-s --` 后的首个参数是 `"$1"`，无需为 `$0` 占位。动态数据逐项引用，不能拼成代码。
- here-document 已占用标准输入。业务命令从文件、内部管道或独立的 here-document 读取数据。需接收外部管道时，若需临时落盘，按双版本规则生成和选用脚本。

### 运行交互式脚本和命令

需要多轮输入时只启动一次。例如用 `exec_command` 启动，保留返回的 `session_id`，用 `write_stdin` 向同一进程续写。每轮先读完整提示或响应，再决定下一步。暂无输出时用空 `chars` 继续读取，不重复发送。进程退出后检查退出码，不再向旧会话写入。

- **人工交互**。菜单或确认提示需要终端时启用 PTY（如 `tty=true`）。需要本人确认或输入凭据时交还终端，无法交还时暂停该步骤，不能用 `yes`、预填答案或业务管道代答。程序明确读 `/dev/tty` 时须有可用的控制终端，仅重定向标准输入无效。
- **程序交互**。逐行 JSON 协议优先用可持续写入的管道。宿主只有启用 PTY 才能续写时，区分输入回显与真实响应。长请求用 `coproc` 管道收发，避免终端截断或回显敏感内容。不要把标准错误混入 JSON。
- **内联启动**。here-document 会占用标准输入。先用 `3<&0` 保存宿主输入，再用 `<&3 3<&-` 恢复给交互程序。启动器无后续步骤时用 `exec`。启动交互脚本文件时，先按双版本规则选定解释器和脚本，在下例 `-s --` 后依次传入两者的绝对路径和脚本参数，将最后一条命令换为 `exec "$1" "$2" "${@:3}" <&3 3<&-`。

```bash
/opt/homebrew/bin/bash -s -- 3<&0 <<'BASH'
# 保留同一个 CLI 进程，后续每轮从宿主接收一行 JSON
exec dev-toolkits-cli session <&3 3<&-
BASH
```

**Issue / PR 草稿**按 `local-cli-tools/references/drafts.md` 操作。纯 CLI 每行收发一个 JSON 对象。MCP 则用 `mcp-client-cli session open "$server"`，在相同服务和注册表上用 `call "$server" 工具名 --session "$id" --stdin`，结束时用 `session close`。终端、MCP 连接和草稿的 ID 不通用。

#### 用 coproc 和 jq 增量修订 Issue / PR

下例在本机用 Bash 5.x 替代上面的直接启动方式。先核实外发授权和输入文件。首参数选 `issue` 或 `pr`，第二个是事实文件。每轮读完摘要后用 `write_stdin` 发送一行，路径含空格也不加引号。起草和修订会联网，先确认增量文件可外发。

- 首轮启动前确认已在进程环境中配置 `OPENAI_API_KEY` 和 `OPENAI_BASE_URL`。不要把凭据写进事实文件、命令参数或日志。
- Issue 写明复现步骤、实际与预期行为。PR 写明关联 Issue、变更范围、已验证和未验证的内容。此例只发送文本，不会自动读取 Git。若回执要求比较范围，在本地核对 base、head、合并基点、提交清单和完整补丁，审阅并确认可外发后用 `facts 范围.txt` 补入。无法外发时停止，不用反馈代替证据。
- `facts 补证.txt` 只追加新事实，`feedback 意见.txt` 只传修改要求。每次先审阅文件，不重传旧稿。短稿缺事实时用 `facts`。
- `missing_facts` 表示还要补证，版本 0 也可能是有效草稿。用最新回执的版本继续。只有 `adoptable=true` 才审阅候选，核对 `review_notes` 和引用的事实。
- `get` 回读。版本冲突或结果不明时先回读核实，禁止盲重发。进程退出或过期后旧 ID 失效。
- 在输出的私有目录审阅 `reply.json` 中的候选和提示。核对事实、审阅提示及 PR 的 Issue 关联后发 `save`，放弃用 `quit`。定稿只提取一次，核实后将 `title.txt` 和 `body.md` 的绝对路径作为 `title_file`、`body_file` 复用。发布须另有明确授权。用完清理任务副本。

```bash
/opt/homebrew/bin/bash -s -- issue facts.txt 3<&0 <<'BASH'
# 长文本走协程管道，终端只传短指令
set -euo pipefail
umask 077
# 先检查启动参数和配置，不打印凭据
[[ $# == 2 && ( $1 == issue || $1 == pr ) && -f $2 && -r $2 && -s $2 ]] || exit 2
: "${OPENAI_API_KEY:?缺少 API Key}" "${OPENAI_BASE_URL:?缺少服务地址}"
dir=$(mktemp -d "${TMPDIR:-/tmp}/draft.XXXXXXXX")
printf '审阅目录 %s\n' "$dir"
coproc dev-toolkits-cli session
pid=$COPROC_PID
writer=${COPROC[1]}
reader=${COPROC[0]}

# 在父 Shell 中一问一答，标准错误独立保留
exchange() {
  printf '%s\n' "$1" >&"$writer"
  IFS= read -r -u "$reader" reply
}
state='{}'
kind=$1
send_round() {
  # 版本来自回执，长文本只读取本轮文件
  request=$(jq -ec --arg op "$1" --arg kind "$kind" --arg id "draft-$EPOCHREALTIME" --rawfile text "$2" '
    # 回读只需草稿 ID，revision 保持数字类型
    if $op == "get" then {tool:"get_issue_pr_draft", arguments:{draft_session_id} }
    else
      (if $op == "start" then {draft:{kind:$kind, facts:$text} }
       else {draft_session_id, expected_revision:.revision, ($op):$text} end) as $args |
      {tool:(if $op == "start" then "start_issue_pr_draft" else "revise_issue_pr_draft" end),
       arguments:{request:($args + {request_id:$id})} }
    end' <<< "$state")
  exchange "$request"
  # 回执留在本地，冲突时保留已有 ID；缺证也可能推进版本
  printf '%s\n' "$reply" > "$dir/reply.json"
  jq -c '
    # 只回显本轮决策所需字段
    (.result // .) as $draft |
    {revision, status, error_code:(.error_code // $draft.error_code),
     missing_facts:(.missing_facts // $draft.missing_facts // []),
     adoptable:($draft.adoptable == true)} |
    with_entries(select(.value != null and .value != []))
  ' <<< "$reply"
  state=$(jq -ec --argjson old "$state" '
    # 不自行递增版本
    if .draft_session_id and .revision != null then {draft_session_id,revision}
    elif $old.draft_session_id then $old else error("未建立草稿") end
  ' <<< "$reply")
}
send_round start "$2"
# 错误指令只提示，保留当前会话
while read -r action file <&3
do
  case "$action" in
    facts|feedback)
      if [[ -f $file && -r $file && -s $file ]]
      then
        send_round "$action" "$file"
        continue
      fi ;;
    get)
      send_round get /dev/null
      continue ;;
    quit) break ;;
    save)
      # 回读结果多一层 result，拒绝未通过或处理中的候选
      if candidate=$(jq -ec '
        # 取已审阅的同一版标题和正文
        select(.ok == true and (.status // "idle") == "idle") |
        (.result // .) | select(.ok == true and .adoptable == true) | .candidate |
        select((.title | test("^[^\\r\\n]+$")) and (.content | test("\\S")))
      ' <<< "$reply")
      then
        jq -ej '
          # 标题不附加换行
          .title
        ' <<< "$candidate" > "$dir/title.txt"
        jq -ej '
          # 保留 Markdown 正文原有换行
          .content
        ' <<< "$candidate" > "$dir/body.md"
        break
      fi ;;
  esac
  printf '请检查指令、输入文件或草稿状态\n' >&2
done
# 先释放草稿，再关闭协程写端并等待退出
request=$(jq -ec '
  # 关闭请求只需草稿 ID
  {tool:"close_issue_pr_draft",arguments:{draft_session_id} }
' <<< "$state")
exchange "$request"
jq -e '
  # 确认已释放
  .ok == true and .status == "closed"
' <<< "$reply" >/dev/null
exec {writer}>&-
wait "$pid"
BASH
```

### 注释与审计

- 每条命令都须事前说明，并在正文中用中文注释交代目的和范围，包括只读查询和环境探测。解释影响结果的参数和分支，写入或删除时注明对象，避免泄露敏感信息。
- 逐层注释，即使内嵌代码只有一个表达式。Bash 和 Python 用 `#`，JavaScript 用 `//`。每个 jq 过滤器在单引号内先写 `#` 注释，另起一行写表达式。语言不支持注释时在调用处说明。
- 使用真实换行，避免注释截断续行或混入数据。执行或展示前检查各层引号、注释和换行。实测时核对输出和退出状态，交付时复用已验证的命令原文。

### 用管道和中间文件传递大段参数

- 离线只读管道启用 `set -o pipefail`。需要分段诊断时，在管道后立即用 `status=("$?" "${PIPESTATUS[@]}")` 同时保存整体和各段状态。失败时不采信下游输出。需要时间戳时用 Bash 5.0 的 `$EPOCHREALTIME`，诊断写到标准错误。
- 需要审阅、编辑或跨命令复用时，把结果保存到任务专用文件。还要同时统计时可用 `tee "$result"` 保存数据并交给只读下游。先核对各段状态、业务结果和内容完整性。不要用进程替换隐藏上游失败。
- 下游会写入或联网时，分开执行。先核实范围、授权和文件内容，确认来源未变化，再用 `<` 或文件参数送入同一份已核实的数据。失败或结果不明时停止。`pipefail` 不能阻止下游提前执行。
- 仅回显所需标识、数量和异常。不要重复输出完整请求和响应。用后清理本次创建且无需保留的临时文件。

下例需要在失败后取值，不启用自动失败退出。下游写入或联网前，必须先独立核实上游完整成功。

```bash
/opt/homebrew/bin/bash -s -- 'a b' 'c|d' <<'BASH'
# 按参数逐行输出并计数，不将数据拼成代码
set -o pipefail
printf '%s\n' "$@" | wc -l
# 在任何其他命令前将整体和两段状态一次性保存
rc=("$?" "${PIPESTATUS[@]}")
printf '整体=%s 输出=%s 计数=%s\n' "${rc[0]}" "${rc[1]}" "${rc[2]}" >&2
exit "${rc[0]}"
BASH
```
### 按任务选择写法

优先让读者直接看出数据和操作。简单筛选用 `grep`，多项参数用 `"${args[@]}"`，按键查找用 `declare -A`。只在复用逻辑、隔离状态或为复杂步骤命名时提取函数。

- **校验选项**时，Bash 4.1 起可用 `[[ $format == @(json|jsonl) ]]`。需要忽略大小写时，5.1 起可先用 `format=${1@L}` 统一小写。
- **等待任一后台任务**可用 Bash 4.3 的 `wait -n`。需要识别任务时，5.1 起用 `wait -n -p finished_pid`，保存退出状态并确认取得 PID 后再关联任务。
- **读取小型文本清单**用 Bash 4.0 的 `mapfile -t paths < "$file"`。路径可含换行时用 4.4 的 NUL 分隔方式。Bash 3.2 兼容版用 `while IFS= read -r` 循环，NUL 分隔时加 `-d ''`。

要在同一 Bash 进程多次使用暂存路径时，用 Bash 4.2 的 `lastpipe` 让末段 `mapfile` 填充当前 Shell 的数组（非交互且关闭作业控制）。只转发一次时直接用管道。下例用负下标读取末项，Bash 5.2 的 `%.80Q` 只限制预览长度。

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 只读取暂存路径，保留空格和换行，Git 失败时丢弃部分结果
set -o pipefail
shopt -s lastpipe
if ! git diff --cached --name-only -z | mapfile -d '' -t paths
then
  exit 1
fi
# 空清单只报告数量
printf '路径数=%d\n' "${#paths[@]}"
if (( ${#paths[@]} ))
then
  printf '末项预览=%.80Q\n' "${paths[-1]}"
fi
BASH
```

**命令替换**默认用 `$(command)` 隔离状态。需要保留当前 Shell 的修改时，Bash 5.3 起可用 `${ command; }` 捕获标准输出并去掉末尾换行。若函数通过 `REPLY` 返回数据，用 `${| command; }` 保留尾随换行，标准输出仍传给调用方。

**查找最新日志**时，Bash 5.3 起可用 `GLOBSORT` 按修改时间倒序展开路径，跳过目录，无需解析 `ls` 输出。

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 忽略未匹配的模式和以 .log 结尾的目录
shopt -s nullglob
GLOBSORT=-mtime
for path in ./*.log
do
  if [[ -f $path ]]
  then
    printf '最新日志=%s\n' "${path@Q}"
    exit 0
  fi
done
printf '当前目录没有日志文件\n' >&2
exit 1
BASH
```

### 在终端运行 JavaScript 和 Python

先核对项目根、运行时版本、模块类型和依赖。JavaScript 示例使用 Node.js，执行遵循项目配置。Python 用已确认的项目解释器或项目约定的 `uv run -- python`。兼容 Python 3.14 且无其他要求的独立任务可用 uv 托管环境。

在带注释的 Bash 正文内用独立的 here-document 传入固定源码，`"$@"` 逐项转发数据。下例假定已确认使用 `python3` 和 `node`。

- Python 用 `python -` 或 `python -c`，从 `sys.argv[1:]` 读取参数。uv 的 `--` 放在 Python 命令前。
- Node.js 用 `node -`，从 `process.argv[2]` 读取首个参数。用 `node -e` 时在参数前加 `--`，首个参数在 `process.argv[1]`。
- 业务需另读标准输入时用脚本文件或带注释的 `-c`、`-e` 内联代码。长期使用时按项目约定交付并验证脚本，用目标解释器验证。

```bash
/opt/homebrew/bin/bash -s -- 'docs/my file.txt' 'src/main.py' <<'BASH'
# 将每个路径作为独立参数传给 Python，保留空格
python3 - "$@" <<'PY'
# 只提取文件名，不访问文件系统
import sys
from pathlib import PurePath
for path in sys.argv[1:]:
    print(PurePath(path).name)
PY
BASH

/opt/homebrew/bin/bash -s -- 'docs/my file.txt' 'src/main.py' <<'BASH'
# 将每个路径作为独立参数传给 Node.js，保留空格
node - "$@" <<'JS'
// 跳过解释器和标准输入标记，只提取文件名
const { basename } = require("node:path");
for (const path of process.argv.slice(2)) {
  console.log(basename(path));
}
JS
BASH
```

## Python 环境与执行

### 选择环境

1. 核对用户和项目指定的环境、解释器、`.python-version`、`requires-python`、PEP 723 元数据和依赖。冲突时报告具体要求，不提高最低版本或静默切换。禁止向全局解释器安装依赖。
2. 从当前任务目录向上核实可发现的 `pyproject.toml`。单项目以实际项目根为准。uv 工作区查 `[tool.uv.workspace]` 的 `members` 和 `exclude`，独立项目和排除目录分别处理。Git 根目录不一定是项目根。
3. 核实已激活环境、`UV_PROJECT_ENVIRONMENT`、`sys.prefix` 和 `sys.executable`。不要用 `--active`、`--isolated` 或 `--no-project` 绕过项目环境。`--managed-python` 不覆盖明确指定的解释器。

### 使用项目环境

- 在已核实的根目录复用兼容的 `.venv`。未指定其他管理方式时默认使用 uv，仅在环境缺失时创建。路径占用或版本不兼容时先停止，禁止自动清空或重建。
- 工作区所有成员共用根环境，所选版本须兼容全部成员。在根目录用 `uv run --package <成员名>` 选择成员。按锁定策略用 `uv sync` 或 `uv run` 同步依赖。
- 运行和测试使用项目解释器。需要路径时用 `.venv/bin/python`，Windows 用 `.venv\Scripts\python.exe`。明确要求独立运行的 PEP 723 脚本按元数据隔离。

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 仅在已核实的项目根目录缺少虚拟环境时创建
uv venv .venv
BASH
```

### 无项目时执行

没有适用项目且未指定其他管理方式时用 uv。默认选择托管的 CPython 3.14，版本文件或脚本约束优先。不要默认用 Conda、Homebrew 或全局解释器。uv 可能自动下载缺失版本，禁止下载时加 `--no-python-downloads`。

```bash
/opt/homebrew/bin/bash -s -- 'script.py' 'arg1' <<'BASH'
# 独立脚本没有额外约束且兼容默认版本时使用
uv run --no-project --managed-python --python 3.14 -- "$@"
BASH
```

| 场景 | 调整 |
|---|---|
| PEP 723 脚本 | 由 uv 按元数据隔离，省略 `--no-project`。约束排除 3.14 时去掉默认版本参数。 |
| 临时依赖 | 在 `--` 前重复 `--with` 或用 `--with-requirements`。复用脚本优先声明依赖。 |
| 运行模块 | 将 `--` 后的脚本换为 `python -m <模块名>` 及参数。内联代码见[终端传参](#在终端运行-javascript-和-python)。 |

`--no-project` 不保证排除已激活或父目录中的虚拟环境，仍须核实实际解释器。

### 代码格式化与静态检查

仅使用项目指定的格式化工具，禁止手工编辑或用补丁调整格式。按项目约定将 Ruff 和 ty 加入开发依赖并同步锁文件。记录运行目录、路径和检查范围。用 `ruff format` 格式化指定文件，避免改写无关源码。以下为 uv 项目 `dev` 组的只读检查，其他管理器在已确认的项目环境内运行同一组工具。

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 从项目根依次检查格式、规则和类型
set -e
uv run --group dev -- ruff format --check
uv run --group dev -- ruff check --no-fix
uv run --group dev -- ty check
BASH
```

按项目最低版本设置 `pyproject.toml`，沿用已有规则及排除范围。以下为 Python 3.11 示例。独立配置见 [Ruff](https://docs.astral.sh/ruff/configuration/) 和 [ty](https://docs.astral.sh/ty/configuration/)。

```toml
[tool.ruff]
target-version = "py311"
line-length = 88
include = ["*.py", "*.pyi", "*.pyw"]

[tool.ruff.lint]
select = ["E4", "E7", "E9", "F"]

[tool.ty.environment]
python-version = "3.11"
```

### Modal 代理依赖

仅当本地环境需要通过代理访问 Modal 平台，且正在安装、添加、升级或修复该依赖时适用。

1. 声明 `modal[api-proxy-support]`。已有普通 `modal` 声明时替换它，保留兼容版本约束，不重复声明。升级仍保留 extra。
2. 依照目标包的管理器执行。在 uv 项目中用下例，升级时加 `--upgrade`。只有明确由 pip 管理的项目环境才用其安装方式。Shell 中保留包名引号。

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 在确认的 uv 项目根添加包含代理支持的依赖
uv add 'modal[api-proxy-support]'
BASH
```

3. 核实声明和锁文件，使用实际环境导入 Modal。导入成功只证明包可加载。失败时核对安装命令、解释器与代理设置，不移除 extra 或擅改代理。

## Node.js 格式化与静态检查

### 确认项目

1. 核对 `package.json`、workspace 成员、模块类型、Node.js 版本、包管理器和锁文件。沿用项目的运行目录、脚本和锁定策略。
2. 使用项目 Prettier 处理格式，ESLint 检查规则，TypeScript 另跑类型检查。记录运行范围和命令，检查失败先核对版本与开发依赖。

### 配置开发工具

已有配置时只补缺项。以下为 npm 项目示例，先核实 [ESLint 运行时](https://eslint.org/docs/latest/use/getting-started#prerequisites)和 [typescript-eslint 兼容性](https://typescript-eslint.io/users/dependency-versions/)。ESLint 10 示例适用于 Node.js 20.19+（20.x）、22.13+（22.x）或 24+。

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 在已获准配置的 npm 项目中添加开发依赖并更新锁文件
set -e
npm install --save-dev eslint@10 @eslint/js@10 globals eslint-config-prettier
npm install --save-dev --save-exact prettier@3
BASH
```

TypeScript 项目按需补充兼容的 `typescript` 与 `typescript-eslint`，保留已有编译器版本。将下列脚本合并到 `package.json`。单一配置的 TypeScript 项目可加 `"typecheck": "tsc --noEmit --project tsconfig.json"`，项目引用和框架沿用现有入口。

```json
{
  "scripts": {
    "format": "prettier --write .",
    "format:check": "prettier --check .",
    "lint": "eslint ."
  }
}
```

#### ESLint

以下为 `eslint.config.mjs` 混合项目示例。纯 JavaScript 项目移除 `typescript-eslint` 导入、TypeScript 规则块以及首组文件中的 TypeScript 后缀。`.js` 默认按模块处理，CommonJS 项目按文件指定 `sourceType`。浏览器、框架和测试环境分别设置全局变量。将 `eslint-config-prettier` 放在规则之后。

```javascript
// 按文件类型配置规则，最后关闭与格式化冲突的检查
import js from "@eslint/js";
import prettier from "eslint-config-prettier/flat";
import { defineConfig, globalIgnores } from "eslint/config";
import globals from "globals";
import tseslint from "typescript-eslint";

export default defineConfig(
  globalIgnores(["**/dist/", "**/build/", "**/coverage/"]),
  {
    files: ["**/*.{js,mjs,cjs,ts,mts,cts,tsx}"],
    extends: [js.configs.recommended],
    languageOptions: { globals: globals.nodeBuiltin },
  },
  {
    files: ["**/*.{ts,mts,cts,tsx}"],
    extends: [tseslint.configs.recommended],
  },
  prettier,
);
```

#### Prettier

在已有配置或 `.prettierrc.json` 中沿用项目风格。在 `.prettierignore` 排除构建产物、覆盖率和锁文件，ESLint 忽略项独立维护。参见 [Prettier 配置](https://prettier.io/docs/configuration)。

### 运行检查

`format` 会写入所有未忽略的匹配文件。仅改指定文件时直接向已安装的 Prettier 传路径，不向已有 `.` 的脚本追加参数。

```bash
/opt/homebrew/bin/bash -s -- 'src/path with spaces.ts' <<'BASH'
# 将示例路径替换为本次允许格式化的文件
npm exec -- prettier --write -- "$@"
BASH
```

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 使用项目脚本只检查格式与规则
set -e
npm run format:check
npm run lint
BASH
```

TypeScript 项目还要运行已核实的类型检查脚本。
