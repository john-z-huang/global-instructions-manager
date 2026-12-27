"""Translate home prefixes in Codex path fields without serializing the TOML."""

from __future__ import annotations

import json
import os
import re
import tomllib
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

from global_instructions_manager import GlobalAgentsError

# 在已通过 tomllib 校验的文档中定位字符串。以整段跳过注释、转义和多行文本。
_START = re.compile(r"""#[^\n]*|"{3}|'{3}|["']""")
_END = {
    '"': re.compile(r'\\[\s\S]|"'),
    "'": re.compile("'"),
    '"""': re.compile(r'\\[\s\S]|"{3,5}'),
    "'''": re.compile("'{3,5}"),
}
_JSON_STRING = re.compile(r'"(?:[^"\\]|\\.)*"(\s*:)?')
_PATH_OPTION = re.compile(
    r"(--(?:[\w-]+-)?(?:path|dir|root|file|home|config)=)(.*)", re.DOTALL
)
_PRIVATE = re.compile(r"(?:TOKEN|SECRET|PASSWORD|CREDENTIAL|AUTH|API_KEY)")


def _strings(text: str) -> Iterator[tuple[int, int]]:
    pos = 0
    while start := _START.search(text, pos):
        pos = start.end()
        if text[start.start()] == "#":
            continue
        delimiter = start.group()
        while end := _END[delimiter].search(text, pos):
            pos = end.end()
            if end.group()[0] == delimiter[0]:
                yield start.start(), pos
                break
        else:
            raise ValueError("unterminated TOML string")


def _table(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _items(value: object) -> list:
    return value if isinstance(value, list) else []


def _path_tables(doc: dict) -> Iterator[dict]:
    yield _table(doc.get("projects"))
    desktop = _table(doc.get("desktop"))
    preferences = _table(desktop.get("open-in-target-preferences"))
    yield _table(preferences.get("perPath"))
    for profile in _table(doc.get("permissions")).values():
        yield _table(_table(profile).get("filesystem"))


def _fields(doc: dict) -> Iterator[tuple[object, str]]:
    """Return only path-bearing keys and values, including inline/dotted forms."""
    for key in (
        "model_instructions_file",
        "experimental_compact_prompt_file",
        "log_dir",
        "sqlite_home",
        "shell_executable",
        "js_repl_node_path",
    ):
        yield doc.get(key), "path"
    for arg in _items(doc.get("notify")):
        yield arg, "argument"
    for table in _path_tables(doc):
        for key in table:
            yield key, "path"
    for root in _items(
        _table(doc.get("sandbox_workspace_write")).get("writable_roots")
    ):
        yield root, "path"
    for skill in _items(_table(doc.get("skills")).get("config")):
        yield _table(skill).get("path"), "path"
    for role in _table(doc.get("agents")).values():
        yield _table(role).get("config_file"), "path"
    for market in _table(doc.get("marketplaces")).values():
        if _table(market).get("source_type") == "local":
            yield market.get("source"), "path"
    for server in _table(doc.get("mcp_servers")).values():
        server = _table(server)
        for key in ("command", "cwd"):
            yield server.get(key), "path"
        for arg in _items(server.get("args")):
            yield arg, "argument"
        for key, value in _table(server.get("env")).items():
            if _PRIVATE.search(key):
                continue
            if key == "NODE_REPL_TRUSTED_SERVICES":
                yield value, "services"
            elif key in {"HOME", "TMPDIR", "VIRTUAL_ENV"} or key.endswith(
                ("_ROOT", "_DIR", "_HOME", "_FILE")
            ):
                yield value, "path"
            elif key in {"PATH", "PYTHONPATH", "GOPATH"} or key.endswith(
                ("_PATH", "_PATHS")
            ):
                yield value, "list"


def _translate(value: str, kind: str, source: str, target: str) -> str:
    def path(item: str) -> str:
        if item == source or item.startswith(source + "/"):
            return target + item[len(source) :]
        return item

    if kind == "list":
        return os.pathsep.join(path(item) for item in value.split(os.pathsep))
    if kind == "argument" and (option := _PATH_OPTION.fullmatch(value)):
        return option[1] + path(option[2])
    if kind == "services":
        # 仅转换服务映射中的字符串值，保留 JSON 的键、空白和顺序。
        try:
            data = json.loads(value)
        except json.JSONDecodeError:
            return value
        if not isinstance(data, dict) or not all(
            isinstance(v, str) for v in data.values()
        ):
            return value

        def service(match: re.Match[str]) -> str:
            if match[1]:
                return match[0]
            item = json.loads(match[0])
            updated = path(item)
            return (
                match[0] if updated == item else json.dumps(updated, ensure_ascii=False)
            )

        return _JSON_STRING.sub(service, value)
    return path(value)


def _literal(literal: str, kind: str, source: str, target: str) -> str:
    value = tomllib.loads("v=" + literal)["v"]
    updated = _translate(value, kind, source, target)
    if updated == value:
        return literal

    # 先保留原本的转义。若路径在 JSON 键或后缀里重复出现，按处理后的完整值校验。
    def escaped(item: str) -> str:
        return (
            json.dumps(item, ensure_ascii=False)[1:-1]
            if literal.startswith('"')
            else item
        )

    for old, new in ((source, target), (value, updated)):
        candidate = literal.replace(escaped(old), escaped(new))
        try:
            if tomllib.loads("v=" + candidate) == {"v": updated}:
                return candidate
        except tomllib.TOMLDecodeError:
            continue
    return json.dumps(updated, ensure_ascii=False)


def home_paths(raw: bytes, *, expand: bool) -> bytes:
    """Use the process user's home, never the repository path or CODEX_HOME."""
    home = Path.home()
    if not home.is_absolute() or home == home.parent:
        raise GlobalAgentsError("无法安全转换用户主目录")
    source, target = ("~", str(home)) if expand else (str(home), "~")
    if source.encode() not in raw and b"\\" not in raw:
        return raw
    try:
        text = raw.decode()
        # 只在内存副本上用唯一标记代替候选字符串，让 tomllib 解析它们的字段归属。
        prefix = uuid4().hex
        spans: dict[str, tuple[int, int]] = {}
        tagged = []
        pos = 0
        for start, end in _strings(text):
            literal = text[start:end]
            if source not in literal and "\\" not in literal:
                continue
            tag = f"{prefix}_{start}"
            spans[tag] = (start, end)
            tagged.extend((text[pos:start], f'"{tag}"'))
            pos = end
        if not spans:
            return raw
        tagged.append(text[pos:])
        doc = tomllib.loads("".join(tagged))
        fields = {
            tag: kind
            for tag, kind in _fields(doc)
            if isinstance(tag, str) and tag in spans
        }
        if not fields:
            return raw
        result = []
        pos = 0
        for tag, (start, end) in spans.items():
            if tag in fields:
                result.extend(
                    (
                        text[pos:start],
                        _literal(text[start:end], fields[tag], source, target),
                    )
                )
                pos = end
        result.append(text[pos:])
        translated = "".join(result)
        # 点分键的不同子字段可能在缩写后被 TOML 静默合为一张表。
        before = tomllib.loads(text)
        after = tomllib.loads(translated)
        if [len(t) for t in _path_tables(before)] != [
            len(t) for t in _path_tables(after)
        ]:
            raise ValueError("path key collision")
        return translated.encode()
    except (ValueError, RecursionError):
        raise GlobalAgentsError(
            "主目录路径转换失败，请检查路径键是否重复或 TOML 是否有效"
        ) from None
