"""Offline, backup-first management of Codex instructions and subagent profiles."""

import argparse
import ctypes
import difflib
import errno
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
import time
import tomllib
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

# Keep the on-disk v1 owner, metadata path and lock shared with older installations.
OWNER = "dev-agent-toolkit-tools"
SCHEMA = 1
MAX_BYTES = 2_000_000
TARGET_NAME = "AGENTS.md"
METADATA_NAME = ".AGENTS.md.dev-agent-toolkit.json"
LOCK_NAME = ".AGENTS.md.global-agents.lock"
SUBAGENT_DESCRIPTIONS = {
    "tio-primary-output": "实现功能、修复缺陷并自测",
    "tio-change-verification": "独立验证改动并检查回归",
    "tio-codebase-explorer": "只读分析代码和调用关系",
    "tio-git-operations": "执行已授权的 Git 操作",
}
SUBAGENTS = tuple(SUBAGENT_DESCRIPTIONS)
HOME_PLACEHOLDER = "{{HOME}}"
_MARKDOWN_LINK = re.compile(r"\]\(([^)]+)\)")
_PLACEHOLDER = re.compile(r"\{\{[^{}]*\}\}")
_MALFORMED_SINGLE_PLACEHOLDER = re.compile(
    r"(?<!\{)\{(?:HOME|[A-Z_][A-Z0-9_]*)\}(?!\})"
)


class GlobalAgentsError(Exception):
    """A safe, user-displayable local validation or update error."""


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _lexists(path: Path) -> bool:
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    except OSError:
        raise GlobalAgentsError("无法安全检查本地路径状态") from None
    return True


def _check_directory_chain(path: Path) -> None:
    """Reject symlinked ancestors and existing non-directories without resolving them."""
    absolute = Path(os.path.abspath(path))
    for item in reversed((absolute, *absolute.parents)):
        if item.is_symlink():
            raise GlobalAgentsError("目标或祖先目录是符号链接；拒绝继续")
        if _lexists(item) and not item.is_dir():
            raise GlobalAgentsError("目标或祖先不是普通目录；拒绝继续")


def _read_regular(path: Path, *, label: str) -> tuple[bytes, int]:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        raise GlobalAgentsError(f"{label}无法安全读取；检查文件类型和权限") from None
    try:
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1
                or info.st_size > MAX_BYTES
            ):
                raise GlobalAgentsError(f"{label}必须是独立普通文件且不超过大小上限")
            data = stream.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise GlobalAgentsError(f"{label}超过大小上限")
            return data, stat.S_IMODE(info.st_mode)
    except GlobalAgentsError:
        raise
    except OSError:
        raise GlobalAgentsError(f"{label}无法安全读取；检查文件类型和权限") from None


def _source_bytes(raw_source: str | None) -> tuple[bytes, str]:
    if raw_source is None:
        source = Path(__file__).resolve().with_name("codex-global.md")
        if source.is_symlink():
            raise GlobalAgentsError("默认模板不能是符号链接")
        data, _ = _read_regular(source, label="默认模板 codex-global.md")
        source_name = "bundled"
    else:
        if not raw_source or "\x00" in raw_source:
            raise GlobalAgentsError("--source 必须是有效的本地 Markdown 文件路径")
        source = Path(os.path.abspath(Path(raw_source).expanduser()))
        if source.is_symlink():
            raise GlobalAgentsError("--source 不能是符号链接")
        data, _ = _read_regular(source, label="--source")
        source_name = str(source)
    if not data or len(data) > MAX_BYTES:
        raise GlobalAgentsError("全局 AGENTS 指令源为空或超过大小上限")
    try:
        text = data.decode("utf-8")
    except UnicodeError:
        raise GlobalAgentsError("全局 AGENTS 指令源必须是 UTF-8 Markdown") from None
    if not text or "\x00" in text:
        raise GlobalAgentsError("全局 AGENTS 指令源为空或包含无效字符")
    return data, source_name


def _render(template: bytes, home: Path) -> bytes:
    try:
        text = template.decode("utf-8")
    except UnicodeError:
        raise GlobalAgentsError("全局 AGENTS 指令源必须是 UTF-8 Markdown") from None
    text = text.replace(HOME_PLACEHOLDER, str(home))
    if (
        "{{" in text
        or "}}" in text
        or _PLACEHOLDER.search(text)
        or _MALFORMED_SINGLE_PLACEHOLDER.search(text)
    ):
        raise GlobalAgentsError("全局 AGENTS 指令源包含未知或格式错误的占位符")

    home_prefix = str(home).rstrip("/") + "/"
    for link in _MARKDOWN_LINK.findall(text):
        parsed = urlsplit(link)
        if parsed.scheme or not parsed.path.startswith("/"):
            continue
        decoded = unquote(parsed.path)
        if decoded != str(home) and not decoded.startswith(home_prefix):
            raise GlobalAgentsError("全局 AGENTS 指令源包含非用户主目录的本地绝对链接")
        path = Path(decoded)
        if ".." in PurePosixPath(decoded).parts:
            raise GlobalAgentsError("全局 AGENTS 指令源包含越界本地链接")
        _check_directory_chain(path.parent)
        if path.is_symlink() or not _lexists(path):
            raise GlobalAgentsError("全局 AGENTS 指令源引用的本地文件缺失或为符号链接")
        _read_regular(path, label="全局 AGENTS 链接目标")
    return text.encode("utf-8")


def _parse_metadata_digest(data: bytes, target_name: str) -> str:
    try:
        value = json.loads(data)
        if (
            not isinstance(value, dict)
            or set(value) != {"schema", "owner", "target", "rendered_sha256"}
            or type(value["schema"]) is not int
            or value["schema"] != SCHEMA
            or value["owner"] != OWNER
            or value["target"] != target_name
            or not isinstance(value["rendered_sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", value["rendered_sha256"])
        ):
            raise ValueError
        return value["rendered_sha256"]
    except (ValueError, TypeError, KeyError, UnicodeError):
        raise GlobalAgentsError("全局 AGENTS 元数据无效；拒绝更新并保留现场") from None


def _codex_directory() -> Path:
    home = Path.home()
    if not home.is_absolute():
        raise GlobalAgentsError("无法确定绝对用户主目录")
    parent = home / ".codex"
    _check_directory_chain(parent)
    return parent


def _profile_bytes(name: str) -> bytes:
    source = Path(__file__).resolve().parent / "agents" / f"{name}.toml"
    _check_directory_chain(source.parent)
    data, _ = _read_regular(source, label=source.name)
    try:
        profile = tomllib.loads(data.decode("utf-8"))
    except (UnicodeError, tomllib.TOMLDecodeError):
        raise GlobalAgentsError(f"{source.name} 必须是有效的 UTF-8 TOML") from None
    if profile.get("name") != name:
        raise GlobalAgentsError(f"{source.name} 的 name 必须与文件名一致")
    for key in ("description", "developer_instructions"):
        value = profile.get(key)
        if not isinstance(value, str) or not value.strip():
            raise GlobalAgentsError(f"{source.name} 的 {key} 必须是非空字符串")
    return data


@dataclass(frozen=True, slots=True)
class _Snapshot:
    target_bytes: bytes | None
    target_mode: int | None
    metadata_bytes: bytes | None
    current_digest: str | None
    status: str

    def matches_managed(self, rendered: bytes) -> bool:
        return self.status == "managed" and self.target_bytes == rendered


def _snapshot(target: Path, metadata_path: Path) -> _Snapshot:
    target_exists = _lexists(target)
    metadata_exists = _lexists(metadata_path)
    if target.is_symlink() or metadata_path.is_symlink():
        raise GlobalAgentsError("全局 AGENTS 目标或元数据是符号链接；拒绝继续")
    target_bytes = target_mode = None
    if target_exists:
        target_bytes, target_mode = _read_regular(target, label="全局 AGENTS 目标")
    metadata_bytes = managed_digest = None
    if metadata_exists:
        metadata_bytes, _ = _read_regular(metadata_path, label="全局 AGENTS 元数据")
        managed_digest = _parse_metadata_digest(metadata_bytes, target.name)
    current_digest = _digest(target_bytes) if target_bytes is not None else None
    if current_digest is None:
        if managed_digest is not None:
            raise GlobalAgentsError("全局 AGENTS 元数据存在但目标缺失；拒绝自动修复")
        status = "missing"
    elif managed_digest is None:
        status = "unmanaged"
    elif current_digest != managed_digest:
        status = "locally_modified"
    else:
        status = "managed"
    return _Snapshot(target_bytes, target_mode, metadata_bytes, current_digest, status)


def _classify(
    snapshot: _Snapshot, rendered: bytes, *, adopt: bool, replace_local: bool
) -> tuple[str, str | None]:
    target_bytes = snapshot.target_bytes
    if snapshot.target_bytes is None:
        return "create", None
    if target_bytes == rendered:
        if snapshot.status == "unmanaged" and adopt:
            return "adopt_metadata", None
        if snapshot.status == "locally_modified":
            if not replace_local:
                return "repair_metadata", "replace_local"
            return "repair_metadata", None
        return "unchanged", None
    if snapshot.status == "unmanaged":
        return "adopt", None if adopt else "adopt"
    if snapshot.status == "locally_modified":
        return "replace_local", None if replace_local else "replace_local"
    return "update", None


def _metadata_bytes(rendered: bytes, target_name: str) -> bytes:
    value = {
        "schema": SCHEMA,
        "owner": OWNER,
        "target": target_name,
        "rendered_sha256": _digest(rendered),
    }
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode(
        "utf-8"
    )


def _backup_timestamp() -> int:
    return int(time.time())


def _backup_path(target: Path) -> Path:
    if target.name == TARGET_NAME:
        return target.with_name(f"AGENTS_BAK_{_backup_timestamp()}.md")
    # 备份不能被 Codex 当作另一个角色加载。
    return target.with_name(f".{target.name}.{_backup_timestamp()}.bak")


def _backup(path: Path, original: bytes) -> Path:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError:
        raise GlobalAgentsError(f"备份文件已存在，拒绝覆盖: {path.name}") from None
    except OSError:
        raise GlobalAgentsError("无法创建备份；目标保持不变") from None
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(original)
            stream.flush()
            os.fsync(fd)
    except OSError:
        raise GlobalAgentsError("写入备份失败；目标保持不变") from None
    finally:
        with suppress(OSError):
            os.close(fd)
    try:
        verified, _ = _read_regular(path, label="备份")
    except GlobalAgentsError:
        raise GlobalAgentsError("无法核验备份；目标保持不变") from None
    if verified != original:
        raise GlobalAgentsError("备份字节校验失败；目标保持不变")
    _sync_directory(path.parent)
    return path


def _sync_directory(path: Path) -> None:
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        # Directory fsync is unavailable on some supported filesystems; the
        # atomic file operation and its own fsync remain mandatory.
        pass


def _noreplace_rename(source: Path, target: Path) -> None:
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform == "darwin":
        function = libc.renamex_np
        function.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
        function.restype = ctypes.c_int
        result = function(os.fsencode(source), os.fsencode(target), 4)  # RENAME_EXCL
    elif sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        function = libc.renameat2
        function.argtypes = [
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_uint,
        ]
        function.restype = ctypes.c_int
        result = function(
            -100, os.fsencode(source), -100, os.fsencode(target), 1
        )  # RENAME_NOREPLACE
    else:
        raise GlobalAgentsError("当前平台不支持安全的原子文件发布；仅支持 macOS/Linux")
    if result != 0:
        code = ctypes.get_errno()
        if code in {errno.EEXIST, errno.ENOTEMPTY}:
            raise GlobalAgentsError("全局 AGENTS 目标在更新期间出现；目标保持不变")
        raise GlobalAgentsError(f"全局 AGENTS 原子发布失败（errno={code}）")


def _require_noreplace_support() -> None:
    if sys.platform == "darwin":
        if not hasattr(ctypes.CDLL(None), "renamex_np"):
            raise GlobalAgentsError("当前平台缺少安全的原子文件发布能力")
    elif sys.platform.startswith("linux"):
        if not hasattr(ctypes.CDLL(None), "renameat2"):
            raise GlobalAgentsError("当前平台缺少安全的原子文件发布能力")
    else:
        raise GlobalAgentsError("当前平台不支持安全的原子文件发布；仅支持 macOS/Linux")


def _cleanup_agents_stage(raw_fd: int | None, temporary: Path) -> None:
    """尽力释放未移交的描述符和暂存文件，保留原始发布错误。"""
    if raw_fd is not None:
        with suppress(OSError):
            os.close(raw_fd)
    try:
        temporary.unlink()
    except FileNotFoundError:
        pass
    except OSError:
        pass


def _publish_file(
    parent: Path,
    target: Path,
    data: bytes,
    mode: int,
    *,
    replace: bool,
    expected: bytes | None = None,
) -> None:
    try:
        fd, raw_temp = tempfile.mkstemp(prefix=f".{target.name}.stage-", dir=parent)
    except OSError:
        raise GlobalAgentsError("无法创建全局 AGENTS 暂存文件") from None
    temporary = Path(raw_temp)
    raw_fd: int | None = fd
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "wb") as stream:
            raw_fd = None
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        staged, _ = _read_regular(temporary, label="暂存文件")
        if staged != data:
            raise GlobalAgentsError("暂存文件校验失败")
        if replace:
            if expected is not None and not _file_matches(target, expected):
                raise GlobalAgentsError("暂存期间目标被外部修改，已停止替换")
            os.replace(temporary, target)
        else:
            _noreplace_rename(temporary, target)
        _sync_directory(parent)
    except GlobalAgentsError:
        raise
    except OSError:
        if _file_matches(target, data):
            raise GlobalAgentsError(
                "全局 AGENTS 发布后确认失败；文件状态不确定"
            ) from None
        raise GlobalAgentsError("全局 AGENTS 原子发布失败；目标保持不变") from None
    finally:
        _cleanup_agents_stage(raw_fd, temporary)


def _file_matches(path: Path, expected: bytes) -> bool:
    if not _lexists(path) or path.is_symlink():
        return False
    try:
        actual, _ = _read_regular(path, label="本地文件")
    except GlobalAgentsError:
        return False
    return actual == expected


@contextmanager
def _lock(path: Path):
    try:
        import fcntl
    except ImportError:
        raise GlobalAgentsError("当前平台不支持安全的全局 AGENTS 合作锁") from None
    flags = (
        os.O_CREAT
        | os.O_RDWR
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    try:
        fd = os.open(path, flags, 0o600)
    except OSError:
        raise GlobalAgentsError("无法安全打开全局 AGENTS 合作锁") from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise GlobalAgentsError("全局 AGENTS 合作锁必须是独立普通文件")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise GlobalAgentsError(
                "另一个全局 AGENTS 更新正在进行；请稍后重试"
            ) from None
        except OSError:
            raise GlobalAgentsError("无法取得全局 AGENTS 合作锁") from None
        yield
    finally:
        os.close(fd)


def _require_write_support() -> None:
    if not sys.platform.startswith(("darwin", "linux")):
        raise GlobalAgentsError("当前平台不支持安全的原子文件发布；仅支持 macOS/Linux")
    try:
        import fcntl  # noqa: F401 - probe before creating the target directory or lock
    except ImportError:
        raise GlobalAgentsError("当前平台不支持安全的全局 AGENTS 合作锁") from None
    _require_noreplace_support()


def _diff(current: bytes | None, rendered: bytes, target: Path) -> str:
    before = (
        current.decode("utf-8", errors="replace").splitlines(keepends=True)
        if current is not None
        else []
    )
    after = rendered.decode("utf-8", errors="replace").splitlines(keepends=True)
    fromfile = str(target) if current is not None else "/dev/null"
    return "".join(
        difflib.unified_diff(before, after, fromfile=fromfile, tofile="candidate")
    )


def _result_base(
    source_name: str,
    template: bytes,
    rendered: bytes,
    target: Path,
    snapshot: _Snapshot,
) -> dict:
    matches = snapshot.target_bytes == rendered
    status = snapshot.status
    if status == "managed":
        status = "up_to_date" if matches else "managed_outdated"
    elif status == "unmanaged" and matches:
        status = "unchanged_unmanaged"
    return {
        "ok": True,
        "target": str(target),
        "source": source_name,
        "status": status,
        "source_sha256": _digest(template),
        "rendered_sha256": _digest(rendered),
        "current_sha256": snapshot.current_digest,
        "managed": snapshot.status == "managed",
    }


def _preview_agents_update(
    result: dict,
    snapshot: _Snapshot,
    rendered: bytes,
    plan_action: str,
    required_flag: str | None,
    backup_path: Path | None,
) -> dict:
    """生成更新预览，显式保留接管冲突、备份冲突和内容差异。"""
    target = Path(result["target"])
    changed = plan_action != "unchanged"
    backup_name = backup_path.name if backup_path else None
    conflict = None
    if required_flag:
        conflict = {
            "kind": plan_action,
            "requires": f"--{required_flag.replace('_', '-')}",
        }
    backup_collision = backup_path is not None and _lexists(backup_path)
    if backup_collision:
        collision = {
            "kind": "backup_collision",
            "backup_name": backup_name,
            "requires": "wait for a new Unix second or resolve the existing backup",
        }
        if conflict is None:
            conflict = collision
        else:
            conflict["also"] = collision
    return {
        **result,
        "status": "preview",
        "plan_action": plan_action,
        "changed": changed,
        "conflict": conflict,
        "backup_name": backup_name,
        "backup_collision": backup_collision,
        "diff": _diff(snapshot.target_bytes, rendered, target),
    }


def _prepare_agents_update(parent: Path, lock_path: Path) -> None:
    """在创建锁和备份前核验平台能力及路径安全。"""
    _require_write_support()
    try:
        lock_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if parent != lock_path.parent:
            parent.mkdir(exist_ok=True, mode=0o700)
    except OSError:
        raise GlobalAgentsError(
            "无法创建 ~/.codex 目标目录；检查权限和目录状态"
        ) from None
    _check_directory_chain(parent)
    if lock_path.is_symlink():
        raise GlobalAgentsError("更新路径包含符号链接；拒绝继续")


def _verify_agents_publication(
    target: Path, metadata_path: Path, rendered: bytes, backup_path: Path | None
) -> _Snapshot:
    """回读目标和受管指纹；发布后的任何不确定状态都必须显式失败。"""
    try:
        published = _snapshot(target, metadata_path)
    except GlobalAgentsError:
        backup_note = f"; 已保留备份 {backup_path.name}" if backup_path else ""
        raise GlobalAgentsError(
            f"发布后无法核验全局 AGENTS 与元数据；状态不确定，需人工核对{backup_note}"
        ) from None
    if not published.matches_managed(rendered):
        backup_note = f"; 已保留备份 {backup_path.name}" if backup_path else ""
        raise GlobalAgentsError(
            f"发布后目标或元数据发生变化；状态不确定，需人工核对{backup_note}"
        )
    return published


def _publish_agents_update(
    target: Path,
    metadata_path: Path,
    current: _Snapshot,
    rendered: bytes,
    backup_path: Path | None,
) -> _Snapshot:
    """先备份，再复核并发布目标及元数据，保留并发修改时的备份。"""
    parent = target.parent
    if current.target_bytes is not None and current.target_bytes != rendered:
        if backup_path is None:
            raise GlobalAgentsError("缺少备份路径，拒绝覆盖")
        _backup(backup_path, current.target_bytes)

    # 备份后再次核对基线；遇到并发修改时保留备份，供人工审阅。
    final = _snapshot(target, metadata_path)
    if final != current:
        backup_note = f"; 已保留备份 {backup_path.name}" if backup_path else ""
        raise GlobalAgentsError(f"目标在备份后发生变化，拒绝覆盖{backup_note}")

    if current.target_bytes != rendered:
        target_mode = current.target_mode if current.target_mode is not None else 0o600
        _publish_file(
            parent,
            target,
            rendered,
            target_mode,
            replace=current.target_bytes is not None,
        )

    try:
        _publish_file(
            parent,
            metadata_path,
            _metadata_bytes(rendered, target.name),
            0o600,
            replace=current.metadata_bytes is not None,
        )
    except GlobalAgentsError:
        backup_note = f"; 已保留备份 {backup_path.name}" if backup_path else ""
        raise GlobalAgentsError(
            f"目标发布后元数据更新失败；状态不确定，需人工核对{backup_note}"
        ) from None
    return _verify_agents_publication(target, metadata_path, rendered, backup_path)


def _require_agents_update_flag(required_flag: str | None) -> None:
    if required_flag == "adopt":
        raise GlobalAgentsError("目标是未知文件；显式使用 --adopt 后才可更新")
    if required_flag:
        raise GlobalAgentsError(
            "受管目标已被本地修改；显式使用 --replace-local 后才可更新"
        )


def _unchanged(result: dict) -> dict:
    return {
        **result,
        "status": "unchanged",
        "plan_action": "unchanged",
        "changed": False,
    }


@dataclass(frozen=True, slots=True)
class _Plan:
    target: Path
    metadata: Path
    source: str
    template: bytes
    rendered: bytes
    snapshot: _Snapshot
    action: str
    required_flag: str | None
    backup: Path | None

    def result(self, snapshot: _Snapshot | None = None) -> dict:
        return _result_base(
            self.source,
            self.template,
            self.rendered,
            self.target,
            snapshot or self.snapshot,
        )

    def preview(self) -> dict:
        return _preview_agents_update(
            self.result(),
            self.snapshot,
            self.rendered,
            self.action,
            self.required_flag,
            self.backup,
        )

    def publish(self) -> dict:
        current = _snapshot(self.target, self.metadata)
        if current.matches_managed(self.rendered):
            return _unchanged(self.result(current))
        if current != self.snapshot:
            raise GlobalAgentsError("目标或元数据在预检后发生变化，请重新查看")
        if self.action == "unchanged":
            return _unchanged(self.result())
        published = _publish_agents_update(
            self.target, self.metadata, current, self.rendered, self.backup
        )
        return {
            **self.result(published),
            "status": "updated",
            "plan_action": self.action,
            "changed": True,
            "backup": str(self.backup) if self.backup else None,
        }


def _apply_updates(plans: list[_Plan], lock_path: Path) -> list[dict]:
    # 整批先检查接管、覆盖和备份冲突，再创建目录和合作锁。
    for plan in plans:
        try:
            _require_agents_update_flag(plan.required_flag)
            if plan.backup is not None and _lexists(plan.backup):
                raise GlobalAgentsError(f"备份文件已存在，拒绝覆盖: {plan.backup.name}")
        except GlobalAgentsError as error:
            raise GlobalAgentsError(f"{plan.target.name}：{error}") from None
    if all(plan.action == "unchanged" for plan in plans):
        return [_unchanged(plan.result()) for plan in plans]

    _prepare_agents_update(plans[0].target.parent, lock_path)
    results = []
    with _lock(lock_path):
        for plan in plans:
            try:
                results.append(plan.publish())
            except GlobalAgentsError as error:
                updated = [
                    Path(item["target"]).name for item in results if item["changed"]
                ]
                note = f"。已更新 {', '.join(updated)}" if updated else ""
                raise GlobalAgentsError(f"{plan.target.name}：{error}{note}") from None
    return results


def manage_global_agents(
    action: str,
    raw_source: str | None = None,
    *,
    subagents: str | None = None,
    dry_run: bool = False,
    adopt: bool = False,
    replace_local: bool = False,
) -> dict:
    """Inspect or explicitly update either global instructions or selected profiles."""
    if action not in {"show", "update"}:
        raise GlobalAgentsError("未知全局 AGENTS 操作")
    if action == "show" and (dry_run or adopt or replace_local):
        raise GlobalAgentsError("show 不接受 --dry-run、--adopt 或 --replace-local")
    if adopt and replace_local:
        raise GlobalAgentsError("--adopt 与 --replace-local 不能同时使用")
    codex = _codex_directory()
    plans = []

    def plan_file(
        target: Path, metadata: Path, source: str, template: bytes, rendered: bytes
    ) -> _Plan:
        try:
            snapshot = _snapshot(target, metadata)
        except GlobalAgentsError as error:
            raise GlobalAgentsError(f"{target.name}：{error}") from None
        operation, flag = _classify(
            snapshot, rendered, adopt=adopt, replace_local=replace_local
        )
        backup = None
        if snapshot.target_bytes is not None and snapshot.target_bytes != rendered:
            backup = _backup_path(target)
        return _Plan(
            target,
            metadata,
            source,
            template,
            rendered,
            snapshot,
            operation,
            flag,
            backup,
        )

    if subagents is None:
        template, source_name = _source_bytes(raw_source)
        plans.append(
            plan_file(
                codex / TARGET_NAME,
                codex / METADATA_NAME,
                source_name,
                template,
                _render(template, Path.home()),
            )
        )
    else:
        if raw_source is not None:
            raise GlobalAgentsError("--source 与 --subagents 不能同时使用")
        if subagents != "all" and subagents not in SUBAGENTS:
            raise GlobalAgentsError("未知的子代理名称")
        directory = codex / "agents"
        _check_directory_chain(directory)
        for name in SUBAGENTS if subagents == "all" else (subagents,):
            data = _profile_bytes(name)
            target = directory / f"{name}.toml"
            metadata = directory / f".{target.name}.global-instructions-manager.json"
            plans.append(
                plan_file(target, metadata, f"agents/{target.name}", data, data)
            )

    if action == "show":
        results = [plan.result() for plan in plans]
    elif dry_run:
        results = [plan.preview() for plan in plans]
    else:
        results = _apply_updates(plans, codex / LOCK_NAME)
    if subagents is None:
        return results[0]
    return {"ok": True, "subagents": results}


class _ChineseHelpFormatter(argparse.RawTextHelpFormatter):
    def __init__(self, prog):
        # 参数说明另起一行，避免按字符数对齐时中文占位符挤占说明列。
        super().__init__(prog, max_help_position=6)

    def add_usage(self, usage, actions, groups, prefix=None):
        # 构造子命令名称时 argparse 会显式传入空前缀。
        super().add_usage(
            usage, actions, groups, "用法：" if prefix is None else prefix
        )


def _argument_error(message: str) -> str:
    """只转换本工具可能产生的 argparse 诊断，不修改进程的语言设置。"""
    if message.startswith("the following arguments are required: "):
        return "缺少必填参数：" + message.partition(": ")[2]
    if message.startswith("unrecognized arguments: "):
        return "无法识别的参数：" + message.partition(": ")[2]
    if message.startswith("ambiguous option: "):
        return "选项不明确：" + message.partition(": ")[2].replace(
            " could match ", "，可能是 "
        )
    name, _, detail = message.removeprefix("argument ").partition(": ")
    if detail == "expected one argument":
        return f"{name} 需要提供一个值"
    if detail.startswith("not allowed with argument "):
        return f"{name} 不能与 {detail.removeprefix('not allowed with argument ')} 同时使用"
    if detail.startswith("ignored explicit argument "):
        return f"{name} 不接受参数值"
    if detail.startswith("invalid choice: "):
        value, _, choices = detail.removeprefix("invalid choice: ").partition(
            " (choose from "
        )
        return f"{name} 的取值 {value} 无效，可选值为 {choices.removesuffix(')')}"
    return "参数格式不正确"


class _ChineseArgumentParser(argparse.ArgumentParser):
    def __init__(self, **kwargs):
        super().__init__(
            formatter_class=_ChineseHelpFormatter, add_help=False, **kwargs
        )
        self._positionals.title = "位置参数"
        self._optionals.title = "可选参数"
        self.add_argument("-h", "--help", action="help", help="显示本级帮助并退出")

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(
            2,
            f"错误：{_argument_error(message)}\n请运行 {self.prog} --help 查看帮助。\n",
        )


def _parser() -> argparse.ArgumentParser:
    parser = _ChineseArgumentParser(
        prog="global-instructions-manager",
        description="管理 Codex 全局指令、子代理及本机 TOML 配置。",
        epilog=(
            "在命令后加 --help 查看参数说明，例如 global-instructions-manager update --help。\n\n"
            "Bash 启动器兼容以下旧参数，请放在命令行的第一个参数位置。\n"
            "  --agents-show     等同于 show，只读查看状态\n"
            "  --agents-update   等同于 update，创建或更新文件\n"
            "  --agents-install  等同于 install，创建或更新文件"
        ),
    )
    commands = parser.add_subparsers(dest="action", required=True, metavar="命令")
    config = commands.add_parser(
        "config",
        help="拆分、合并、同步和备份 Codex 配置",
        description=(
            "管理运行配置 ~/.codex/config.toml 和模块目录 ~/.codex/config.d/。\n"
            "首次使用时先运行 config split，之后可用 config diff 查看待同步的改动。"
        ),
        epilog="运行 global-instructions-manager config restore --help 可查看恢复参数。",
    )
    operations = config.add_subparsers(dest="operation", required=True, metavar="操作")
    for operation, summary, detail in (
        (
            "split",
            "将运行配置拆分到模块目录",
            "首次拆分会建立同步基线。后续拆分会保护模块中尚未合并的改动。",
        ),
        (
            "merge",
            "以 config.d/ 中的模块为准，单向写入 config.toml",
            (
                "先用 config split 建立同步基线。写入前会备份原运行配置。\n"
                "即使两侧都改过同一项，也会用模块内容覆盖运行配置。\n"
                "可用 --dry-run 预览。需要双向同步时，请用 config sync。"
            ),
        ),
        (
            "sync",
            "双向同步运行配置和模块",
            "默认同步单侧改动。同一模块在两侧的改动不一致时，停止写入并报告冲突。",
        ),
        (
            "diff",
            "只读预览双向同步计划",
            "列出同步方向、涉及的文件和冲突，不显示配置正文，也不写入文件。",
        ),
        (
            "validate",
            "只读检查 TOML 语法、模块归属和合并结果",
            "检查运行配置与模块能否合并，不写入文件。",
        ),
        (
            "backup",
            "备份当前运行配置",
            "在 ~/.codex/ 下创建 config.toml.bak.<时间戳>，返回的文件名可用于 config restore。",
        ),
        (
            "restore",
            "从备份恢复运行配置并重建模块",
            "用备份内容替换 ~/.codex/config.toml 并重新生成模块。建议先用 --dry-run 核对影响。",
        ),
    ):
        sub = operations.add_parser(
            operation, help=summary, description=f"{summary}。\n{detail}"
        )
        if operation not in ("diff", "validate"):
            sub.add_argument(
                "--dry-run",
                action="store_true",
                help="仅预览操作计划，不写入文件或创建备份",
            )
        if operation == "restore":
            sub.add_argument(
                "backup_name",
                metavar="备份文件名",
                help="必填。填写 ~/.codex/ 下的 config.toml.bak.<时间戳> 文件名，不含目录路径",
            )
        if operation == "sync":
            sub.add_argument(
                "--prefer",
                choices=("live", "modules"),
                metavar="来源",
                help=(
                    "为所有冲突模块指定同一来源，省略时遇到冲突就停止。\n"
                    "live     采用 ~/.codex/config.toml 中的内容\n"
                    "modules  采用 ~/.codex/config.d/ 中的内容"
                ),
            )
    roles = "可选角色：\n" + "\n".join(
        f"  {name:<25} {description}"
        for name, description in SUBAGENT_DESCRIPTIONS.items()
    )
    show = commands.add_parser(
        "show",
        help="只读查看全局指令或子代理的状态和内容指纹",
        description="对照模板查看文件状态和内容指纹，默认检查 ~/.codex/AGENTS.md，不写入文件。",
        epilog=roles,
    )
    update = commands.add_parser(
        "update",
        aliases=["install"],
        help="创建或更新全局指令或子代理配置",
        description=(
            "默认创建或更新 ~/.codex/AGENTS.md。install 是 update 的别名。\n"
            "指定 --subagents 时只更新子代理。--adopt 与 --replace-local 不能同时使用。"
        ),
        epilog=roles,
    )
    show.set_defaults(dry_run=False, adopt=False, replace_local=False)
    update.set_defaults(action="update")
    for command in (show, update):
        source = command.add_mutually_exclusive_group()
        source.add_argument(
            "--source",
            metavar="模板路径",
            help="指定本地 UTF-8 Markdown 模板，默认使用内置的 codex-global.md。\n不能与 --subagents 同时使用。",
        )
        source.add_argument(
            "--subagents",
            nargs="?",
            const="all",
            choices=("all", *SUBAGENTS),
            metavar="角色名",
            help=(
                "仅处理 ~/.codex/agents/ 下的子代理配置。\n"
                "指定角色名可选择单个角色。省略角色名或填 all 可选择全部角色。"
            ),
        )
    update.add_argument(
        "--dry-run", action="store_true", help="预览差异、冲突和备份文件名，不写入文件"
    )
    update.add_argument(
        "--adopt",
        action="store_true",
        help="接管尚未纳入管理的文件，内容不同时用模板覆盖",
    )
    update.add_argument(
        "--replace-local", action="store_true", help="允许用模板覆盖受管文件的本地修改"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.action == "config":
            from codex_config import manage_config

            result = manage_config(
                args.operation,
                dry_run=getattr(args, "dry_run", False),
                prefer=getattr(args, "prefer", None),
                backup_name=getattr(args, "backup_name", None),
            )
        else:
            result = manage_global_agents(
                args.action,
                args.source,
                subagents=args.subagents,
                dry_run=args.dry_run,
                adopt=args.adopt,
                replace_local=args.replace_local,
            )
    except GlobalAgentsError as error:
        print(
            json.dumps({"ok": False, "error": str(error)}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok", True) else 1


if __name__ == "__main__":
    # -I 隔离模式不搜索脚本目录。只从仓库加载同级实现，复用当前模块的文件保护逻辑。
    sys.path.append(str(Path(__file__).resolve().parent))
    sys.modules["global_instructions_manager"] = sys.modules[__name__]
    sys.exit(main())
