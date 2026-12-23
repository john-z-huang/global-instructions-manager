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

- [Dev Toolkits](https://github.com/john-z-huang/dev-toolkits) 的八个子 Skill 默认安装在 `~/.agents/skills/dev-agent-toolkit/<skill-name>/`。父级 `SKILL.md` 仅提供简介和已安装子项的导航。按任务直接读取一个或多个子目录的 `SKILL.md`，无需先读父级。只查对应子目录中相关的 Hook 和参考文件，复用已加载且有效的内容。
- 发行包 `dev-toolkits-cli` 同时提供纯本地 CLI 和 MCP Server CLI，二者共用工具名、方法参数、业务结果和原有校验。遵守用户指定的入口。使用纯本地 CLI 时读 `local-cli-tools/SKILL.md`。通过 MCP 客户端调用、发现资源或管理服务时读 `local-mcp-tools/SKILL.md`。两种入口都支持 Shell 管道，按所选入口的规则传参。按需叠加业务 Skill。
- 编写、审计或执行 Git 提交命令时读 `git-repository-workflows/SKILL.md` 和 `hooks/git-commit.md`。使用纯 CLI 时同时读 `local-cli-tools/hooks/local-cli.md`。只要命令稿时不得执行其中的操作。委派给不能读文件的代理时随任务提供适用指令原文与必要的仓库事实，不提供参考答案。
- 分批时分别核对同仓库剩余改动、本批暂存范围和提交后的保留项。首次可能联网的调用前确认该入口的外发授权，包括分支检查。使用审阅时的分支、HEAD 和暂存指纹核对草稿及提交。回读不全时先确认提交是否发生，禁止直接重试。
- 区分入口与工具行为。按工具说明核实联网、写入和外发授权，离线任务只用在当前参数下不联网的方法。两个入口的进程内状态互不共享。发生拒绝、检查失败、部分成功或结果不明时不得改用另一入口重试，先核实现场。
- 管理 Dev Toolkits 的本地 Skill 时，默认只操作 `local-mcp-tools`，用 `--name` 选单项或 `--all` 选全部。`--target` 指定单个 Skill 的完整目录，不生成父级导航。安装前用 `--dry-run` 核对范围。`replace_directory` 表示安装会直接覆盖默认位置的旧版单体目录及其中的本地改动，不留备份。
- 本地安装与 MCP 服务端快照分别更新。缺少本地副本且允许使用 MCP 时，可通过 `dev-toolkits-mcp-server-cli` 查阅八个独立入口。入口 URI 为 `skill://<skill-name>/SKILL.md`，不含本地父目录名。

## CLI 与 MCP 共用的传参规则

**优先复用现有数据。** 按下游 Schema 从文件和上游输出取值，Agent 只写新增内容和转换逻辑。正文、差异、路径列表、快照和标识符在本地传递，不逐项抄回下一条命令。需要判断的内容仍须审阅。

| 输入 | 纯本地 CLI（`dev-toolkits-cli call`） | MCP 客户端（`mcp-client-cli call`） |
| --- | --- | --- |
| 一个文本字段 | `--stdin 字段`，从管道或 `< "$file"` 读取 | 用 `jq --rawfile` 读文件或 `jq -Rs` 读管道，组装对象后送入 `--stdin` |
| 一个 JSON 字段 | `--stdin-json 字段`，保留原类型 | 用 jq 提取或组装所需字段，保留数组、对象、布尔值和数字 |
| 完整参数对象 | `--json -` | `--stdin`，已有文件可用 `--file 路径` |

- 单个文件直接重定向，命令输出优先用管道。多个来源用 jq 一次组装，文本文件用 `--rawfile`，短字符串用 `--arg`，JSON 文件用 `--slurpfile`（结果是数组）。标准输入只读一次。
- 上游已返回 JSON 时，先核对成功标志，再投影下游需要的字段。例如用 `{message, expected_snapshot: .snapshot}` 复用已审阅的消息和快照。提取纯文本时用 `jq -j` 避免追加换行。不要用 `$(...)` 搬运正文，它会删除末尾换行。
- 仅离线只读且无需中途判断时直接串接。跨调用复用、写入或联网前，按「用管道和中间文件传递大段参数」先保存并核实输入。不要为复用数据切换用户指定的入口。

## 纯本地 CLI

- `dev-toolkits-cli` 直接调用工具，无需服务登记或 MCP 握手。工具名未知时用 `list`，已知名称但缺参数定义时用 `schema <工具名>`，执行用 `call <工具名>`。只在明确需要桥接时使用 `call_updated_local_mcp`，该工具本身会尝试启动 MCP 进程。
- 传管道数据前读 `local-cli-tools/hooks/local-cli.md`。可用重复的 `--arg 字段=文本` 或 `--json 对象` 补充固定参数，嵌套字段用点分隔，同一字段只赋值一次。授权输入与业务管道分开。
- 例如提交消息已在文件中，完成内容审核和联网授权核对后，用 `dev-toolkits-cli call check_commit_message --stdin message < "$file"` 原样送检。该检查可能联网，须核对最终 `passed`。
- 退出码 0 时直接读标准输出的 JSON 业务对象并核对 `ok`、`passed`、`status` 等实际结果。退出码 2 表示参数或输入错误，1 表示执行或输出错误，检查标准错误中的错误码。多轮草稿用同一 `session` 进程，逐行收发，读取上一轮结果再决定下一步。进程退出后草稿失效。

## 使用 MCP Server 的规范

### 选择服务和工具

- 用 `mcp-client-cli registry list` 查服务 ID。首次使用或配置变化时，用 `registry get <ID>` 核对候选项的启动程序 `result.config.command`，不要回显环境变量或敏感参数。只复用指向目标程序的登记项。没有匹配项时，直接用可信程序的绝对路径，无需修改登记。
- Dev Toolkits 用 `dev-toolkits-mcp-server-cli` 无参数启动 stdio，默认 ID 与程序同名。自定义 ID 也须指向该程序。可用 `command -v dev-toolkits-mcp-server-cli` 定位本机程序。不要把纯本地 CLI 登记为 MCP 服务。
- 先用 `server info <服务>` 确认身份。Dev Toolkits 的 `result.serverInfo.name` 必须是 `dev-toolkits-mcp-server-cli`。名称不符时停止使用该服务，即使版本和工具名相同。后续 `request <服务> <方法>` 和 `call <服务> <工具名>` 沿用核实过的同一 ID 或绝对路径。详细参数、会话与分页见 `local-mcp-tools`。
- 复用有效描述。未知工具查 `tools/list`，已知名称但缺参数定义时查 `tools/schema`。核对 `ok`、`result.isError` 和 `result.structuredContent` 或 `result.content` 中的实际结果。`outcome_unknown` 先回读现场再决定是否重试。

### 用 Shell 管道构造 MCP 工具参数

- 通过客户端调用已核实的服务。把参数对象送给 `mcp-client-cli call <服务> <工具名> --stdin`，不要直接向 stdio 服务进程写业务文本。`--stdin` 不带字段名，不包 `arguments` 或 JSON-RPC 外层，与 `--json`、`--file`、`--arg` 互斥。少量固定文本可单独用 `--arg 名称 值`。
- 客户端成功后按工具 Schema 读取业务结果。复用时只提取所需字段，失败时保留错误码、原因和已发生的操作。不要把服务响应外层传给下一工具。

**同一份输入只构造一次。** 实际生成命令时只保留所选入口，多个步骤共用的参数可存入数组，用 `"${call[@]}"` 展开。下面对照两种入口。在仓库根目录，`base.txt` 存放起点提交号，Git 提供终点。下例按首个参数选择一个入口，只读统计提交数。纯 CLI 用 `cli`，MCP 用 `mcp` 并在其后传入已核实的服务 ID 或路径。

```bash
/opt/homebrew/bin/bash -s -- cli <<'BASH'
# 用数组保留参数边界，两个入口共用下方的取数和校验逻辑
set -o pipefail
tool=summarize_git_commit_range
case "$1" in
  cli) call=(dev-toolkits-cli call "$tool" --json -) ;;
  mcp) call=(mcp-client-cli call "${2:?缺少服务}" "$tool" --stdin) ;;
  *) exit 2 ;;
esac
# 只去掉提交号的行尾，普通正文不做此处理
git rev-parse --verify HEAD |
  jq -Rsec --arg repo "$PWD" --rawfile base base.txt '
    # 将仓库路径、文件和上游输出组成一个参数对象
    {repo_path:$repo, base:($base | rtrimstr("\n")), head:rtrimstr("\n")} |
    select(.base != "" and .head != "")
  ' |
  "${call[@]}" |
  jq -ec --arg entry "$1" '
    # MCP 先检查客户端和工具状态，纯 CLI 已直接返回业务对象
    if $entry == "cli" then .
    elif .ok == true and .result.isError != true then .result.structuredContent
    else error(.error.code // "MCP 调用失败") end |
    if .ok == true and (.commits | type) == "array"
    then {count:(.commits | length)}
    else error(.error_code // "提交范围无效") end'
BASH
```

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

## 运行 Shell 命令的规范

### 选择解释器

- **本机直接执行时**，从首次读取起，Agent 自用和交给用户粘贴的命令、一次性临时脚本都用 Homebrew Bash 5.x（`/opt/homebrew/bin/bash`）。终端工具有 `shell` 参数时也设为该路径。Zsh 仅作启动器。用户指定其他 Shell 时遵从用户要求，容器或远端正文用目标环境的解释器。
- **核对版本时**，用 `/opt/homebrew/bin/bash --version` 查看完整版本。使用依赖小版本的特性前先确认支持，可复用已核实的结果。该命令可从 Zsh 直接运行。Agent 查询时仍按下方格式执行，不静默回退到系统 Bash。
- **项目留存或分发的 Bash 脚本**用 `#!/bin/bash`，兼容 macOS 系统 Bash 3.2。即使只试跑一次，也要改写高版本语法。在本机命令正文中先用 `/bin/bash -n script.sh` 检查语法，再用 `/bin/bash script.sh` 在可控输入下核对输出和退出状态。

### Bash 命令写法

将下方格式的完整命令直接传给 `cmd`，即使只有一行也不再套 `-c`、`eval` 或外层引号。

```bash
/opt/homebrew/bin/bash -s -- 'AGENTS.md' <<'BASH'
# 输出一级、二级标题及原始行号，保留 grep 的无匹配和读取错误状态
grep -nE '^#{1,2} ' -- "${1:?缺少指令文件路径}"
BASH
```

- `<<'BASH'` 阻止外层展开。结束标记 `BASH` 顶格独占一行。`-s --` 后的首个参数是 `"$1"`，无需为 `$0` 占位。动态数据逐项引用，不能拼成代码。
- here-document 已占用标准输入。业务命令从文件、内部管道或独立的 here-document 读取数据。需接收外部管道时，可将一次性正文保存为临时脚本，用 Homebrew Bash 执行。

### 注释与审计

- 每条命令都须事前说明，并在正文中用中文注释交代目的和范围，包括只读查询和环境探测。解释影响结果的参数和分支，写入或删除时注明对象，避免泄露敏感信息。
- 逐层注释，即使内嵌代码只有一个表达式。Bash 和 Python 用 `#`，JavaScript 用 `//`。每个 jq 过滤器在单引号内先写 `#` 注释，另起一行写表达式。语言不支持注释时在调用处说明。
- 使用真实换行，避免注释截断续行或混入数据。执行或展示前检查各层引号、注释和换行。实测时核对输出和退出状态，交付时复用已验证的命令原文。

### 用管道和中间文件传递大段参数

- 离线只读管道启用 `set -o pipefail`。需要分段诊断时，在管道后立即用 `status=("$?" "${PIPESTATUS[@]}")` 同时保存整体和各段状态。失败时不采信下游输出。需要时间戳时用 Bash 5.0 的 `$EPOCHREALTIME`，诊断写到标准错误。
- 需要审阅、编辑或跨命令复用时，把结果保存到任务专用文件。还要同时统计时可用 `tee "$result"` 保存数据并交给只读下游。先核对各段状态、业务结果和内容完整性。不要用进程替换隐藏上游失败。
- 下游会写入或联网时，分开执行。先核实范围、授权和文件内容，确认来源未变化，再用 `<` 或文件参数送入同一份已核实的数据。失败或结果不明时停止。`pipefail` 不能阻止下游提前执行。
- 仅回显所需标识、数量和异常。不要重复输出完整请求和响应。用后清理本次创建且无需保留的临时文件。

### 按任务选择写法

优先让读者直接看出数据和操作。简单筛选用 `grep`，多项参数用 `"${args[@]}"`，按键查找用 `declare -A`。只在复用逻辑、隔离状态或为复杂步骤命名时提取函数。

- **校验选项**时，Bash 4.1 起可用 `[[ $format == @(json|jsonl) ]]`。需要忽略大小写时，5.1 起可先用 `format=${1@L}` 统一小写。
- **等待任一后台任务**可用 Bash 4.3 的 `wait -n`。需要识别任务时，5.1 起用 `wait -n -p finished_pid`，保存退出状态并确认取得 PID 后再关联任务。
- **读取小型文本清单**用 Bash 4.0 的 `mapfile -t paths < "$file"`。路径可含换行时用 4.4 的 NUL 分隔方式。项目脚本用 `while IFS= read -r` 循环，NUL 分隔时加 `-d ''`。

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
- 业务需另读标准输入时用脚本文件或带注释的 `-c`、`-e` 内联代码。长期使用时按项目约定交付并验证脚本，参见 `shell-commands-and-runtimes` 的 `references/shell-environment.md`。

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
