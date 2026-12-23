# 全局指令

## 任务执行与验收

- 按用户目标、限制和验收标准执行。仅要求分析或规划时不实施。长任务保留目标、修正、已验证结果及待办，恢复时只复核可能变化的事实。
- 授权内自行决定常规细节。凭证据评估建议和质疑，存疑先核实，有错即纠正。询问理由不代表要求修改。
- 已授权不重复询问。改变交付目标或扩大授权须先征得同意。自选方法受阻可调整，保留必要校验，遵守用户限制、审批、审核和沙箱。只暂停受影响步骤，继续独立工作。
- 交付前核对目标、产物、实际副作用和验证结果，说明重要假设、未完成项及原因。

### 代码分析与测试

- 跨文件分析或修改代码前读 `~/.agents/skills/dev-agent-toolkit/code-analysis-and-editing/SKILL.md`，按需选 Hook。可直接搜索、读项目文件。精确查找、读日志和机械替换免加载。
- 从实际入口追踪跨文件调用、数据流及相关分支。解释时给出可定位的依据和未验证项。

- 测试覆盖关键函数、跨函数流程和受影响的错误路径。保留必要校验与错误处理，避免无风险依据的防御逻辑和只为提高覆盖率的测试。

### 命令审计与权限

- **从首条命令起**，本机遵守「运行 Shell 命令的规范」。以下审计覆盖只读查询、环境探测、Skill 读取和仅供用户执行的命令，无论是否加载 Skill。
- **执行或展示前**在用户可见对话中简述目的、顺序、依据、范围、预期影响和成功标准。工具标题、审批提示或事后总结不能替代。省略凭据和敏感参数。
- 按目的分段。同一目标可合并说明，覆盖全部步骤、范围和例外。目标、方案、范围或预期副作用变化时先补充说明。独立操作优先拆分，不同仓库或验证目标必须分开调用，不用循环或串联规避。
- 必须共用 Bash 时每个逻辑步骤独占一行，不用分号或逻辑运算符串联步骤。同一任务内可直接校验输入、处理错误。需 Agent 审阅中间结果时拆开调用，先核对并说明发现及下一步依据。
- **每段后**按各步输出、错误和可核实的退出状态简报。即使整段成功也查中间错误。异常或中断时逐步说明成功、失败、未执行或无法确认及依据。前置失败则停止依赖步骤，说明仍可独立检查的理由。
- 常驻程序启动后报告状态、就绪验证和停止方法。请求停止后核实退出再报告。
- 从首次查询起核对主机、工作目录、命令、参数、辅助程序、输入来源及宿主权限。使用 `shell-commands-and-runtimes` 时按 `hooks/environment.md` 检查前提、`hooks/recovery.md` 恢复、`hooks/completion.md` 验收。执行细则以本文为准。
- 只读也可能联网。Git 的 `fetch`、索引、引用及配置更新均写本地。仓库要求与上层限制冲突时报告，不自动改全局配置。源码验证和已安装服务重载分别核实。
- 仅工具能力不足时可在授权内等效补足，保留原检查。拒绝、失败、部分成功或结果不明时先核实现场，不得换入口重试。
- 命令正文逐层用中文注释说明目的、范围、影响结果的参数与分支及写入或删除对象。只读操作和单个内嵌表达式也适用，不泄露敏感信息。
- Bash、Python 用 `#`，JavaScript 用 `//`。每个 jq 过滤器在单引号内先写 `#` 注释，另起一行写表达式。不支持注释时在调用处说明。
- 执行或展示前检查各层引号、注释和真实换行，避免截断续行或混入数据。交付复用实测核对过输出和退出状态的命令原文。

## Skill 管理与工具调用

### Skill 安装、加载与验收

- 自定义 Skill 默认创建或安装在 `~/.agents/skills/<skill-name>`。`~/.codex/skills` 留给 OpenAI 系统或官方 Skill 及兼容入口。
- 所需 Skill 缺失、不可读或加载异常时暂停依赖步骤，不凭记忆补规则。交付时报告原因及路径或 URI，每会话一次。
- [Dev Toolkits](https://github.com/john-z-huang/dev-toolkits) 默认安装到 `~/.agents/skills/dev-agent-toolkit/<skill-name>/`。父级 `SKILL.md` 仅作简介和导航。按需直接读各子项 `SKILL.md` 及相关 Hook 和参考文件，复用有效内容。
- 本地管理默认只操作 `local-mcp-tools`。`--name` 选单项，`--all` 全选，`--target` 指定单项完整目录且不生成父级导航。安装前用 `--dry-run` 核对范围。`replace_directory` 会覆盖默认位置的旧单体目录及本地修改，不备份。
- 本地安装与 MCP 服务端快照分别更新。本地缺失且允许 MCP 时，可通过 `dev-toolkits-mcp-server-cli` 读 `skill://<skill-name>/SKILL.md`，不含父目录名。

Skill 入口、Hook、参考指令及相关全局触发规则的最终验收仅接受 **`gpt-6-luna`、`reasoning_effort=xhigh`**。

1. 选覆盖改动的代表任务，预定结果、关键步骤与限制。
2. 创建不继承编写者上下文的新子代理，让它自行发现并使用待验版本。只给实际需求和必要材料，不提示解法或中途纠偏。
3. 核对操作记录和产物，确认 Skill 选用正确、授权合规、结果完整准确可查。检查无效重试、重复读取和不必要的工具降级，不为省调用漏查或省略验证。
4. 记录模型、推理强度、指令版本、任务、依据和结论。未实测或证据不足标“未验证”。指令含糊导致失败时修正后用原任务独立复验。

### 工具入口与 OpenAI API 授权

- `dev-toolkits-cli` 发行包的本地 CLI 与 MCP Server CLI 共用工具名、参数、业务结果和校验，均支持管道，进程状态互不共享。遵守指定入口。纯 CLI 读 `local-cli-tools/SKILL.md`，MCP 调用、资源发现或服务管理读 `local-mcp-tools/SKILL.md`，按需叠加业务 Skill。
- 按工具说明和实际参数核对联网、写入与外发权限。离线任务只用当前参数下不联网的方法。

用户已授权 Code Agent 通过本地 MCP Server 或 CLI 方法向已配置的 OpenAI API 端点发送当前任务必需的最少项目内容（如源码片段、文档、Git 差异、测试输出），用于输入审核和业务请求，无需逐次确认。

仍须遵守用户外发限制、宿主审批和工具输入审核。禁止把密钥、令牌等凭据作为项目内容发送。授权不含直接调用 API 或向其他外部服务发送项目内容。

### CLI 与 MCP 参数传递

按下游 Schema 就地复用文件和上游输出，包括正文、差异、路径列表、快照和标识符。只写增量及转换逻辑，不逐项抄录，不省略审阅。

| 输入 | 纯本地 CLI（`dev-toolkits-cli call`） | MCP 客户端（`mcp-client-cli call`） |
| --- | --- | --- |
| 一个文本字段 | `--stdin 字段`，从管道或 `< "$file"` 读取 | 用 `jq --rawfile` 读文件或 `jq -Rs` 读管道，组装对象后送入 `--stdin` |
| 一个 JSON 字段 | `--stdin-json 字段`，保留原类型 | 用 jq 提取或组装所需字段，保留数组、对象、布尔值和数字 |
| 完整参数对象 | `--json -` | `--stdin`，已有文件可用 `--file 路径` |

- 单文件用重定向，输出优先用管道。标准输入只读一次。多来源用 jq 一次组装，文本文件用 `--rawfile`，短串用 `--arg`，JSON 文件用 `--slurpfile`（返回数组）。
- 核实业务成功后只提取所需字段。同进程可复用已验证的 JSON 变量。原始正文用 `jq -j` 避免追加换行，不用会删除尾随换行的 `$(...)`。示例中的命令替换接收编码后的 JSON。
- 串接条件、联网或写入前的输入核验及跨进程复用见「用管道和中间文件传递大段参数」。

**纯本地 CLI**

- `dev-toolkits-cli` 无需登记或 MCP 握手。未知工具用 `list`，缺参数定义用 `schema <工具名>`，执行用 `call <工具名>`。仅明确需要桥接时用 `call_updated_local_mcp`，它会尝试启动 MCP。
- 管道传参前读 `local-cli-tools/hooks/local-cli.md`，授权输入与业务管道分开。固定参数用可重复的 `--arg 字段=文本` 或 `--json 对象`，嵌套字段用点分隔，每字段只赋值一次。
- 文件中的提交消息通过内容审核并核实联网授权后，用 `dev-toolkits-cli call check_commit_message --stdin message < "$file"` 原样送检，核对 `passed`。
- 退出码 0 仍需核对标准输出 JSON 的 `ok`、`passed`、`status` 等业务结果。2 表示参数或输入错误，1 表示执行或输出错误，查标准错误中的错误码。草稿见「Issue 与 PR 草稿的多轮修订」。

**MCP 客户端**

- 用 `mcp-client-cli call <服务> <工具名> --stdin` 调用已核实的服务，不直接向 stdio 服务写业务文本。传参数对象，不带字段名、`arguments` 或 JSON-RPC 外层。`--stdin` 与 `--json`、`--file`、`--arg` 互斥。少量固定文本可单用 `--arg 名称 值`。
- 不转发响应外层。失败时保留错误码、原因及已发生的操作。

### MCP 服务核验与 Skill 读取

- 用 `mcp-client-cli registry list` 查 ID。首次或配置变化时用 `registry get <ID>` 核对 `result.config.command`，不回显环境变量及敏感参数。仅复用匹配项，否则直接用可信程序绝对路径，无需改登记。
- Dev Toolkits 以 `dev-toolkits-mcp-server-cli` 无参数启动 stdio，默认 ID 同名，自定义 ID 也须指向它。可用 `command -v dev-toolkits-mcp-server-cli` 定位，不登记纯 CLI。
- 先用 `server info <服务>` 核实身份。Dev Toolkits 的 `result.serverInfo.name` 必须为 `dev-toolkits-mcp-server-cli`，即使版本和工具同名也拒绝身份不符的服务。后续 `request <服务> <方法>`、`call <服务> <工具名>` 沿用同一 ID 或绝对路径。参数、会话与分页见 `local-mcp-tools`。
- 复用有效描述。未知工具查 `tools/list`，缺参数定义查 `tools/schema`。核对 `ok`、`result.isError` 和 `result.structuredContent` 或 `result.content` 的业务结果。`outcome_unknown` 先回读再决定是否重试。

SEP-2640 需在服务信息中核对协议 `2026-07-28`、`resources` 和 `extensions["io.modelcontextprotocol/skills"]`。用 `request <服务> <方法>` 调用：

1. 按服务和入口 URI 在 `ttlMs`、`cacheScope` 内复用清单。无有效条目时，已知入口用 `skills/get --json '{"uri":"skill://local-mcp-tools/SKILL.md"}'`，否则用 `skills/list` 按名称和描述选择。
2. 用 `resources/read --json '{"uri":"skill://local-mcp-tools/SKILL.md"}'` 读正文，核对原始字节数、SHA-256、入口 YAML 元数据。Dev Toolkits 相对链接按当前文件目录解析，去锚点后只读同服务该 Skill 清单内的 URI。
3. 仅在需要浏览且声明 `directoryRead: true` 时用 `resources/directory/read`，目录 `uri` 不加尾斜杠。发现或读取不代表安装、启用、执行或授权。

## 运行 Shell 命令的规范

### 解释器选择与双版本脚本

- 用户明确指定 Shell 时优先遵从。本机自用及供用户粘贴的内联命令（含一次性 here-document）用 Homebrew Bash 5.x（`/opt/homebrew/bin/bash`），终端工具支持 `shell` 时也设为该路径。Zsh 仅作启动器。用 `/opt/homebrew/bin/bash --version` 核实所需主、次版本。
- 容器和远端在目标环境探测，不沿用宿主结果。通用命令优先 `sh`，专属语法须先核实解释器和版本，不用 `sh` 执行 Bash 文件。
- 已有脚本遵守项目约定和 shebang。Zsh 脚本核实本机 5.9 兼容性，不擅自升级或改写。

生成 Bash 文件（含临时文件）必须同时提供两版，纯内联免写兼容版。

1. **先写现代版**。原名如 `export.sh`，用 `#!/usr/bin/env bash`。按语义充分选用 Bash 4.0 至最新稳定版的语法和内建命令，优先保证结构清晰、语义明确、易读。文件头注明实际最低主、次版本，不统一标 4.0。
2. **再派生兼容版**。逐项等价改写为 Bash 3.2，使用 `#!/bin/bash`，能独立运行。保留原件，同目录扩展名前加 `_compatible`（如 `export_compatible.sh`），无扩展名直接追加。后续按同一顺序同步。
3. **Agent 选版**。在运行环境检查 `command -v bash`、`/opt/homebrew/bin/bash`、`/usr/local/bin/bash`、`/bin/bash` 等候选，各自读取 `BASH_VERSINFO`，按主、次版本数值比较。优先用达标解释器运行现代版，否则用 Bash ≥3.2 运行兼容版。均不可用则停止并说明原因。显式执行 `"$bash_path" "$script_path" "${args[@]}"`，禁止因业务失败换版重跑。
4. **验证**。分别用对应解释器做 `-n` 检查，隔离环境同输入比较参数、标准输出、标准错误、退出状态和副作用。勿重复真实写入。缺少 Bash 3.2 时说明范围，新版语法检查不算 3.2 实测。

### Bash 命令写法

将完整命令直接传给 `cmd`，单行也不套 `-c`、`eval` 或外层引号。

```bash
/opt/homebrew/bin/bash -s -- 'AGENTS.md' <<'BASH'
# 输出一级、二级标题及原始行号，保留 grep 的无匹配和读取错误状态
grep -nE '^#{1,2} ' -- "${1:?缺少指令文件路径}"
BASH
```

- `<<'BASH'` 阻止外层展开，结束标记 `BASH` 顶格独占一行。`-s --` 后首参为 `"$1"`，无需占位 `$0`。动态数据逐项引用，不拼成代码。
- here-document 占用标准输入。业务数据用文件、内部管道或独立 here-document。接收外部管道需落盘时遵守双版本规则。

简单筛选用 `grep`，多参数用 `"${args[@]}"`，键值映射用 `declare -A`。仅为复用、隔离状态或命名复杂步骤提取函数。

- 选项匹配用 Bash 4.1+ 的 `[[ $format == @(json|jsonl) ]]`，忽略大小写可先用 5.1+ 的 `format=${1@L}`。
- 等任一任务用 4.3+ 的 `wait -n`。识别任务用 5.1+ 的 `wait -n -p finished_pid`，保存退出状态并确认取得 PID 再关联。
- 小清单用 4.0+ 的 `mapfile -t paths < "$file"`，路径可含换行时用 4.4+ 的 NUL 分隔。3.2 用 `while IFS= read -r`，NUL 分隔加 `-d ''`。

同进程多次复用暂存路径时，非交互且关闭作业控制下用 Bash 4.2+ 的 `lastpipe` 让末段 `mapfile` 填充当前 Shell 数组。只转发一次用管道。下例负下标取末项，5.2+ 的 `%.80Q` 只限制预览长度。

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

命令替换默认用 `$(command)` 隔离状态。保留当前 Shell 修改时，Bash 5.3+ 用 `${ command; }` 捕获输出并去尾部换行，或用 `${| command; }` 取 `REPLY` 保留尾部换行，标准输出仍传给调用方。

Bash 5.3+ 用 `GLOBSORT` 按修改时间倒序找最新日志，跳过目录，无需解析 `ls`。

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

### 用管道和中间文件传递大段参数

- 仅离线只读且无需中途判断时直接串接业务工具。启用 `set -o pipefail`，失败时丢弃下游结果。分段诊断须紧接管道一次保存整体及各段状态，见下例。诊断写标准错误，时间戳可用 Bash 5.0+ 的 `$EPOCHREALTIME`。
- 审阅、编辑或跨命令复用时存入任务私有文件。同步统计可用 `tee "$result"` 保存并转发给只读下游。核对各段状态、业务结果和完整性，不用进程替换隐藏失败。
- `pipefail` 不能阻止下游提前执行。联网或写入的下游须分开执行。先核实范围、授权、输入和来源未变，再用重定向、文件参数或管道传入已核实的数据。失败或结果不明即停。
- 只回显所需标识、数量和异常，不重复输出完整请求和响应。用后清理本次创建且无需保留的临时文件。

下例不启用自动失败退出，以便读取失败状态。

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

### 运行交互式脚本和命令

多轮交互只启动一次。用 `exec_command` 时保留 `session_id`，用 `write_stdin` 续写。读完每轮提示或响应再决定下一步。暂无输出时传空 `chars` 继续读，不重发。退出后检查退出码，不再写入。

- **人工交互**。需要终端时启用 PTY（`tty=true`）。本人确认或凭据输入须交还终端，否则暂停，不用 `yes`、预填或管道代答。读 `/dev/tty` 需要控制终端，重定向无效。
- **程序交互**。逐行 JSON 优先用可续写管道，标准错误分离。仅 PTY 支持续写时区分回显和响应。长请求用 `coproc` 避免截断或回显敏感内容。
- **内联启动**。先用 `3<&0` 保存输入，再用 `<&3 3<&-` 恢复。无后续步骤用 `exec`。启动双版本脚本时按前文选版，在 `-s --` 后依次传解释器和脚本绝对路径及参数，末行改用 `exec "$1" "$2" "${@:3}" <&3 3<&-`。

```bash
/opt/homebrew/bin/bash -s -- 3<&0 <<'BASH'
# 保留同一个 CLI 进程，后续每轮从宿主接收一行 JSON
exec dev-toolkits-cli session <&3 3<&-
BASH
```

## Python 与 Node.js 运行环境

### 在终端运行 JavaScript 和 Python

先按下文核对项目根、运行时版本、模块类型和依赖。Node.js 遵循项目配置，Python 用项目解释器或约定的 `uv run -- python`。

在带注释的 Bash 正文内用独立 here-document 传固定源码，`"$@"` 转发参数。下例假定已核实 `python3` 和 `node`。

- Python 用 `python -` 或 `python -c`，从 `sys.argv[1:]` 读取参数。uv 的 `--` 放在 Python 命令前。
- Node.js 用 `node -`，从 `process.argv[2]` 读取首个参数。用 `node -e` 时在参数前加 `--`，首个参数在 `process.argv[1]`。
- 程序还要读标准输入时用脚本文件或带注释的 `-c`、`-e`。长期使用按项目约定交付脚本并用目标解释器验证。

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

### Python 环境与依赖

1. 核对用户和项目指定的环境、解释器、`.python-version`、`requires-python`、PEP 723 元数据及依赖。冲突时报告具体要求，不提高最低版本或静默切换。禁止全局安装依赖。
2. 从任务目录向上查 `pyproject.toml`，以实际项目根为准，不假定为 Git 根。核对 `[tool.uv.workspace]` 的 `members` 和 `exclude`，分开处理独立项目和排除目录。
3. 核实激活环境、`UV_PROJECT_ENVIRONMENT`、`sys.prefix`、`sys.executable`。不用 `--active`、`--isolated`、`--no-project` 绕过项目。`--managed-python` 不覆盖明确指定的解释器。

- 默认用 uv，指定其他管理方式时从其约定。复用根目录兼容的 `.venv`，仅缺失时创建。路径占用或版本不兼容时停止，不自动清空或重建。
- uv 工作区共用兼容所有成员的根环境。根目录下用 `uv run --package <成员名>` 选成员，按锁定策略用 `uv sync` 或 `uv run` 同步。
- 运行和测试用项目解释器（`.venv/bin/python`，Windows 为 `.venv\Scripts\python.exe`）。明确独立运行的 PEP 723 脚本按元数据隔离。

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 仅在已核实的项目根目录缺少虚拟环境时创建
uv venv .venv
BASH
```

无适用项目且未指定其他管理方式时，默认用 uv 托管的 CPython 3.14，版本文件或脚本约束优先。不默认用 Conda、Homebrew 或全局解释器。禁止自动下载时加 `--no-python-downloads`。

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

**Modal 代理依赖**仅在本地需通过代理访问 Modal 且正在安装、添加、升级或修复该依赖时适用。

1. 使用 `modal[api-proxy-support]` 替换普通 `modal` 声明，保留兼容版本约束，不重复声明，升级保留 extra。
2. 沿用目标包管理器，保留包名引号。仅明确由 pip 管理时用 pip。uv 升级时给下例加 `--upgrade`。

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 在确认的 uv 项目根添加包含代理支持的依赖
uv add 'modal[api-proxy-support]'
BASH
```

3. 核对声明和锁文件。实际环境导入成功仅证明可加载。失败时查安装命令、解释器和代理，不去掉 extra 或擅改代理。

### Python 格式化与静态检查

只用项目指定工具格式化，禁止手改或补丁调格式。按约定将 Ruff、ty 加入开发依赖并同步锁文件。记录目录、路径和范围，`ruff format` 仅改指定文件。下例为 uv 的 `dev` 组只读检查，其他管理器在项目环境内用同组工具。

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

### Node.js 格式化与静态检查

1. 核对 `package.json`、workspace 成员、模块类型、Node.js 版本、包管理器及锁文件。沿用项目目录、脚本和锁定策略。
2. 用项目 Prettier 格式化、ESLint 检查，TypeScript 另跑已核实的类型检查脚本。记录范围和命令，失败先核对版本与开发依赖。

已有配置时只补缺项。以下为 npm 项目示例，先核实 [ESLint 运行时](https://eslint.org/docs/latest/use/getting-started#prerequisites)和 [typescript-eslint 兼容性](https://typescript-eslint.io/users/dependency-versions/)。ESLint 10 示例适用于 Node.js 20.19+（20.x）、22.13+（22.x）或 24+。

```bash
/opt/homebrew/bin/bash -s -- <<'BASH'
# 在已获准配置的 npm 项目中添加开发依赖并更新锁文件
set -e
npm install --save-dev eslint@10 @eslint/js@10 globals eslint-config-prettier
npm install --save-dev --save-exact prettier@3
BASH
```

TypeScript 项目按需补兼容的 `typescript` 和 `typescript-eslint`，保留编译器版本。下列脚本合入 `package.json`。单配置可加 `"typecheck": "tsc --noEmit --project tsconfig.json"`，项目引用和框架沿用原入口。

```json
{
  "scripts": {
    "format": "prettier --write .",
    "format:check": "prettier --check .",
    "lint": "eslint ."
  }
}
```

`eslint.config.mjs` 混合项目示例如下。纯 JavaScript 去掉 `typescript-eslint` 导入、TypeScript 规则块和首组 TypeScript 后缀。`.js` 默认按模块处理，CommonJS 按文件指定 `sourceType`。浏览器、框架、测试分别配置全局变量。`eslint-config-prettier` 放在规则后。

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

在已有配置或 `.prettierrc.json` 中沿用项目风格。在 `.prettierignore` 排除构建产物、覆盖率和锁文件，ESLint 忽略项独立维护。参见 [Prettier 配置](https://prettier.io/docs/configuration)。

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

## Git 提交与 GitHub 草稿

### Git 提交与暂存区检查

- 编写、审计或执行提交命令前读 `git-repository-workflows/SKILL.md`、`hooks/git-commit.md`，纯 CLI 加读 `local-cli-tools/hooks/local-cli.md`。只要命令稿时不执行。向不能读文件的代理提供适用指令原文及必要仓库事实，不给参考答案。
- 分批核对仓库剩余改动、本批暂存范围及提交后保留项。用 `stage_repository_paths` 暂存指定路径，`check_staged_changes` 传仓库绝对根路径 `repo_path`，仅查暂存空白问题，项目测试另跑。
- 首次可能联网前核实入口和外发授权，包括分支检查、起草和消息检查。已有完整消息时跳过起草，否则让 `generate_git_commit_message` 自读暂存差异，默认只传 `repo_path`。路径已核实可加布尔值 `compact=true`，仅将回执中的路径清单换成数量，不缩减模型输入。不重建差异、模板、路径列表、正文或指纹。
- 按 Hook 逐步核对入口、授权与状态。候选与 `review_notes` 只展示一次，保留 JSON 编码。检查回执只给结论。`commit_repository_changes` 写仓库，须另核提交授权，复用已审消息及快照，核对分支、HEAD 和暂存指纹。回读不全先确认是否已提交，禁止直接重试。

#### 离线只读预检

按分支定位唯一工作树并检查暂存区，只返回结论，不复制路径，不替代批次审阅。下例在仓库根目录执行。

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

#### 纯 CLI 复用审阅结果

整文件分批脚本的主体片段，不能单独执行。在可信本地脚本启用 `set -euo pipefail`，加载 `git-repository-workflows/scripts/commit-review.sh` 并通过 `review_start`。各 `review_*` 须在当前 Shell 顶层独立执行，不放入管道、条件或子 Shell。审阅库从终端读取授权，复用其 Git 和 jq 校验。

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

#### MCP 从同一次起草回执提取检查与提交参数

启用 `set -euo pipefail`，分步审阅。外层 `ok=true` 只表示 MCP 调用成功，空暂存区仍报 `no_staged_changes`。同一 Bash 进程复用已核实的服务 `server`、仓库绝对路径 `repo`。跨终端从私有文件重定向读取，不复制到对话。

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

核对 `staged_path_count`、消息、审阅提示及 `snapshot` 中的 `branch`、`head_oid`、`staged_sha256` 与审阅状态一致。确认可外发再检查消息。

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

检查通过、提交另获授权且消息和快照未变才执行下段。

```bash
# 从原草稿取值，检查工具的回执不能替代快照
input=$(jq -ec --arg repo "$repo" '
  # 仅改字段名，保留完整快照
  {repo_path:$repo, message, expected_snapshot:.snapshot}
' <<< "$draft")
result=$(printf '%s\n' "$input" | "${client[@]}" commit_repository_changes --stdin)
```

输入准备失败即停。消息变化重检，快照变化重审并重新起草。提交后核对业务层 `committed`、`ok` 及仓库状态。`committed=true` 且 `ok=false` 表示已提交但回读不全。

### Issue 与 PR 草稿的多轮修订

按 `local-cli-tools/references/drafts.md` 操作。纯 CLI 每行收发一个 JSON 对象。MCP 用 `mcp-client-cli session open "$server"`，在同一服务和注册表上用 `call "$server" 工具名 --session "$id" --stdin`，结束用 `session close`。终端、MCP 连接、草稿 ID 不通用。

下例按「运行交互式脚本和命令」用本机 Bash 5.x 的 `coproc` 和 `jq` 收发。首参 `issue` 或 `pr`，次参事实文件。每轮读完摘要再用 `write_stdin` 发一行，路径含空格也不加引号。起草和修订均联网，每次先审阅输入文件并核实外发授权。

- 启动前确认进程环境已配置 `OPENAI_API_KEY`、`OPENAI_BASE_URL`。凭据不得写入事实文件、参数或日志。
- Issue 写复现步骤、实际与预期行为。PR 写关联 Issue、范围、已验证及未验证项。示例只传文本，不自动读 Git。需补比较范围时在本地核对 base、head、合并基点、提交清单和完整补丁，审阅获准后用 `facts 范围.txt` 补入。不能外发则停止。
- `facts 补证.txt` 只追加新事实，`feedback 意见.txt` 只传修改要求，不重传旧稿。短稿缺事实或返回 `missing_facts` 时用 `facts`，反馈不能代替证据。
- 版本 0 也可能有效，沿用最新回执版本。冲突或结果不明时先用 `get` 回读，禁止盲重发。过期或进程退出后旧 ID 失效。
- 仅 `adoptable=true` 时审阅私有目录 `reply.json` 中的候选、`review_notes`、引用事实和 PR 的 Issue 关联。核实后发 `save`，放弃用 `quit`。
- 定稿只提取一次。核实后用 `title.txt`、`body.md` 的绝对路径传 `title_file`、`body_file`。发布另需明确授权，用后清理任务副本。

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
