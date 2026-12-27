"""Local-only, lossless synchronization of Codex TOML sections."""

from __future__ import annotations

import json
import re
import time
import tomllib
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

from global_instructions_manager import (
    MAX_BYTES,
    GlobalAgentsError,
    _backup,
    _check_directory_chain,
    _codex_directory,
    _digest,
    _lexists,
    _lock,
    _publish_file,
    _read_regular,
    _require_write_support,
)

# 文件名来自固定清单，不把用户路径、服务器名或其他 TOML 键当作文件名。
GROUPS = {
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
    "mcp-servers.toml": ("mcp_servers",),
}
OWNER = {key: name for name, keys in GROUPS.items() for key in keys}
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


def _blocks(raw: bytes, label: str) -> list[Block]:
    """Keep one block per root assignment or entire table, with adjacent comments."""
    _parse(raw, label)
    lines = raw.splitlines(keepends=True)
    starts: list[tuple[int, str, bool]] = []
    inside_table = False
    previous_end = 0
    for start, end, header, key in _statements(lines):
        if header or not inside_table:
            # 紧挨标题的整行注释随标题移动，段落间的空行留给上一段。
            while start > previous_end and lines[start - 1].lstrip().startswith(b"#"):
                start -= 1
            starts.append((start if starts else 0, OWNER.get(key, "base.toml"), header))
        previous_end = end
        inside_table |= header
    if not starts and raw:
        return [Block("base.toml", False, raw)]
    result = []
    for i, (start, module, table) in enumerate(starts):
        stop = starts[i + 1][0] if i + 1 < len(starts) else len(lines)
        result.append(Block(module, table, b"".join(lines[start:stop])))
    return result


def split_document(raw: bytes) -> dict[str, bytes]:
    parts: dict[str, list[bytes]] = {name: [] for name in GROUPS}
    for block in _blocks(raw, LIVE):
        parts[block.module].append(block.raw)
    return {name: b"".join(chunks) for name, chunks in parts.items()}


def _module_blocks(name: str, raw: bytes) -> list[Block]:
    blocks = _blocks(raw, name)
    if any(b.module != name for b in blocks):
        raise GlobalAgentsError(f"{name} 含不属于该模块的字段或独立注释，已停止")
    return blocks


def merge_document(live: bytes, modules: dict[str, bytes]) -> bytes:
    """Reuse the live layout, including interleaved tables and repeated arrays."""
    original = _blocks(live, LIVE)
    pending: dict[tuple[bool, str], deque[bytes]] = defaultdict(deque)
    for name, data in modules.items():
        for block in _module_blocks(name, data):
            pending[block.table, name].append(block.raw)

    result: list[bytes] = []
    # 根赋值必须排在所有表之前。每个模块内的顺序由模块自身决定。
    for is_table in (False, True):
        for block in original:
            if block.table == is_table:
                queue = pending[is_table, block.module]
                if queue:
                    result.append(queue.popleft())
        for name in GROUPS:
            result.extend(pending[is_table, name])
    newline = b"\r\n" if b"\r\n" in live else b"\n"
    merged = b"".join(
        piece if piece.endswith(b"\n") or i == len(result) - 1 else piece + newline
        for i, piece in enumerate(result)
    )
    # 必须能重新拆回同样的模块，拒绝会改变注释归属或表作用域的拼接。
    for name, data in split_document(merged).items():
        if data != modules[name] and data != modules[name] + newline:
            raise GlobalAgentsError(
                f"{name} 合并后边界发生变化，请检查段首空行或段尾注释"
            )
    return merged


def _state(parts: dict[str, bytes]) -> bytes:
    record = {
        "version": 1,
        "modules": {name: _digest(data) for name, data in parts.items()},
    }
    return (json.dumps(record, sort_keys=True, indent=2) + "\n").encode()


def _baseline(raw: bytes) -> dict[str, str]:
    try:
        record = json.loads(raw)
        hashes = record["modules"]
        if (
            record["version"] == 1
            and isinstance(hashes, dict)
            and hashes.keys() == GROUPS.keys()
            and all(
                isinstance(h, str) and re.fullmatch("[0-9a-f]{64}", h)
                for h in hashes.values()
            )
        ):
            return hashes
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
        p.name not in GROUPS for p in directory.glob("*.toml")
    ):
        raise GlobalAgentsError("config.d 有未登记的 TOML，拒绝忽略或覆盖")
    return {
        p: _read(p)
        for p in (home / LIVE, directory / STATE, *(directory / n for n in GROUPS))
    }


def _reconcile(
    operation: str,
    live: bytes,
    disk: dict[str, bytes | None],
    state: bytes | None,
    prefer: str | None,
) -> tuple[bytes, list[str]]:
    current = split_document(live)
    if state is None:
        if operation == "merge":
            raise GlobalAgentsError("请先用 config split 建立同步基线")
        # 允许首次拆分中断后恢复，拒绝接管内容不同的未知文件。
        if any(
            data is not None and data != current[name] for name, data in disk.items()
        ):
            raise GlobalAgentsError("缺少同步基线且已有模块与运行配置不同，拒绝覆盖")
        return live, []

    baseline = _baseline(state)
    selected = current.copy()
    conflicts = []
    for name, data in disk.items():
        if data is None:
            raise GlobalAgentsError(f"缺少 {name}，请恢复文件。清空模块请保留空文件")
        _module_blocks(name, data)
        if data == current[name]:
            continue
        local_changed = _digest(data) != baseline[name]
        live_changed = _digest(current[name]) != baseline[name]
        if local_changed and live_changed:
            if prefer is None:
                conflicts.append(name)
            elif prefer == "modules":
                selected[name] = data
        elif local_changed:
            if operation == "split":
                conflicts.append(name)
            else:
                selected[name] = data
        elif live_changed and operation == "merge":
            conflicts.append(name)
    if conflicts or selected == current:
        return live, conflicts
    return merge_document(live, selected), []


def _stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S") + f".{time.time_ns() % 1_000_000_000:09d}"


def _write_changes(
    home: Path,
    snapshot: dict[Path, bytes | None],
    changes: dict[Path, bytes],
    backup_path: Path | None,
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
        # 先备份将被覆盖的模块。备份后再次核验所有输入，再按模块、主文件、基线顺序发布。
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
    changes: dict[Path, bytes] = {}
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
            disk = {name: snapshot[directory / name] for name in GROUPS}
            merged, conflicts = _reconcile(operation, live, disk, state, prefer)
        if not conflicts:
            parts = split_document(merged)
            if operation != "restore" and live is not None and merged != live:
                previous = split_document(live)
                to_live = [
                    name
                    for name, data in split_document(merged).items()
                    if data != previous[name]
                ]
            for name, data in parts.items():
                _module_blocks(name, data)
                if data != snapshot[directory / name]:
                    to_modules.append(name)
                    changes[directory / name] = data
            if live != merged:
                changes[target] = merged
            if state != _state(parts):
                changes[directory / STATE] = _state(parts)
    # 首次建档即保存完整原件。后续只有替换运行文件或手动备份才再备份运行文件。
    backup = None
    if (
        live is not None
        and not conflicts
        and (target in changes or operation == "backup" or state is None)
    ):
        backup = home / f"{LIVE}.bak.{stamp}"
    if not preview and not conflicts and (changes or backup):
        _write_changes(home, snapshot, changes, backup, stamp)
    return {
        "ok": not conflicts,
        "operation": operation,
        "dry_run": preview,
        "changed": not preview and bool(changes or backup),
        "conflicts": conflicts,
        "to_live": to_live,
        "to_modules": to_modules,
        "backup_name": backup.name if backup else None,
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
