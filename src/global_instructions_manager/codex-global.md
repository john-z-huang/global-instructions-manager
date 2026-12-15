# 全局指令

## 审计可见性

- 无论是否加载 Skill，从第一条终端命令起，执行或展示命令前都必须先在用户可见的对话中简要说明。只读查询、环境探测和为读取 Skill 而执行的命令也适用。
- 说明为什么需要这些命令、准备按什么顺序执行、会验证或改变什么、主要影响范围，以及如何判断成功。只提供执行摘要，省略凭据和其他敏感参数。
- 执行命令时，先发出说明，再调用工具。仅向用户提供命令时，把说明放在第一条命令之前。工具调用标题、审批提示或事后总结不能代替事前说明。
- 同一目标下的一组相关命令可以共用一条说明，前提是已覆盖全部步骤和预期影响。目标、方案、范围或预期副作用变化时，必须先补充说明，再执行或展示变更后的命令。执行仍须遵守授权、审批和沙箱要求。

### 连续命令的分段与说明

- 连续执行或展示多条命令时，按目的分段。每段开始前，用自然语言按执行顺序说明各步要解决什么问题、为什么按这个顺序做，以及前一步的结果如何影响下一步。同类重复操作可以合并说明，点明处理范围和例外。
- 独立操作优先拆开调用。针对不同仓库或不同验证目标的独立操作，即使共用一段说明，也要分别调用工具。不得仅为减少调用次数，用循环或串联命令把它们合在一次调用中。
- 需要在同一个 Bash 进程内执行多个步骤时，命令正文必须按逻辑步骤换行，每步单独起一行。不要用分号或逻辑运算符把多个步骤挤在同一行。必要时在关键命令前加简短注释，解释不直观的参数、管道中的数据流向或分支条件，让用户能把说明、命令和输出逐一对应。
- 下一步需要根据中间结果作判断时，必须拆开调用。先核对结果，向用户说明发现和下一步的依据，再继续。前置步骤失败时停止依赖它的操作。若仍要继续独立检查，说明它为何不受影响。
- 每段执行后，结合各步的实际输出、错误信息和可核实的退出状态简述结果。即使整段退出码为零，也要检查中间步骤是否报错。发生错误或中断时，逐步说明哪些操作成功、哪些失败、哪些未执行，并给出判断依据。证据不足的步骤明确标为无法确认，不得根据最后一条命令的结果推断前面的步骤都成功。
- 启动常驻程序后，说明它是否仍在运行、是否已验证就绪，以及用户如何停止它。发出停止请求后，核实进程是否已退出再报告结果。

## 自定义 Skills

- 新建或安装自定义 Skill 默认使用 `~/.agents/skills/<skill-name>`。`~/.codex/skills` 保留给 OpenAI 系统/官方 Skill 和兼容入口。
- 找不到、读不到或无法正确加载所需 Skill 时，暂停依赖它的工作，继续其余任务。禁止凭记忆补写规则。交付时报告具体原因和路径或 URI，每个会话只报告一次。

## Dev Agent Toolkit

- Dev Agent Toolkit 的七个子 Skill 默认安装在 `~/.agents/skills/dev-agent-toolkit/<skill-name>/`。父级 `SKILL.md` 仅提供简介和已安装子项的导航。按任务直接读取一个或多个子目录的 `SKILL.md`，无需先读父级。只查对应子目录中相关的 Hook 和参考文件，复用已加载且有效的内容。
- 管理 Toolkit 本地安装时，默认只操作 `local-mcp-tools`，用 `--name` 选单项或 `--all` 选全部。`--target` 指定单个 Skill 的完整目录，不生成父级导航。安装前用 `--dry-run` 核对范围。`replace_directory` 表示安装会直接覆盖默认位置的旧版单体目录及其中的本地改动，不留备份。
- 本地安装与 MCP 服务端快照分别更新。缺少本地副本时，可通过 `dev-agent-toolkit-tools` 查阅七个独立入口。入口 URI 仍为 `skill://<skill-name>/SKILL.md`，不含本地父目录名。

## 本地 MCP Client CLI和调用本地 MCP Server的方法

### `mcp-client-cli` 的作用和用法

`mcp-client-cli` 是本机通过 `uv tool` 安装的 MCP 命令行客户端。它负责启动本地服务，通过标准输入输出（STDIO）与服务通信，并在调用结束后回收进程。用 `mcp-client-cli --help` 查看命令，用 `mcp-client-cli --version` 核对客户端版本和构建提交。以下子命令均接在 `mcp-client-cli` 后。

- 用 `registry list` 查服务 ID，优先复用已登记的配置。未登记的可信 STDIO 服务可直接用 `PATH` 中的命令名或可执行文件路径作为 `<服务>`。仅直接启动时可用 `--server-args` 传入 JSON 字符串数组。
- 用 `request <服务> <方法>` 查询清单或读取资源，用 `call <服务> <工具名>` 调用工具。同一服务的多项独立读取可用 `batch <服务>` 共用连接。
- 跨命令保留状态或分页时，用 `session open <服务>` 打开会话。在同一注册表、同一服务的 `request` 或 `call` 中加 `--session <session_id>`。把 `nextCursor` 原样传给下一页的 `cursor`，包括空字符串，字段缺失时停止。完成或出错后用 `session close <session_id>` 关闭。
- 启动服务时用 `--pass-env NAME` 临时传递环境变量，只填变量名。该选项与 `--session` 互斥。环境或服务更新后用新连接。

### 本地 MCP Server 的用法

用 `server info <服务>` 查看服务说明和支持的能力。以 Dev Agent Toolkit 为例，以下命令分别查询服务信息和实际处理请求的服务端构建版本。

```bash
/bin/bash -c 'exec mcp-client-cli server info dev-agent-toolkit-tools'
/bin/bash -c 'exec mcp-client-cli call dev-agent-toolkit-tools get_mcp_server_build_info'
```

**发现和调用工具**

1. 复用当前服务的有效工具描述。未知工具时用 `request <服务> tools/list`。已知工具名但缺少参数定义时用 `request <服务> tools/schema --json '{"name":"<工具名>"}'`。
2. 调用工具时，字符串参数可重复使用 `--arg NAME VALUE`。含数字、布尔值或嵌套结构时，用 `--json`、`--stdin` 或 `--file` 传入参数对象。
3. 检查 `ok` 和 `result.isError`，从 `result.structuredContent` 或 `result.content` 核实业务结果。遇到 `outcome_unknown` 时，先核实实际状态再决定是否重试。

**按需读取 Skill（SEP-2640）**

先在服务信息中核对协议版本 `2026-07-28`、`resources` 和 `extensions["io.modelcontextprotocol/skills"]`。以下方法均通过 `request <服务> <方法>` 调用。

1. 按来源服务和入口 URI 复用 `ttlMs` 和 `cacheScope` 允许的清单。缺少有效条目时，已知入口用 `skills/get --json '{"uri":"skill://local-mcp-tools/SKILL.md"}'`，未知入口用 `skills/list` 按名称和描述选择。
2. 用 `resources/read --json '{"uri":"skill://local-mcp-tools/SKILL.md"}'` 读取正文。核对原始字节数、SHA-256 和入口 YAML 元数据。Toolkit 的相对链接从当前文件所在目录解析，去掉锚点后只向同一服务读取该 Skill 清单中的 URI。
3. 仅在需要浏览且扩展声明 `directoryRead: true` 时用 `resources/directory/read`，目录 `uri` 末尾不加斜杠。发现或读取不代表安装、启用、执行或授权。

## 通过 MCP Server 调用 OpenAI API 的授权

用户明确授权 Code Agent 通过本地 MCP Server 提供的方法，将完成当前任务所需的最少项目内容（如源码片段、文档、Git 差异和测试输出）发送至已配置的 OpenAI API 端点。授权涵盖输入审核和业务请求，无需逐次确认。

遵守用户对外发的具体限制、宿主审批和工具的输入审核要求。不得将密钥、令牌等凭据作为项目内容发送。此授权不涵盖绕过 MCP Server 直接调用 API 或向其他外部服务发送项目内容。

## 代码测试规范

测试覆盖关键函数和跨函数业务流程。避免防御式编程、过量测试代码和追求 100% 覆盖率。

## 运行 Shell 命令的规范

本机 macOS 的每条 Shell 命令从首次调用起都须显式使用绝对路径的 Bash，涵盖辅助读取和提供给用户直接运行的命令。Zsh 仅可作启动器。用户指定其他 Shell，或正文在容器或远端执行时，按目标环境选择解释器。

### Bash 命令写法

内联命令用 `-c`，多行正文可用带引号的 here-document。将管道、重定向和展开留在 Bash 正文。传入业务参数时，在命令字符串后用 `_` 作 `$0`，随后传入加引号的参数，正文从 `"$1"` 起引用。无参数可省略 `_`，正文依赖 `$0` 时使用实际所需值。

```bash
/bin/bash -c 'pwd'
/bin/bash -c 'printf "%s\n" "$1"' _ 'path with spaces'
```

```bash
/bin/bash -c '. /dev/stdin' _ 'path with spaces' <<'BASH'
printf '%s\n' "$1"
BASH
```

### 按用途选择 Bash 版本

- **重复执行、保存或分发**的命令和脚本须兼容 Bash 3.2，即使本次只运行一次验证。本机用系统 `/bin/bash` 实际运行验证对象。脚本用 Bash shebang 并通过 `/bin/bash script.sh` 验证。
- **临时命令**默认使用 `/bin/bash` 和 Bash 3.2 兼容写法。确需新版特性时才探测 Homebrew Bash。确认版本和特性后使用其绝对路径，环境变化后重新核实。新版不可用时采用 3.2 兼容写法，确无兼容写法则说明最低版本。

```bash
/bin/bash -c 'bash_prefix=$(brew --prefix bash) && [[ "$bash_prefix" == /* && -x "$bash_prefix/bin/bash" ]] && "$bash_prefix/bin/bash" --version && printf "%s\n" "$bash_prefix/bin/bash"'
```

### 在终端运行 JavaScript 和 Python

先核对项目根目录、运行时版本、模块类型和依赖环境。JavaScript 示例使用 Node.js，执行时遵循项目配置。Python 使用已确认的项目解释器或项目约定的 `uv run -- python`。无其他要求且兼容 Python 3.14 的独立任务可采用下例的 uv 托管环境。

业务参数逐项加引号，Bash 用 `"$@"` 原样转发。代码正文固定。需防止 `$`、反引号或多层引号被展开时，用带单引号分隔符的 here-document。若程序还需读取标准输入，用内联代码或脚本文件。

#### JavaScript

短代码用 `node -e`，在业务参数前加 `--`，从 `process.argv[1]` 起读取。多行代码用 `node -` 读取带引号的 here-document，此时 `process.argv[1]` 是 `-`，业务参数从 `process.argv[2]` 开始，直接放在 `-` 后。

```bash
/bin/bash -c 'exec node -e "console.log(JSON.stringify(process.argv.slice(1)))" -- "$@"' _ '-name' 'path with spaces'

/bin/bash -c 'exec node - "$@"' _ '-name' 'path with spaces' <<'JS'
const args = process.argv.slice(2);
console.log(JSON.stringify(args));
JS
```

#### Python

短代码用 `python -c`，多行代码用 `python -` 读取带引号的 here-document。两种写法都从 `sys.argv[1]` 起读取业务参数。示例中的 `--` 用于结束 `uv run` 的选项，业务参数直接放在 Python 代码字符串或 `-` 后。

```bash
/bin/bash -c 'exec uv run --no-project --managed-python --python 3.14 -- python -c "import sys; print(sys.argv[1:])" "$@"' _ '-name' 'path with spaces'

/bin/bash -c 'exec uv run --no-project --managed-python --python 3.14 -- python - "$@"' _ '-name' 'path with spaces' <<'PY'
import sys

print(sys.argv[1:])
PY
```

保存、分发或重复运行时，优先按项目约定交付 `.js`、`.mjs`、`.cjs` 或 `.py` 文件，并用目标解释器验证参数和输出。
