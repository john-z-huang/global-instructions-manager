"""Local-only, lossless synchronization of Codex TOML sections."""

from __future__ import annotations

import json
import re
import time
import tomllib
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

from codex_paths import home_paths
from global_instructions_manager import (
    MAX_BYTES,
    GlobalAgentsError,
    _backup,
    _check_directory_chain,
    _codex_directory,
    _digest,
    _lexists,
    _lock,
    _noreplace_rename,
    _publish_file,
    _read_regular,
    _require_write_support,
    _sync_directory,
)

# 只允许本地 Codex Schema 中可写成表的根键成为文件名。用途说明只写入空模块。
DESCRIPTIONS = {
    "agents": "管理子代理角色、并发数、嵌套深度和默认模型。",
    "analytics": "控制是否向 OpenAI 发送产品分析数据。",
    "approval_policy": "设置分项审批策略。使用 granular 表时，不能同时设置同名的字符串策略。",
    "apps": "管理连接器及其账号、工具的默认策略和单独权限。",
    "audio": "选择实时语音使用的麦克风、输入声道和扬声器。",
    "auto_review": "配置自动审批的审核策略、历史检索预算和超时时间。",
    "browser_use": "设置浏览器历史访问权限和各网站来源的访问规则。",
    "cloud": "管理云端提供的功能，包括云端技能的可用性。",
    "code_mode": "设置 Code Mode 会话的心跳间隔。",
    "computer_use": "指定桌面自动化可以访问的应用及各平台的访问规则。",
    "desktop": "保存桌面客户端偏好，包括按路径选择的打开方式。",
    "experimental_thread_store": "选择实验性会话存储后端。",
    "features": "管理 Codex 功能开关和各功能的运行参数。",
    "feedback": "控制 Codex 的产品反馈收集功能。",
    "ghost_snapshot": "保留旧版快照的文件忽略规则和警告选项，供兼容读取。",
    "goals": "限制目标任务可设置的最大令牌预算。",
    "history": "设置本地输入历史文件 history.jsonl 的保存方式和大小上限。",
    "hooks": "按生命周期事件配置钩子的匹配规则、处理程序和启用状态。",
    "marketplaces": "按名称登记插件市场及其来源。",
    "mcp_enterprise_managed_auth": "为采用企业托管认证的 MCP 服务与插件配置共享身份提供商。",
    "mcp_servers": "按服务名配置 MCP 的本地启动命令或远程连接方式。",
    "memories": "控制跨会话记忆的存储版本、提取、整合和使用。",
    "model_providers": "注册自定义模型提供商，配置接口地址、认证方式和请求参数。",
    "notice": "记录产品提示的显示偏好和模型迁移状态。",
    "orchestrator": "控制编排器可用的 MCP 和技能集成。",
    "otel": "设置 OpenTelemetry 日志、指标与追踪数据的导出方式。",
    "permissions": "定义可按名称选用的权限方案，包括文件系统和网络访问边界。",
    "plugins": "配置插件的默认启用状态及单个插件的设置。",
    "profiles": "定义内嵌配置档案，按所选档案覆盖模型、功能和界面设置。",
    "projects": "按本地项目路径保存信任级别等项目设置。",
    "realtime": "选择实时会话的传输协议、版本、语音和会话类型。",
    "responses": "控制模型响应的处理时机，包括流式处理和收到完整响应后再处理。",
    "responses_api_metadata": "设置随 Responses API 请求发送的元数据。请勿在此填写凭据。",
    "rollout_trace": "限制本地会话轨迹的总大小和单条记录的载荷大小。",
    "sandbox_workspace_write": "设置工作区写入沙箱的附加可写目录、临时目录和网络访问权限。",
    "shell_environment_policy": "控制 Shell 子进程继承、过滤和显式设置的环境变量。",
    "skills": "管理技能的启用状态、目录展示、指令注入和上下文预算。",
    "tool_suggest": "设置可向用户推荐的连接器和插件，以及推荐排除规则。",
    "tools": "配置内置工具的可用性和行为，包括网页搜索及图像生成等工具。",
    "tui": "设置终端界面的主题、快捷键、渲染方式和交互偏好。",
    "windows": "配置 Windows 专用的沙箱后端和 MXC 选项。",
}
GROUPS = {"base.toml": (), **{f"{key}.toml": (key,) for key in DESCRIPTIONS}}
STATE_VERSION = 4
OLD_MCP = "mcp-servers.toml"

# 按各版本的原始归属重建旧指纹，先处理未同步编辑，最后再按新布局拆分。
V2_GROUPS = {
    "base.toml": (),
    "features.toml": ("features",),
    "agents.toml": ("agents",),
    "permissions.toml": (
        "permissions",
        "sandbox_workspace_write",
        "shell_environment_policy",
    ),
    "plugins.toml": ("plugins", "marketplaces", "apps"),
    "skills.toml": ("skills",),
    "projects.toml": ("projects",),
    OLD_MCP: ("mcp_servers",),
}
V3_GROUPS = {
    **V2_GROUPS,
    "memories.toml": ("memories",),
    "desktop.toml": ("desktop",),
    "tui.toml": ("tui",),
    "notice.toml": ("notice",),
}
LAYOUTS = {1: V2_GROUPS, 2: V2_GROUPS, 3: V3_GROUPS, STATE_VERSION: GROUPS}
OWNERS = {
    version: {key: name for name, keys in groups.items() for key in keys}
    for version, groups in LAYOUTS.items()
}
STATE = ".sync.json"
LIVE = "config.toml"


def _parse(raw: bytes, label: str) -> dict:
    if len(raw) > MAX_BYTES:
        raise GlobalAgentsError(f"{label} 超过大小上限")
    try:
        return tomllib.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        # 解析器的错误上下文可能含令牌、服务器名和私人路径。
        raise GlobalAgentsError(f"{label} 不是有效的 UTF-8 TOML") from None


@dataclass
class Block:
    module: str
    table: bool
    raw: bytes


def _statements(lines: list[bytes]):
    """Yield complete statements. Do not treat array/string contents as headers."""
    i = 0
    while i < len(lines):
        start = i
        line = lines[i].lstrip()
        i += 1
        if not line or line.startswith(b"#"):
            continue
        # 完整文档已通过 tomllib 校验。从当前语句起点试读，跨行时只在可能结束处重试。
        while True:
            try:
                parsed = tomllib.loads(b"".join(lines[start:i]).decode())
                break
            except tomllib.TOMLDecodeError:
                while i < len(lines):
                    i += 1
                    if any(end in lines[i - 1] for end in (b"]", b"}", b'"""', b"'''")):
                        break
                else:
                    raise GlobalAgentsError("无法确定 TOML 语句边界") from None
        yield start, i, line.startswith(b"["), next(iter(parsed))


def _blocks(raw: bytes, label: str, *, version: int = STATE_VERSION) -> list[Block]:
    """Keep one block per root assignment or entire table, with adjacent comments."""
    doc = _parse(raw, label)
    lines = raw.splitlines(keepends=True)
    starts: list[tuple[int, str, bool]] = []
    inside_table = False
    previous_end = 0
    for start, end, header, key in _statements(lines):
        if header or not inside_table:
            # 紧挨标题的整行注释随标题移动，段落间的空行留给上一段。
            while start > previous_end and lines[start - 1].lstrip().startswith(b"#"):
                start -= 1
            module = OWNERS[version].get(key, "base.toml")
            if (
                version == STATE_VERSION
                and module == "base.toml"
                and (header or isinstance(doc[key], dict))
            ):
                raise GlobalAgentsError(
                    f"{label} 有未登记的顶层分组，请核对 Codex 配置定义和模块清单"
                )
            # 字符串审批策略是普通根赋值，只有 granular 等表形式使用独立模块。
            if key == "approval_policy" and isinstance(doc[key], str):
                module = "base.toml"
            starts.append((start if starts else 0, module, header))
        previous_end = end
        inside_table |= header
    if not starts and raw:
        return [Block("base.toml", False, raw)]
    result = []
    for i, (start, module, table) in enumerate(starts):
        stop = starts[i + 1][0] if i + 1 < len(starts) else len(lines)
        result.append(Block(module, table, b"".join(lines[start:stop])))
    return result


def _partition(
    raw: bytes, *, version: int = STATE_VERSION
) -> tuple[dict[str, bytes], str | None]:
    """按模块收集内容，记录文件末尾无需拼接分隔符的模块。"""
    parts: dict[str, list[bytes]] = {name: [] for name in LAYOUTS[version]}
    blocks = _blocks(raw, LIVE, version=version)
    for block in blocks:
        parts[block.module].append(block.raw)
    return {name: b"".join(chunks) for name, chunks in parts.items()}, blocks[
        -1
    ].module if blocks else None


def _raw_parts(raw: bytes, *, version: int = STATE_VERSION) -> dict[str, bytes]:
    return _partition(raw, version=version)[0]


def _portable_parts(parts: dict[str, bytes]) -> dict[str, bytes]:
    return {name: home_paths(data, expand=False) for name, data in parts.items()}


def split_document(raw: bytes) -> dict[str, bytes]:
    """Keep portable paths only in the editable modules."""
    return _portable_parts(_raw_parts(raw))


def _payload(name: str, raw: bytes) -> bytes:
    """纯注释模块没有运行配置，已有配置中的注释仍然逐字保留。"""
    if name != "base.toml" and raw and not _parse(raw, name):
        return b""
    return raw


def _module_file(name: str, payload: bytes) -> bytes:
    if payload or name == "base.toml":
        return payload
    key = name.removesuffix(".toml")
    return f"# {DESCRIPTIONS[key]}\n".encode()


def _module_blocks(
    name: str, raw: bytes, *, version: int = STATE_VERSION
) -> list[Block]:
    blocks = _blocks(raw, name, version=version)
    if any(b.module != name for b in blocks):
        raise GlobalAgentsError(f"{name} 含不属于该模块的字段或独立注释，已停止")
    return blocks


def _line_ending(raw: bytes) -> bytes:
    return b"\r\n" if b"\r\n" in raw else b"\n"


def _separated(raw: bytes, newline: bytes) -> bytes:
    """在下一块之前结束当前行，避免末尾注释被归给下一块。"""
    if not raw:
        return raw
    terminated = raw if raw.endswith(b"\n") else raw + newline
    if not terminated.rsplit(b"\n", 2)[-2].lstrip().startswith(b"#"):
        return terminated
    # 多行字符串的结束行也可能以 # 开头，只有语句之外的注释才需要空行。
    lines = raw.splitlines(keepends=True)
    if any(end == len(lines) for _, end, _, _ in _statements(lines)):
        return terminated
    return terminated + newline


def merge_document(
    live: bytes, modules: dict[str, bytes], *, version: int = STATE_VERSION
) -> bytes:
    """Reuse the live layout, including interleaved tables and repeated arrays."""
    original = _blocks(live, LIVE, version=version)
    modules = {
        name: home_paths(_payload(name, data), expand=True)
        for name, data in modules.items()
    }
    pending: dict[tuple[bool, str], deque[bytes]] = defaultdict(deque)
    for name, data in modules.items():
        for block in _module_blocks(name, data, version=version):
            pending[block.table, name].append(block.raw)

    result: list[bytes] = []
    # 根赋值必须排在所有表之前。每个模块内的顺序由模块自身决定。
    for is_table in (False, True):
        for block in original:
            if block.table == is_table:
                queue = pending[is_table, block.module]
                if queue:
                    result.append(queue.popleft())
        for name in LAYOUTS[version]:
            result.extend(pending[is_table, name])
    newline = _line_ending(live)
    merged = b"".join(
        piece if i == len(result) - 1 else _separated(piece, newline)
        for i, piece in enumerate(result)
    )
    # 必须能重新拆回同样的模块，拒绝会改变注释归属或表作用域的拼接。
    for name, data in _raw_parts(merged, version=version).items():
        if data != modules[name] and data != _separated(modules[name], newline):
            raise GlobalAgentsError(
                f"{name} 合并后边界发生变化，请检查段首空行或段尾注释"
            )
    return merged


def _state(parts: dict[str, bytes]) -> bytes:
    record = {
        "version": STATE_VERSION,
        "modules": {name: _digest(data) for name, data in parts.items()},
    }
    return (json.dumps(record, sort_keys=True, indent=2) + "\n").encode()


def _baseline(raw: bytes) -> tuple[int, dict[str, str]]:
    try:
        record = json.loads(raw)
        hashes = record["modules"]
        version = record["version"]
        if (
            type(version) is int
            and version in LAYOUTS
            and isinstance(hashes, dict)
            and hashes.keys() == LAYOUTS[version].keys()
            and all(
                isinstance(h, str) and re.fullmatch("[0-9a-f]{64}", h)
                for h in hashes.values()
            )
        ):
            return version, hashes
    except (ValueError, KeyError, TypeError, RecursionError):
        pass
    raise GlobalAgentsError("config.d/.sync.json 损坏或版本不兼容，已停止")


def _read(path: Path) -> bytes | None:
    if not _lexists(path):
        return None
    return _read_regular(path, label=path.name)[0]


def _snapshot(home: Path) -> dict[Path, bytes | None]:
    directory = home / "config.d"
    _check_directory_chain(directory)
    if directory.exists() and any(
        p.name not in GROUPS and p.name != OLD_MCP for p in directory.glob("*.toml")
    ):
        raise GlobalAgentsError("config.d 有未登记的 TOML，拒绝忽略或覆盖")
    return {
        p: _read(p)
        for p in (
            home / LIVE,
            directory / STATE,
            directory / OLD_MCP,
            *(directory / n for n in GROUPS),
        )
    }


def _reconcile(
    operation: str,
    live: bytes,
    disk: dict[str, bytes | None],
    state: bytes | None,
    prefer: str | None,
) -> tuple[bytes, list[str]]:
    if state is None:
        current = split_document(live)
        if operation == "merge":
            raise GlobalAgentsError("请先用 config split 建立同步基线")
        # 允许首次拆分中断后恢复，拒绝接管内容不同的未知文件。
        if any(
            data is not None
            and home_paths(_payload(name, data), expand=False) != current[name]
            for name, data in disk.items()
            if name in GROUPS
        ):
            raise GlobalAgentsError("缺少同步基线且已有模块与运行配置不同，拒绝覆盖")
        return (live if operation == "split" else home_paths(live, expand=True)), []

    version, baseline = _baseline(state)
    # 比对旧布局的完整模块，避免将从共享模块移出的设置误判为删除。
    for name, data in disk.items():
        if name not in baseline and data is not None:
            raise GlobalAgentsError(f"旧同步记录未登记 {name}，请先核对文件和升级备份")
    raw, last_module = _partition(live, version=version)
    current = _portable_parts(raw)
    original = raw if version == 1 else current
    newline = _line_ending(live)
    selected = current.copy()
    conflicts = []
    for name in current:
        data = disk[name]
        if data is None:
            raise GlobalAgentsError(f"缺少 {name}，请恢复文件。清空模块请保留空文件")
        if version == STATE_VERSION:
            data = _payload(name, data)
        _module_blocks(name, data, version=version)
        portable = home_paths(data, expand=False)
        if portable == current[name]:
            continue
        if operation == "merge":
            # 单向合并以模块为准，包括运行文件单侧新增、修改或删除的配置。
            selected[name] = portable
            continue
        local = data if version == 1 else portable
        prior_live = original[name]
        if version == STATE_VERSION:
            # 缺少该分组的运行文件与仅有用途注释的模块具有同一个基线。
            local = _module_file(name, local)
            prior_live = _module_file(name, prior_live)
        local_changed = _digest(local) != baseline[name]
        if local_changed and version == STATE_VERSION and name != last_module:
            # 基线记录运行文件拆出的模块，可能包含拼接时补上的分隔换行。
            separated = _separated(local, newline)
            if separated != local:
                local_changed = _digest(separated) != baseline[name]
        live_changed = _digest(prior_live) != baseline[name]
        if local_changed and live_changed:
            if prefer is None:
                conflicts.append(name)
            elif prefer == "modules":
                selected[name] = portable
        elif local_changed:
            if operation == "split":
                conflicts.append(name)
            else:
                selected[name] = portable
    if conflicts or operation == "split":
        return live, conflicts
    if selected == current:
        return home_paths(live, expand=True), []
    return merge_document(live, selected, version=version), []


def _stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S") + f".{time.time_ns() % 1_000_000_000:09d}"


def _write_changes(
    home: Path,
    snapshot: dict[Path, bytes | None],
    changes: dict[Path, bytes | None],
    backup_path: Path | None,
    module_backup: Path | None,
    stamp: str,
) -> None:
    _require_write_support()
    directory = home / "config.d"
    with _lock(home / ".config.toml.global-instructions-manager.lock"):
        if _snapshot(home) != snapshot:
            raise GlobalAgentsError("配置在预览后发生变化，请重新检查")
        if backup_path:
            live = snapshot[home / LIVE]
            assert live is not None
            _backup(backup_path, live)
        if not changes:
            return
        directory.mkdir(mode=0o700, exist_ok=True)
        _check_directory_chain(directory)
        # 升级时在模块目录之外保存整套旧模块和旧基线，避免留下带绝对路径的副本。
        if module_backup:
            module_backup.mkdir(mode=0o700)
            _check_directory_chain(module_backup)
            for path, prior in snapshot.items():
                if path.parent == directory and prior is not None:
                    _backup(module_backup / path.name, prior)
            _sync_directory(home)
        else:
            for path in changes:
                prior = snapshot[path]
                if prior is not None and path.name in GROUPS:
                    _backup(directory / f".{path.name}.{stamp}.bak", prior)
        if _snapshot(home) != snapshot:
            raise GlobalAgentsError("备份期间发生外部修改，已停止")
        for path, data in changes.items():
            _check_directory_chain(path.parent)
            if path.name == STATE and _snapshot(home) != {
                **snapshot,
                **changes,
                path: snapshot[path],
            }:
                raise GlobalAgentsError("发布期间发生外部修改，已保留原同步基线")
            if _read(path) != snapshot[path]:
                raise GlobalAgentsError(f"{path.name} 已被外部修改，已停止")
            if data is None:
                # 新文件就绪后才退役旧拼写。原件保留在本地备份中，禁止覆盖同名备份。
                if path != directory / OLD_MCP or not module_backup:
                    raise GlobalAgentsError("仅升级时可移走旧版 MCP 模块")
                retired = directory / f".{OLD_MCP}.{stamp}.bak"
                _noreplace_rename(path, retired)
                _sync_directory(directory)
                if _read(retired) != snapshot[path]:
                    raise GlobalAgentsError(
                        "旧版 MCP 模块在迁移期间发生变化，请核对备份"
                    )
                continue
            _publish_file(
                path.parent,
                path,
                data,
                0o600,
                replace=snapshot[path] is not None,
                expected=snapshot[path],
            )
            if _read(path) != data:
                raise GlobalAgentsError(f"{path.name} 回读不一致，请核对备份和同步状态")
        if _snapshot(home) != {**snapshot, **changes}:
            raise GlobalAgentsError("同步期间有其他写入，请重新运行 config diff")


def _run(
    operation: str, dry_run: bool, prefer: str | None, backup_name: str | None
) -> dict:
    home = _codex_directory()
    if home.is_relative_to(Path(__file__).resolve().parent):
        raise GlobalAgentsError("禁止将个人配置和备份写入管理器仓库")
    directory = home / "config.d"
    target = home / LIVE
    snapshot = _snapshot(home)
    live = snapshot[target]
    state = snapshot[directory / STATE]
    preview = dry_run or operation in ("diff", "validate")
    if live is None and operation != "restore":
        raise GlobalAgentsError("未找到 ~/.codex/config.toml，请先创建或恢复")
    stamp = _stamp()
    changes: dict[Path, bytes | None] = {}
    old_mcp = directory / OLD_MCP
    if snapshot[old_mcp] is not None and (
        state is None
        or (operation != "restore" and _baseline(state)[0] == STATE_VERSION)
    ):
        raise GlobalAgentsError("未登记的 mcp-servers.toml，请先核对旧版配置")
    conflicts: list[str] = []
    to_live: list[str] = []
    to_modules: list[str] = []
    if operation != "backup":
        if operation == "restore":
            if not backup_name or not re.fullmatch(
                r"config\.toml\.bak\.[0-9][0-9.-]*", backup_name
            ):
                raise GlobalAgentsError("请仅提供本机 config.toml.bak.* 备份文件名")
            merged = _read_regular(home / backup_name, label="配置备份")[0]
        else:
            assert live is not None
            disk = {name: snapshot[directory / name] for name in (*GROUPS, OLD_MCP)}
            merged, conflicts = _reconcile(operation, live, disk, state, prefer)
        if not conflicts:
            merged_parts, last_module = _partition(merged)
            parts = _portable_parts(merged_parts)
            newline = _line_ending(merged)
            if operation != "restore" and live is not None and merged != live:
                previous = _raw_parts(live)
                to_live = [
                    name
                    for name, data in merged_parts.items()
                    if data != previous[name]
                ]
            for name, payload in parts.items():
                _module_blocks(name, payload)
                prior = snapshot[directory / name]
                data = _module_file(name, payload)
                parts[name] = data
                if data == prior:
                    continue
                if operation != "restore" and prior:
                    # 纯说明留在模块里，拼接所需的分隔换行只留在运行文件里。
                    if (
                        not payload
                        and name != "base.toml"
                        and not _payload(name, prior)
                    ):
                        continue
                    if (
                        name != last_module
                        and data.startswith(prior)
                        and data == _separated(prior, newline)
                    ):
                        continue
                to_modules.append(name)
                changes[directory / name] = data
            if snapshot[old_mcp] is not None:
                changes[old_mcp] = None
            if live != merged:
                changes[target] = merged
            if state != _state(parts):
                changes[directory / STATE] = _state(parts)
    # 旧版升级或显式恢复时完整备份。恢复不能依赖旧同步记录仍然可读。
    module_backup = None
    if (
        changes
        and state is not None
        and (operation == "restore" or _baseline(state)[0] < STATE_VERSION)
    ):
        module_backup = home / f"config.d.bak.{stamp}"
        # 先发布新模块。若中途退出，旧基线会拒绝接管它，避免把已拆分的
        # base.toml 误判为用户删除了设置。同步记录仍然最后发布。
        new_modules = {
            path: data
            for path, data in changes.items()
            if path.name in GROUPS and snapshot[path] is None
        }
        changes = {**new_modules, **changes}
    backup = None
    if (
        live is not None
        and not conflicts
        and (
            target in changes or operation == "backup" or state is None or module_backup
        )
    ):
        backup = home / f"{LIVE}.bak.{stamp}"
    if not preview and not conflicts and (changes or backup):
        _write_changes(home, snapshot, changes, backup, module_backup, stamp)
    return {
        "ok": not conflicts,
        "operation": operation,
        "dry_run": preview,
        "changed": not preview and bool(changes or backup),
        "conflicts": conflicts,
        "to_live": to_live,
        "to_modules": to_modules,
        "backup_name": backup.name if backup else None,
        "module_backup_name": module_backup.name if module_backup else None,
        "files": [str(p.relative_to(home)) for p in changes],
    }


def manage_config(
    operation: str,
    *,
    dry_run: bool = False,
    prefer: str | None = None,
    backup_name: str | None = None,
) -> dict:
    if operation not in {
        "split",
        "merge",
        "sync",
        "diff",
        "validate",
        "backup",
        "restore",
    }:
        raise GlobalAgentsError("未知配置操作")
    if prefer is not None and (
        operation != "sync" or prefer not in {"live", "modules"}
    ):
        raise GlobalAgentsError("仅 config sync 支持选择冲突来源")
    try:
        return _run(operation, dry_run, prefer, backup_name)
    except OSError:
        raise GlobalAgentsError(
            "配置文件操作失败，请检查目录、权限和备份状态"
        ) from None
