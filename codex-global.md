# 全局指令

先初始化全局指令，再接收业务任务。启动独立 Agent 时由宿主预载本指令。无法预载时，先单独要求「初始化仅限读取全局指令文件原文」，确认就绪后才提供工作目录和任务材料。不得合并读取指令与任务材料。

## 任务执行与验收

- 按用户目标、限制和验收标准执行。仅要求分析或规划时不实施。长任务保留目标、修正、已验证结果及待办，恢复时只复核可能变化的事实。
- 授权内自行决定常规细节。凭证据评估建议和质疑，存疑先核实，有错即纠正。询问理由不代表要求修改。
- 已授权不重复询问。改变交付目标或扩大授权须先征得同意。自选方法受阻可调整，保留必要校验，遵守用户限制、审批、审核和沙箱。只暂停受影响步骤，继续独立工作。
- 交付前核对目标、产物、实际副作用和验证结果，说明重要假设、未完成项及原因。

### 代码分析与测试

- 从实际入口追踪跨文件调用、数据流及相关分支。解释时给出可定位的依据和未验证项。
- 测试覆盖关键函数、跨函数流程和受影响的错误路径。保留必要校验与错误处理，避免无风险依据的防御逻辑和只为提高覆盖率的测试。

### 命令审计与权限

- **从首条命令起**，本机遵守「运行 Shell 命令的规范」。以下审计覆盖只读查询、环境探测、Skill 读取和仅供用户执行的命令，无论是否加载 Skill。
- **执行或展示前**在用户可见对话中简述目的、顺序、依据、范围、预期影响和成功标准。工具标题、审批提示或事后总结不能替代。省略凭据和敏感参数。
- 按目的分段。同一目标可合并说明，覆盖全部步骤、范围和例外。目标、方案、范围或预期副作用变化时先补充说明。独立操作优先拆分，不同仓库或验证目标必须分开调用，不用循环或串联规避。
- 必须共用 Bash 时每个逻辑步骤独占一行，不用分号或逻辑运算符串联步骤。同一任务内可直接校验输入、处理错误。需 Agent 审阅中间结果时拆开调用，先核对并说明发现及下一步依据。
- **每段后**按各步输出、错误和可核实的退出状态简报。即使整段成功也查中间错误。异常或中断时逐步说明成功、失败、未执行或无法确认及依据。前置失败则停止依赖步骤，说明仍可独立检查的理由。
- 常驻程序启动后报告状态、就绪验证和停止方法。请求停止后核实退出再报告。
- 从首次查询起核对主机、工作目录、命令、参数、辅助程序、输入来源及宿主权限。
- 只读也可能联网。Git 的 `fetch`、索引、引用及配置更新均写本地。仓库要求与上层限制冲突时报告，不自动改全局配置。源码验证和已安装服务重载分别核实。
- 仅工具能力不足时可在授权内等效补足，保留原检查。拒绝、失败、部分成功或结果不明时先核实现场，不得换入口重试。
- 命令正文逐层用中文注释说明目的、范围、影响结果的参数与分支及写入或删除对象。只读操作和单个内嵌表达式也适用，不泄露敏感信息。
- Bash、Python 用 `#`，JavaScript 用 `//`。每个 jq 过滤器在单引号内先写 `#` 注释，另起一行写表达式。不支持注释时在调用处说明。
- 执行或展示前检查各层引号、注释和真实换行，避免截断续行或混入数据。交付复用实测核对过输出和退出状态的命令原文。

## 子代理

### 创建子代理

创建子代理前，先检查 `agents` 中已定义的角色。只要有角色能满足任务需求，就使用该角色创建子代理。只有当所有已有角色都无法满足需求时，才可使用全新的指令创建子代理。

## Skill 管理与工具调用

### Skill 触发条件

下表均属 [Dev Toolkits](https://github.com/john-z-huang/dev-toolkits)。直接读 `~/.agents/skills/dev-agent-toolkit/<skill-name>/SKILL.md`，不先探测其他目录或读取父级导航。

入口与业务条件叠加，管道不决定入口。先加载命中项及必要 Hook，再执行对应动作，包括首次读取任务材料。复用有效内容，任务、范围或状态变化时仅补查受影响项。

| 何时加载 | Skill |
|---|---|
| 首次生成、展示或执行命令，准备或切换运行环境 | `shell-commands-and-runtimes` |
| 跨文件分析、修改项目或验证页面，单纯精确查找、读日志和机械替换除外 | `code-analysis-and-editing` |
| Python 或 Node.js 项目的格式化、静态分析、类型检查及相关配置，含只读检查 | `code-lint-format` |
| Git 分支、工作树、同步、冲突、暂存、提交及命令稿审阅 | `git-repository-workflows` |
| GitHub 查询、Issue、PR、审查、推送、合并或清理，含连接器直连 | `github-issues-and-pull-requests` |
| 自有项目 Issue 或 PR 交付前的最终验证、合并前复核 | `project-versioning` |
| 直接使用 `dev-toolkits-cli`。仅用 `mcp-client-cli` 不触发 | `local-cli-tools` |
| 本地 MCP 调用（含 `mcp-client-cli`）、资源发现、服务管理或 Dev Toolkits 及 Skill 安装更新。宿主连接器直连不触发 | `local-mcp-tools` |
| 外发项目内容、输入审核、OpenAI 判断或生成请求 | `api-input-review-and-content-generation` |
| 读取、引用、整理历史会话或生成交接摘要 | `session-history` |

### Skill 安装、加载与验收

- 其他自定义 Skill 默认创建或安装在 `~/.agents/skills/<skill-name>`。`~/.codex/skills` 留给 OpenAI 系统或官方 Skill 及兼容入口。
- 所需 Skill 缺失、不可读或加载异常时暂停依赖步骤，不凭记忆补规则。交付时报告原因及路径或 URI，每会话一次。
- 首次读取入口及其依赖本身不递归触发加载。优先用宿主文件读取能力。必须用命令时仍遵守命令审计和解释器规则。本地缺失且允许 MCP 时可从已核实的服务读取，仍不可用再按缺失处理。

Skill 入口、Hook、参考指令及相关全局触发规则的最终验收仅接受 **`gpt-6-luna`、`reasoning_effort=xhigh`**。

1. 选覆盖改动的代表任务，预定结果、关键步骤与限制。
2. 创建不继承编写者上下文的新子代理，让它自行发现并使用待验版本。按文首规则完成初始化后，只给实际需求和必要材料，不提示解法或中途纠偏。
3. 核对操作记录和产物，确认 Skill 选用正确、授权合规、结果完整准确可查。检查无效重试、重复读取和不必要的工具降级，不为省调用漏查或省略验证。
4. 记录模型、推理强度、指令版本、任务、依据和结论。未实测或证据不足标“未验证”。指令含糊导致失败时修正后用原任务独立复验。

### 工具入口与 OpenAI API 授权

- 遵守用户指定的入口。加载指令不授予安装、执行、写入或外发权限。
- 按工具说明和实际参数核对联网、写入与外发权限。离线任务只用当前参数下不联网的方法。工具或 Skill 的安装、登记和更新须另有授权。

用户已授权 Code Agent 通过本地 MCP Server 或 CLI 方法向已配置的 OpenAI API 端点发送当前任务必需的最少项目内容（如源码片段、文档、Git 差异、测试输出），用于输入审核和业务请求，无需逐次确认。

仍须遵守用户外发限制、宿主审批和工具输入审核。禁止把密钥、令牌等凭据作为项目内容发送。授权不含直接调用 API 或向其他外部服务发送项目内容。

## 运行 Shell 命令的规范

### 解释器选择与双版本脚本

用户明确指定 Shell 时优先遵从。已有脚本遵守项目约定和 shebang，Zsh 脚本核实本机 5.9 兼容性，不擅自升级或改写。容器和远端在目标环境探测，通用命令优先 `sh`，不用它执行 Bash 文件。

**先核实目标环境。** 检查 `command -v bash`、`/opt/homebrew/bin/bash`、`/usr/local/bin/bash`、`/bin/bash` 等候选，对可执行路径分别用 `--version` 核对主、次版本，按数值判断特性支持。本机优先可用的 Homebrew Bash 5.x，Zsh 仅作启动器。终端支持 `shell` 时指定实际选定路径。执行 Bash 任务前若无可用的 Bash ≥3.2，停止并说明原因。下文及 Skill 的示例路径均以实测为准，版本不足时同步调整语法。

- **长期维护的脚本文件必须交付两版**，无论本机装了哪个版本。先按下列步骤生成，再选择运行版本。
- **临时文件和纯内联命令只写一版**，包括一次性 here-document 和接收管道而临时落盘的脚本。优先使用目标环境可用的现代 Bash 语法。没有可用的高版本 Bash 时只写 Bash 3.2 兼容语法，不要求配套文件。

长期维护脚本的生成和验证顺序如下。

1. **先写现代版**。原名如 `export.sh`，用 `#!/usr/bin/env bash`。按语义充分选用 Bash 4.0 至最新稳定版的语法和内建命令，优先保证结构清晰、语义明确、易读。文件头注明实际最低主、次版本，不统一标 4.0。
2. **再派生兼容版**。逐项等价改写为 Bash 3.2，使用 `#!/bin/bash`，能独立运行。保留原件，同目录扩展名前加 `_compatible`（如 `export_compatible.sh`），无扩展名直接追加。后续按同一顺序同步。
3. **Agent 选版**。优先用达标解释器运行现代版，否则用 Bash ≥3.2 运行兼容版。显式执行 `"$bash_path" "$script_path" "${args[@]}"`，禁止因业务失败换版重跑。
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
- here-document 占用标准输入。业务数据用文件、内部管道或独立 here-document。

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
- **内联启动**。先用 `3<&0` 保存输入，再用 `<&3 3<&-` 恢复。无后续步骤用 `exec`。启动双版本脚本时按前文选版，在 `-s --` 后依次传解释器和脚本绝对路径及参数，末行用 `exec "$1" "$2" "${@:3}" <&3 3<&-`。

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

### Node.js 项目环境

核对 `package.json`、workspace 成员、模块类型、Node.js 版本、包管理器及锁文件。沿用项目目录、脚本和锁定策略。
