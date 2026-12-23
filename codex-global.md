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

## 纯本地 CLI

- `dev-toolkits-cli` 直接调用工具，无需服务登记或 MCP 握手。工具名未知时用 `list`，已知名称但缺参数定义时用 `schema <工具名>`，执行用 `call <工具名>`。只在明确需要桥接时使用 `call_updated_local_mcp`，该工具本身会尝试启动 MCP 进程。
- 用可重复的 `--arg 字段=文本` 和 `--json 对象` 组合参数。标准输入只用一次。用 `--stdin 字段` 传 UTF-8 原文并保留换行，`--stdin-json 字段` 传一个 JSON 值，`--json -` 传整个参数对象。嵌套字段用点分隔，禁止重复赋值。
- 给 `dev-toolkits-cli` 传管道数据前读 `local-cli-tools/hooks/local-cli.md`。JSON 和动态文本分别通过位置参数或标准输入传入，保留原始换行和引号。写入或联网前先核实完整上游结果，授权输入与业务管道分开。完整差异留在本地审阅，核实后只输出必要的标识、数量和异常原因。
- 退出码 0 时直接读标准输出的 JSON 业务对象并核对 `ok`、`passed`、`status` 等实际结果。退出码 2 表示参数或输入错误，1 表示执行或输出错误，检查标准错误中的错误码。多轮草稿用同一 `session` 进程，逐行收发，读取上一轮结果再决定下一步。进程退出后草稿失效。

## 使用 MCP Server 的规范

### 选择服务和工具

- 用 `mcp-client-cli registry list` 查服务 ID。首次使用或配置变化时，用 `registry get <ID>` 核对候选项的启动程序 `result.config.command`，不要回显环境变量或敏感参数。只复用指向目标程序的登记项。没有匹配项时，直接用可信程序的绝对路径，无需修改登记。
- Dev Toolkits 用 `dev-toolkits-mcp-server-cli` 无参数启动 stdio，默认 ID 与程序同名。自定义 ID 也须指向该程序。可用 `command -v dev-toolkits-mcp-server-cli` 定位本机程序。不要把纯本地 CLI 登记为 MCP 服务。
- 先用 `server info <服务>` 确认身份。Dev Toolkits 的 `result.serverInfo.name` 必须是 `dev-toolkits-mcp-server-cli`。名称不符时停止使用该服务，即使版本和工具名相同。后续 `request <服务> <方法>` 和 `call <服务> <工具名>` 沿用核实过的同一 ID 或绝对路径。详细参数、会话与分页见 `local-mcp-tools`。
- 复用有效描述。未知工具查 `tools/list`，已知名称但缺参数定义时查 `tools/schema`。核对 `ok`、`result.isError` 和 `result.structuredContent` 或 `result.content` 中的实际结果。`outcome_unknown` 先回读现场再决定是否重试。

### 用 Shell 管道构造 MCP 工具参数

- 通过 MCP Client CLI 调用工具时，复用已核实的输入 Schema。参数来自文件、目录清单、差异、日志或前一次调用结果时，按「用管道和中间文件传递大段参数」在本地提取所需字段，用 Shell 管道送入 `mcp-client-cli call <服务> <工具名> --stdin`。不要让 Agent 把大段数据读进对话再抄回命令。
- `--stdin` 不带字段名，只接收一个 UTF-8 JSON 参数对象，不包 `arguments` 或 JSON-RPC 外层。它与 `--json`、`--file`、`--arg` 互斥。少量固定字符串可单独用 `--arg 名称 值`。长文本用 `jq --rawfile` 读文件或 `jq -Rs` 读管道，保留引号和末尾换行。数组、对象、数字和布尔值保留原类型。
- 只读且无需中途判断时可直接串接。需要审阅、编辑或复用时，先把参数对象保存到任务专用文件。下游会写入或联网时，先完成上游处理，单独核实退出状态、业务结果、参数范围和授权，再用 `--stdin` 配合输入重定向或用 `--file` 传入已核实的文件。仅启用 `pipefail` 无法阻止下游提前执行。
- 核对各段退出状态、客户端的 `ok`、`result.isError` 和工具的业务结果。复用响应时只提取下一步所需字段，正常时只回显必要的标识、数量或摘要，失败时保留错误码、原因和已发生的操作。不要重复输出完整请求和响应。

下面的只读示例将 `template.txt` 和一个问题组成参数对象，只返回模板字符数。第一个参数使用已核实的本机 Dev Toolkits MCP 服务端路径，也可换成已核实的服务 ID。

```bash
/opt/homebrew/bin/bash -s -- "$HOME/.local/bin/dev-toolkits-mcp-server-cli" 'template.txt' <<'BASH'
# 分别命名已核实的服务和本地输入文件
server=${1:?缺少服务地址}
template=${2:?缺少模板路径}
# 此工具要求非空模板，先在本地拒绝无效输入
if ! grep -q '[^[:space:]]' < "$template"
then
  printf '%s\n' '请提供可读的非空模板' >&2
  exit 2
fi
# 只读调用，任一段失败都返回非零状态
set -o pipefail
jq -nce --rawfile text "$template" '
  # 保留模板末尾换行，问题使用数组
  {custom_template:$text, custom_questions:["哪些结果已核实？"]}
' | mcp-client-cli call "$server" get_codex_session_summary_guidance --stdin | jq -ec '
  # 检查客户端、工具和业务结果，只输出模板字符数
  .result.structuredContent as $out |
  if .ok == true and .result.isError != true and $out.ok == true
  then {characters:($out.template | length)}
  else error(.error.code // $out.error_code // "模板校验失败") end'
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

本机 macOS 上，Agent 自行执行或交给用户直接运行的命令，从首次辅助读取起都用 Homebrew Bash 5.x（`/opt/homebrew/bin/bash`）。终端工具支持 `shell` 参数时将其设为该路径。Zsh 仅可作启动器。用户指定其他 Shell 时遵从用户要求。容器和远端正文使用目标环境的解释器，本机启动命令仍遵循本机规范。保留在项目中的脚本遵循下文的兼容性要求。

### Bash 命令写法

用 `/opt/homebrew/bin/bash --version` 查询完整版本号。在 Zsh 中可直接运行，无需切换 Shell。Agent 执行时把这条命令写入下述带注释的正文。

本机内联 Bash 脚本统一用下方格式。终端工具的 `cmd` 直接接收从 `/opt/homebrew/bin/bash` 到末行 `BASH` 的整段文本。即使只读一行，或正文含有 `grep`、`sed`、`jq`、JSON 和引号，也不要再套 `-c`、`eval` 或一对外层引号。

```bash
/opt/homebrew/bin/bash -s -- 'AGENTS.md' <<'BASH'
# 输出一级、二级标题及原始行号，保留 grep 的无匹配和读取错误状态
grep -nE '^#{1,2} ' -- "${1:?缺少指令文件路径}"
BASH
```

- `<<'BASH'` 阻止外层 Shell 展开正文。正文内部照常写单引号、双引号和变量，结束标记 `BASH` 顶格独占一行。外层单引号内再写单引号会提前结束字符串，可能把正则中的 `|` 变成管道。
- `-s --` 后的第一个参数就是 `"$1"`，不要加 `_`。只有维护旧的 `bash -c` 写法时才需要为 `$0` 留位。动态数据逐项引用，不能拼成代码。
- here-document 已占用 Bash 的标准输入。会读取标准输入的业务命令另从文件、正文中的管道或独立的 here-document 读取数据。要直接接收外部管道时，可将一次性正文保存为临时脚本，用 `/opt/homebrew/bin/bash` 执行。

### 生成 Shell 命令的可读性和可审计性的规范

- 自行执行或交给用户运行的命令都须在正文中写注释，包括只读查询和环境探测。注释不能替代事前说明。
- **Shell 命令及其内嵌代码中的所有注释都须使用中文编写。** 在对应步骤前用简短注释说明目的和操作范围，让人单看执行轨迹就能理解为何执行。对影响结果的参数、管道或分支说明选择依据，涉及写入或删除时注明受影响的对象。避免逐字复述命令或泄露敏感信息。
- **逐层注释。** 在 Bash 正文中用 `#` 注释。嵌入其他语言时，即使只有一个表达式，也须在源码里另写中文注释。每个 `jq` 过滤器都按下方管道示例写成多行，在过滤器的单引号内先写 `#` 注释，下一行写表达式。Python 用 `#`，Node.js 中的 JavaScript 用 `//`。仅当语言不支持注释时，改在调用处用 Shell 注释说明。
- **保留真实换行。** 注释写在对应的脚本正文中，行注释后另起一行写代码。字面量 `\n` 不会结束行注释。不要让注释中断续行或混入业务参数和输入数据。
- 执行或展示前逐层检查注释和换行。实测时核对预期输出和退出状态。交付时直接复用已验证的命令原文，保留换行和引号，不再转义。

### 用管道和中间文件传递大段参数

- 生成命令前，先找出能从文件、目录清单、Git 差异、日志或其他命令输出中取得的参数。让 Shell 在本地提取和传递，避免让 Agent 把大段原文读进对话再逐项抄回命令。短小的固定参数直接写明即可。
- 核对目标命令的输入格式和所需源字段，类型不明时先看小样或类型统计。一次性只读处理且中途无需判断时，优先用管道 `|` 连接各步。管道传递的是标准输入，不能自动填入任意命令行参数。
- 大段输入需要编辑、审阅或复用时，先保存到任务专用文件。生成时就按下游要求选取字段、排列内容、设置分隔符。仍需整理时只编辑副本，删去无关部分、调整格式，保留有意义的空格、引号和换行。
- 下游会写入或联网时，先单独完成上游处理，核对各步退出状态、结果完整性、范围和授权。失败或结果不明时停止。仅启用 `pipefail` 无法阻止下游提前执行。
- 将核实过的文件通过管道或输入重定向 `<` 送到目标命令的标准输入，按需指定接收字段。支持文件参数时也可直接传路径。全文留在本地审阅，只回显必要的数量、摘要和异常。用后清理本次创建且无需保留的临时文件。

管道结束后立即用一次赋值保存 `$?` 和 `PIPESTATUS`，避免覆盖状态。下面用 Bash 5.0 的 `EPOCHREALTIME` 标记完成时间，诊断写入标准错误，标准输出只留计数。为捕获失败状态，不启用自动失败退出。

```bash
/opt/homebrew/bin/bash -s -- 'selected.json' <<'BASH'
# 统计有路径的记录，保留管道中任一环节的失败
set -o pipefail
jq -c '
  # 每条记录输出一行 JSON，路径中的换行会被转义
  .[] | select(.path != null) | .path
' < "${1:?缺少记录文件路径}" | wc -l
# 紧接管道一次取出整体和各段状态，避免后续命令覆盖
status=("$?" "${PIPESTATUS[@]}")
printf '[%s] 整体=%s 筛选=%s 计数=%s\n' "$EPOCHREALTIME" "${status[@]}" >&2
exit "${status[0]}"
BASH
```

### 按用途选择 Bash 语法

- **本机内联命令和一次性临时脚本**按任务选用 Bash 4.x、5.x 特性。使用依赖小版本的语法前按上文核对版本，可复用已核实的结果，不静默回退到系统 Bash。
- 优先用能直接表达意图的写法。少量固定参数直接命名，动态键查找用 `declare -A`，多项参数用 `"${args[@]}"`。用函数复用逻辑、隔离状态或为复杂步骤命名。单次筛选可直接用 `grep`，无需先读入数组。
- 等待任一后台任务完成用 Bash 4.3 的 `wait -n`。还需识别任务时，Bash 5.1 起用 `wait -n -p finished_pid`，保存退出状态并确认已取得 PID 后再关联任务。
- **保留在项目中或随项目分发的 Bash 脚本**须兼容 macOS 系统 Bash 3.2，即使本次只执行一次。从内联命令转成项目文件时，改写所有高版本用法，例如读取逐行文本时用 `while IFS= read -r` 循环替代 `mapfile -t`，NUL 分隔的记录用 `read -r -d ''`。脚本入口使用 `#!/bin/bash`，不得依赖 Homebrew Bash。
- 在本机验证项目脚本时，由上述 Homebrew Bash 命令正文显式调用 `/bin/bash -n script.sh` 检查语法，再用 `/bin/bash script.sh` 在可控输入下核对输出与退出状态。仅做语法检查无法发现缺失的内置命令。

### 路径清单、配置值和函数选项

Bash 4.0 的 `mapfile -t paths < "$file"` 按行读入数组，4.4 起可加 `-d ''` 按 NUL 分隔。用 4.2 的负下标读取末项，5.2 的 `%.80Q` 先截取前 80 字节再引用，仅用于预览。

```bash
/opt/homebrew/bin/bash -s -- 'paths.nul' <<'BASH'
# 保留文件名中的空格和换行
if ! mapfile -d '' -t paths < "$1"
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

Bash 5.1 的 `@L` 将模式名转为小写。Bash 4.1 起，`[[ … ]]` 的 `==` 和 `!=` 右侧可直接用 `@(候选一|候选二)`，无需全局开启 `extglob`。Bash 4.4 的 `@a`、`@A` 分别显示属性和声明，`@Q` 引用完整值。仅诊断非敏感数据。`@E` 解释转义，`@P` 展开提示符且可能执行命令替换，两者只用可信固定格式。

```bash
/opt/homebrew/bin/bash -s -- 'Preview' <<'BASH'
# 仅接受两种只读模式，忽略大小写
readonly mode="${1@L}"
if [[ $mode != @(preview|dryrun) ]]
then
  printf '仅支持 preview 或 dryrun\n' >&2
  exit 2
fi
# 检查配置属性和当前目录
location='目录=\w'
heading='\n配置属性'
printf '%s%s=%s 声明=%s\n' "${location@P}" "${heading@E}" "${mode@a}" "${mode@A}"
BASH
```

Bash 4.4 的 `local -` 在函数返回时恢复 `set` 选项，不影响 `shopt`。

```bash
/opt/homebrew/bin/bash -s -- 'AGENTS.md' <<'BASH'
# 只在计数函数中检查整条管道的退出状态
print_heading_count() {
  local -
  local count
  set -o pipefail
  # 读取失败时丢弃下游产生的计数
  if ! count=$(sed -n '/^# /p' < "$1" | wc -l)
  then
    return 1
  fi
  printf '一级标题数=%d\n' "$count"
}
print_heading_count "$1"
BASH
```

### Bash 5.3 起：当前 Shell 中的命令替换

用 `$(command)` 隔离状态。需保留当前 Shell 的修改时，`${ command; }` 捕获标准输出并去掉末尾换行，`${| command; }` 取局部 `REPLY`，保留末尾换行且不截获标准输出。

```bash
/opt/homebrew/bin/bash -s -- 'README.md' <<'BASH'
# Bash 4.3 的 local -n 让调用方指定计数器，路径只作为数据传入
report_file() {
  local -n counter=$1
  ((++counter))
  printf '%s\n' "${2##*/}"
}
# 在当前 Shell 更新计数并取得文件名
processed=0
name=${ report_file processed "$1"; }
printf '已处理=%d 文件=%s\n' "$processed" "$name"
BASH

/opt/homebrew/bin/bash -s -- 'paths.nul' <<'BASH'
# 只读第一条 NUL 结尾的路径，保留路径本身的尾随换行
if first_path=${| IFS= read -r -d '' < "$1"; }
then
  printf '首项=%s\n' "${first_path@Q}"
else
  printf '未读到完整的路径记录\n' >&2
  exit 1
fi
BASH
```

### Bash 5.3 起：路径排序和候选项收集

`GLOBSORT` 控制路径展开顺序。只在本次命令内按修改时间倒序排列，避免解析 `ls` 输出。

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

`compgen -V` 将补全结果写入索引数组，便于复用。

```bash
/opt/homebrew/bin/bash -s -- 'read' <<'BASH'
# 统计并列出指定前缀的 Bash 内置命令，避免拆分命令输出
if compgen -V builtins -b -- "$1"
then
  printf '匹配数=%d\n' "${#builtins[@]}"
  printf '%s\n' "${builtins[@]}"
else
  printf '没有匹配的内置命令\n' >&2
  exit 1
fi
BASH
```

### 在终端运行 JavaScript 和 Python

先核对项目根、运行时版本、模块类型和依赖。JavaScript 示例使用 Node.js，执行遵循项目配置。Python 用已确认的项目解释器或项目约定的 `uv run -- python`。兼容 Python 3.14 且无其他要求的独立任务可用 uv 托管环境。

本机内联调用 Python、Node.js 时沿用「Bash 命令写法」。代码正文固定，业务参数逐项加引号，用 `"$@"` 原样转发。

- **默认按下方示例写两层注释**，用带单引号分隔符的 here-document 传入源码，防止 Shell 展开。Node.js 用 `node -`，参数紧跟 `-`，从 `process.argv[2]` 读取。
- 程序需另读标准输入时，用脚本文件或带注释的内联代码。Node.js 内联用 `node -e`，参数前加 `--`，从 `process.argv[1]` 读取。
- Python 用 `python -c` 或 `python -`，均从 `sys.argv[1:]` 读取。uv 的 `--` 放在 Python 命令前。
- 保存、分发或重复运行时按项目约定交付脚本，用目标解释器验证参数和输出。示例见 `shell-commands-and-runtimes` 的 `references/shell-environment.md`。

以下示例分别在 Bash 和内嵌源码中注释，假定已确认使用 `python3` 和 `node`。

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
