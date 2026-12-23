#!/usr/bin/env python3
"""通用架构边界与代码熵增自检：只读检查层间依赖、跨模块耦合、ignore 与超长文件。

用法：
    python3 scripts/check-arch.py                 # 读取 <root>/arch.config.json 检查
    python3 scripts/check-arch.py --strict        # WARN 也返回非零（适合作为硬门禁）
    python3 scripts/check-arch.py --json          # 输出机器可读 JSON
    python3 scripts/check-arch.py --dump-baseline # 只读打印当前存量债务快照，便于初始化基线

退出码：0 = 通过或未配置默认 arch.config.json；1 = 存在 FAIL（或 strict 下存在 WARN）；2 = 参数/配置错误。
只读检查，不修改任何文件，不跑构建/测试。
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import pathlib
import re
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_NAME = "arch.config.json"
DEFAULT_MAX_FILE_LINES = 1000

LANGUAGE_EXTENSIONS: dict[str, list[str]] = {
    "dart": [".dart"],
    "ts": [".ts", ".tsx", ".js", ".jsx", ".mts", ".cts"],
    "python": [".py"],
    "kotlin": [".kt", ".kts"],
    "go": [".go"],
}

CONFIG_KEYS = {
    "version",
    "source_root",
    "language",
    "package_name",
    "extensions",
    "path_aliases",
    "max_file_lines",
    "size_excluded_files",
    "hard_forbidden_layers",
    "ratchet_layer_edges",
    "cross_module",
    "oversized_files",
    "ignore_baseline",
}

DART_DIRECTIVE_RE = re.compile(r"(?:^|;)\s*(?:import|export)\s+([^;]+);", re.M | re.S)
STRING_URI_RE = re.compile(r"""['"]([^'"]+)['"]""")
TS_FROM_RE = re.compile(
    r"""(?:^|[;\n])\s*(?:import|export)\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?['"]([^'"]+)['"]""",
    re.M,
)
TS_REQUIRE_RE = re.compile(r"""\brequire\(\s*['"]([^'"]+)['"]\s*\)""")
KOTLIN_IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z_][A-Za-z0-9_.]*)", re.M)
GO_SINGLE_IMPORT_RE = re.compile(r'^\s*import\s+(?:[A-Za-z0-9_.]+\s+)?"([^"]+)"', re.M)
GO_BLOCK_IMPORT_RE = re.compile(r"^\s*import\s*\(([\s\S]*?)\)", re.M)
GO_SPEC_RE = re.compile(r'"([^"]+)"')
PY_FROM_RE = re.compile(r"^\s*from\s+(\.*[A-Za-z0-9_.]*)\s+import\s+([^\n#]+)", re.M)
PY_IMPORT_RE = re.compile(r"^\s*import\s+([^\n#]+)", re.M)

DART_IGNORE_RE = re.compile(r"//\s*(ignore(?:_for_file)?)\s*:\s*(.+)$")
TS_IGNORE_RE = re.compile(
    r"//\s*(@ts-ignore|@ts-expect-error|eslint-disable(?:-next-line)?)\b(?:\s*:?\s*(.*))?$"
)
GO_IGNORE_RE = re.compile(r"//\s*(nolint)(?::\s*([^\s/]+))?")
KOTLIN_IGNORE_RE = re.compile(r"//\s*(noinspection)\s+(.+)$")
PY_IGNORE_RE = re.compile(r"#\s*(type:\s*ignore(?:\[[^\]]+\])?|noqa(?::\s*[^\s#]+)?)", re.I)


def strip_c_like_comments_and_multiline_strings(text: str, allow_nested_block: bool = False) -> str:
    """剥离 // 与 /* */ 注释以及三引号/反引号多行字符串，保留单行引号用于解析 import URI。"""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            depth = 1
            i += 2
            while i < n and depth > 0:
                if allow_nested_block and i + 1 < n and text[i] == "/" and text[i + 1] == "*":
                    depth += 1
                    i += 2
                elif i + 1 < n and text[i] == "*" and text[i + 1] == "/":
                    depth -= 1
                    i += 2
                else:
                    if text[i] == "\n":
                        out.append("\n")
                    i += 1
            out.append(" ")
            continue
        if ch == "r" and i + 3 < n and text[i + 1 : i + 4] in {"'''", '"""'}:
            quote = text[i + 1 : i + 4]
            i += 4
            while i < n and text[i : i + 3] != quote:
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i = min(n, i + 3)
            out.append(" ")
            continue
        if text[i : i + 3] in {"'''", '"""'}:
            quote = text[i : i + 3]
            i += 3
            while i < n and text[i : i + 3] != quote:
                if text[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i = min(n, i + 3)
            out.append(" ")
            continue
        if ch == "`":
            i += 1
            while i < n and text[i] != "`":
                if text[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i = min(n, i + 1)
            out.append(" ")
            continue
        if ch in {"'", '"'}:
            quote = ch
            out.append(ch)
            i += 1
            while i < n and text[i] != quote:
                if text[i] == "\\" and i + 1 < n:
                    out.append(text[i : i + 2])
                    i += 2
                    continue
                if text[i] == "\n":
                    out.append("\n")
                    i += 1
                    break
                out.append(text[i])
                i += 1
            if i < n and text[i] == quote:
                out.append(quote)
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def strip_python_comments_and_multiline_strings(text: str) -> str:
    """剥离 Python 注释与三引号多行字符串，避免 docstring 内示例代码被当成 import。"""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "#":
            while i < n and text[i] != "\n":
                i += 1
            continue
        prefix_len = 0
        if ch in "rRuUbBfF":
            if i + 1 < n and text[i + 1] in "rRuUbBfF":
                prefix_len = 2
            else:
                prefix_len = 1
        if text[i + prefix_len : i + prefix_len + 3] in {"'''", '"""'}:
            quote = text[i + prefix_len : i + prefix_len + 3]
            i += prefix_len + 3
            while i < n and text[i : i + 3] != quote:
                if text[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i = min(n, i + 3)
            out.append(" ")
            continue
        if ch in {"'", '"'}:
            quote = ch
            out.append(ch)
            i += 1
            while i < n and text[i] != quote:
                if text[i] == "\\" and i + 1 < n:
                    out.append(text[i : i + 2])
                    i += 2
                    continue
                if text[i] == "\n":
                    out.append("\n")
                    i += 1
                    break
                out.append(text[i])
                i += 1
            if i < n and text[i] == quote:
                out.append(quote)
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def extract_ignores(text: str, language: str) -> list[str]:
    """提取真实注释中的 lint/类型忽略标记，跳过字符串字面量与多行字符串内文本。"""
    ignores: list[str] = []
    if language == "python":
        in_triple: str | None = None
        for line in text.splitlines():
            i = 0
            n = len(line)
            comment_start: int | None = None
            while i < n:
                if in_triple is not None:
                    if line[i : i + 3] == in_triple:
                        in_triple = None
                        i += 3
                    elif line[i] == "\\" and i + 1 < n:
                        i += 2
                    else:
                        i += 1
                    continue
                if line[i] == "#":
                    comment_start = i
                    break
                if line[i : i + 3] in {"'''", '"""'}:
                    in_triple = line[i : i + 3]
                    i += 3
                    continue
                if line[i] in {"'", '"'}:
                    q = line[i]
                    i += 1
                    while i < n and line[i] != q:
                        i += 2 if (line[i] == "\\" and i + 1 < n) else 1
                    i = min(n, i + 1)
                    continue
                i += 1
            if comment_start is not None:
                m = PY_IGNORE_RE.search(line[comment_start:])
                if m:
                    normalized = re.sub(r"\s+", " ", m.group(1).strip())
                    ignores.append(normalized)
        return ignores

    in_block = 0
    in_triple = None
    in_backtick = False
    allow_nested = language in {"dart", "kotlin"}
    for line in text.splitlines():
        i = 0
        n = len(line)
        comment_start = None
        while i < n:
            if in_triple is not None:
                if line[i : i + 3] == in_triple:
                    in_triple = None
                    i += 3
                elif line[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    i += 1
                continue
            if in_backtick:
                if line[i] == "`":
                    in_backtick = False
                    i += 1
                elif line[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    i += 1
                continue
            if in_block > 0:
                if allow_nested and i + 1 < n and line[i] == "/" and line[i + 1] == "*":
                    in_block += 1
                    i += 2
                elif i + 1 < n and line[i] == "*" and line[i + 1] == "/":
                    in_block -= 1
                    i += 2
                else:
                    i += 1
                continue
            if i + 1 < n and line[i] == "/" and line[i + 1] == "/":
                comment_start = i
                break
            if i + 1 < n and line[i] == "/" and line[i + 1] == "*":
                in_block += 1
                i += 2
                continue
            if line[i : i + 3] in {"'''", '"""'}:
                in_triple = line[i : i + 3]
                i += 3
                continue
            if line[i] == "`":
                in_backtick = True
                i += 1
                continue
            if line[i] in {"'", '"'}:
                q = line[i]
                i += 1
                while i < n and line[i] != q:
                    i += 2 if (line[i] == "\\" and i + 1 < n) else 1
                i = min(n, i + 1)
                continue
            i += 1
        if comment_start is None:
            continue
        comment = line[comment_start:]
        if language == "dart":
            m = DART_IGNORE_RE.match(comment)
            if m:
                rules = [r.strip() for r in m.group(2).split(",") if r.strip()]
                if rules:
                    ignores.append(f"{m.group(1)}: {', '.join(rules)}")
        elif language == "ts":
            m = TS_IGNORE_RE.match(comment)
            if m:
                kind = m.group(1)
                rest = (m.group(2) or "").strip()
                if kind.startswith("eslint-disable") and rest:
                    # 去除 "-- 说明" 后缀，仅保留规则名
                    rules_part = rest.split("--", 1)[0].strip()
                    rules = [r.strip() for r in rules_part.split(",") if r.strip()]
                    ignores.append(f"{kind}: {', '.join(rules)}" if rules else kind)
                else:
                    ignores.append(kind)
        elif language == "go":
            m = GO_IGNORE_RE.match(comment)
            if m:
                spec = (m.group(2) or "").strip()
                ignores.append(f"nolint:{spec}" if spec else "nolint")
        elif language == "kotlin":
            m = KOTLIN_IGNORE_RE.match(comment)
            if m:
                rules = [r.strip() for r in m.group(2).split(",") if r.strip()]
                if rules:
                    ignores.append(f"noinspection: {', '.join(rules)}")
    return ignores


def auto_package_name(root: pathlib.Path, language: str) -> str:
    if language == "dart":
        pubspec = root / "pubspec.yaml"
        if pubspec.is_file():
            m = re.search(r"^\s*name\s*:\s*([A-Za-z0-9_]+)\s*$", pubspec.read_text(encoding="utf-8", errors="ignore"), re.M)
            if m:
                return m.group(1)
    elif language == "go":
        gomod = root / "go.mod"
        if gomod.is_file():
            m = re.search(r"^\s*module\s+(\S+)\s*$", gomod.read_text(encoding="utf-8", errors="ignore"), re.M)
            if m:
                return m.group(1)
    return ""


def resolve_candidate_file(
    source_root: pathlib.Path,
    candidate: pathlib.Path,
    extensions: list[str],
    index_names: tuple[str, ...] = (),
) -> str | None:
    resolved_root = source_root.resolve()
    trials: list[pathlib.Path] = [candidate]
    if candidate.suffix == "":
        for ext in extensions:
            trials.append(candidate.with_suffix(ext))
        for idx in index_names:
            trials.append(candidate / idx)
    for trial in trials:
        try:
            r = trial.resolve()
            rel = r.relative_to(resolved_root).as_posix()
        except ValueError:
            continue
        if r.is_file():
            return rel
    # 对 Dart 等显式写扩展名但指向目录内文件的场景，即便文件未实际建盘（如测试里只声明路径）也允许按相对路径归一化
    try:
        rel = candidate.resolve().relative_to(resolved_root).as_posix()
        if candidate.suffix in extensions:
            return rel
    except ValueError:
        pass
    return None


def extract_targets(
    source_root: pathlib.Path,
    src_file: pathlib.Path,
    text: str,
    language: str,
    package_name: str,
    extensions: list[str],
    path_aliases: dict[str, str],
) -> list[str]:
    targets: list[str] = []
    resolved_root = source_root.resolve()

    if language == "dart":
        cleaned = strip_c_like_comments_and_multiline_strings(text, allow_nested_block=True)
        pkg_prefix = f"package:{package_name}/" if package_name else ""
        for match in DART_DIRECTIVE_RE.finditer(cleaned):
            for uri_match in STRING_URI_RE.finditer(match.group(1)):
                uri = uri_match.group(1)
                if uri.startswith("dart:"):
                    continue
                if uri.startswith("package:"):
                    if not pkg_prefix or not uri.startswith(pkg_prefix):
                        continue
                    cand = source_root / uri[len(pkg_prefix) :]
                else:
                    cand = src_file.parent / uri
                rel = resolve_candidate_file(source_root, cand, extensions)
                if rel:
                    targets.append(rel)
        return targets

    if language == "ts":
        cleaned = strip_c_like_comments_and_multiline_strings(text)
        raw_specs: list[str] = [m.group(1) for m in TS_FROM_RE.finditer(cleaned)]
        raw_specs.extend(m.group(1) for m in TS_REQUIRE_RE.finditer(cleaned))
        index_names = tuple(f"index{ext}" for ext in extensions)
        for spec in raw_specs:
            cand: pathlib.Path | None = None
            if spec.startswith("."):
                cand = src_file.parent / spec
            else:
                for prefix, mapped in path_aliases.items():
                    if spec.startswith(prefix):
                        rest = spec[len(prefix) :].lstrip("/")
                        cand = (source_root / mapped / rest) if mapped else (source_root / rest)
                        break
            if cand is None:
                continue
            rel = resolve_candidate_file(source_root, cand, extensions, index_names=index_names)
            if rel:
                targets.append(rel)
        return targets

    if language == "python":
        cleaned = strip_python_comments_and_multiline_strings(text)
        pkg_dot = f"{package_name}." if package_name else ""

        def resolve_py_module(mod: str, base_dir: pathlib.Path) -> str | None:
            if mod.startswith("."):
                dots = len(mod) - len(mod.lstrip("."))
                rest = mod[dots:]
                anchor = base_dir
                for _ in range(dots - 1):
                    anchor = anchor.parent
                cand = anchor / rest.replace(".", "/") if rest else anchor
            else:
                trimmed = mod[len(pkg_dot) :] if (pkg_dot and mod.startswith(pkg_dot)) else mod
                cand = source_root / trimmed.replace(".", "/")
            return resolve_candidate_file(source_root, cand, [".py"], index_names=("__init__.py",))

        for m in PY_FROM_RE.finditer(cleaned):
            mod = m.group(1).strip()
            imported = [item.strip().split(" as ")[0].strip() for item in m.group(2).split(",")]
            resolved = resolve_py_module(mod, src_file.parent)
            if resolved:
                targets.append(resolved)
            # 当 mod 指向包目录（__init__.py）或 PEP 420 命名空间包目录时，进一步解析具体子模块
            if resolved is None or resolved.endswith("/__init__.py") or resolved == "__init__.py":
                for name in imported:
                    if not name or name == "*":
                        continue
                    sub_mod = f"{mod}{name}" if mod.endswith(".") else f"{mod}.{name}"
                    sub_res = resolve_py_module(sub_mod, src_file.parent)
                    if sub_res:
                        targets.append(sub_res)
        for m in PY_IMPORT_RE.finditer(cleaned):
            for part in m.group(1).split(","):
                mod = part.strip().split(" as ")[0].strip()
                if not mod:
                    continue
                resolved = resolve_py_module(mod, src_file.parent)
                if resolved:
                    targets.append(resolved)
        return targets

    if language == "kotlin":
        cleaned = strip_c_like_comments_and_multiline_strings(text, allow_nested_block=True)
        pkg_dot = f"{package_name}." if package_name else ""
        for m in KOTLIN_IMPORT_RE.finditer(cleaned):
            fqn = m.group(1)
            if pkg_dot:
                if not fqn.startswith(pkg_dot):
                    continue
                rel_mod = fqn[len(pkg_dot) :]
            else:
                rel_mod = fqn
            parts = rel_mod.split(".")
            # 依次尝试完整路径与去掉末段符号（如类内函数/常量导入）
            for cut in (len(parts), max(1, len(parts) - 1)):
                cand = source_root / "/".join(parts[:cut])
                rel = resolve_candidate_file(source_root, cand, extensions)
                if rel:
                    targets.append(rel)
                    break
                try:
                    dir_cand = cand.resolve()
                    if dir_cand.is_dir():
                        dir_rel = dir_cand.relative_to(resolved_root).as_posix()
                        targets.append(dir_rel + "/")
                        break
                except ValueError:
                    pass
        return targets

    if language == "go":
        cleaned = strip_c_like_comments_and_multiline_strings(text)
        specs: list[str] = [m.group(1) for m in GO_SINGLE_IMPORT_RE.finditer(cleaned)]
        for block in GO_BLOCK_IMPORT_RE.finditer(cleaned):
            specs.extend(m.group(1) for m in GO_SPEC_RE.finditer(block.group(1)))
        mod_prefix = f"{package_name.rstrip('/')}/" if package_name else ""
        for spec in specs:
            if not mod_prefix or not spec.startswith(mod_prefix):
                continue
            rel_dir = spec[len(mod_prefix) :].strip("/")
            if not rel_dir:
                continue
            cand = (source_root / rel_dir).resolve()
            try:
                rel = cand.relative_to(resolved_root).as_posix()
            except ValueError:
                continue
            if cand.is_dir() or cand.exists():
                targets.append(rel + "/")
        return targets

    return targets


def load_config(root: pathlib.Path, config_path: pathlib.Path) -> dict[str, Any]:
    if not config_path.is_file():
        raise ValueError(f"架构配置文件不存在：{config_path}")
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or set(raw) - CONFIG_KEYS:
        raise ValueError("架构配置必须是对象，且只能使用约定字段")
    cfg: dict[str, Any] = {
        "version": 1,
        "source_root": "lib",
        "language": "dart",
        "package_name": "",
        "extensions": None,
        "path_aliases": {},
        "max_file_lines": DEFAULT_MAX_FILE_LINES,
        "size_excluded_files": [],
        "hard_forbidden_layers": {},
        "ratchet_layer_edges": [],
        "cross_module": None,
        "oversized_files": [],
        "ignore_baseline": {},
    }
    cfg.update(raw)

    if type(cfg["version"]) is not int or cfg["version"] != 1:
        raise ValueError("仅支持架构配置 version=1")
    if cfg["language"] not in LANGUAGE_EXTENSIONS:
        raise ValueError(f"不支持的 language：{cfg['language']}（可选：{', '.join(sorted(LANGUAGE_EXTENSIONS))}）")
    if not isinstance(cfg["source_root"], str) or not cfg["source_root"] or pathlib.Path(cfg["source_root"]).is_absolute():
        raise ValueError("source_root 必须为非空项目内相对路径")
    resolved_src = (root / cfg["source_root"]).resolve()
    try:
        resolved_src.relative_to(root)
    except ValueError as exc:
        raise ValueError("source_root 不能越出项目根目录") from exc
    if not isinstance(cfg["package_name"], str):
        raise ValueError("package_name 必须为字符串")
    if cfg["extensions"] is None:
        cfg["extensions"] = list(LANGUAGE_EXTENSIONS[cfg["language"]])
    elif (
        not isinstance(cfg["extensions"], list)
        or not cfg["extensions"]
        or any(not isinstance(e, str) or not e.startswith(".") for e in cfg["extensions"])
    ):
        raise ValueError("extensions 必须为以 '.' 开头的非空字符串列表")
    if not isinstance(cfg["path_aliases"], dict) or any(
        not isinstance(k, str) or not k or not isinstance(v, str)
        for k, v in cfg["path_aliases"].items()
    ):
        raise ValueError("path_aliases 必须为 {前缀: 相对路径} 字典")
    if type(cfg["max_file_lines"]) is not int or cfg["max_file_lines"] < 0:
        raise ValueError("max_file_lines 必须为非负整数（0 表示关闭行数检查）")
    for list_key in ("size_excluded_files", "oversized_files"):
        val = cfg[list_key]
        if not isinstance(val, list) or any(not isinstance(item, str) or not item for item in val):
            raise ValueError(f"{list_key} 必须为非空字符串列表")
    hard = cfg["hard_forbidden_layers"]
    if not isinstance(hard, dict) or any(
        not isinstance(k, str)
        or not k
        or not isinstance(v, list)
        or any(not isinstance(item, str) or not item for item in v)
        for k, v in hard.items()
    ):
        raise ValueError("hard_forbidden_layers 必须为 {源层: [禁止目标层, ...]} 字典")
    ratchets = cfg["ratchet_layer_edges"]
    if not isinstance(ratchets, list):
        raise ValueError("ratchet_layer_edges 必须为规则列表")
    for rule in ratchets:
        if (
            not isinstance(rule, dict)
            or set(rule) - {"name", "from_layer", "to_layers", "baseline"}
            or not isinstance(rule.get("name"), str)
            or not rule["name"]
            or not isinstance(rule.get("from_layer"), str)
            or not rule["from_layer"]
            or not isinstance(rule.get("to_layers"), list)
            or not rule["to_layers"]
            or any(not isinstance(t, str) or not t for t in rule["to_layers"])
            or not isinstance(rule.get("baseline", []), list)
            or any(not isinstance(e, str) or not e for e in rule.get("baseline", []))
        ):
            raise ValueError("ratchet_layer_edges 中每条规则必须包含 name、from_layer、to_layers 与可选 baseline")
    cross = cfg["cross_module"]
    if cross is not None:
        if (
            not isinstance(cross, dict)
            or set(cross) - {"root_layer", "baseline"}
            or not isinstance(cross.get("root_layer"), str)
            or not cross["root_layer"]
            or not isinstance(cross.get("baseline", []), list)
            or any(not isinstance(e, str) or not e for e in cross.get("baseline", []))
        ):
            raise ValueError("cross_module 必须包含 root_layer 与可选 baseline 列表")
    ignores = cfg["ignore_baseline"]
    if not isinstance(ignores, dict) or any(
        not isinstance(k, str) or not k or type(v) is not int or v <= 0
        for k, v in ignores.items()
    ):
        raise ValueError("ignore_baseline 必须为 {键: 正整数} 字典")
    return cfg


def layer_of(rel_path: str) -> str:
    cleaned = rel_path.rstrip("/")
    return cleaned.split("/")[0] if "/" in cleaned else "<root>"


def module_of(rel_path: str, root_layer: str) -> str | None:
    parts = rel_path.rstrip("/").split("/")
    if len(parts) >= 2 and parts[0] == root_layer:
        # features/shelf/foo.dart -> shelf；Go 包目录 features/shelf/ -> shelf
        if len(parts) == 2 and not rel_path.endswith("/"):
            return None
        return parts[1]
    return None


def scan_project(root: pathlib.Path, cfg: dict[str, Any]) -> dict[str, Any]:
    source_root = (root / cfg["source_root"]).resolve()
    if not source_root.is_dir():
        raise ValueError(f"源码目录不存在：{source_root}")

    language: str = cfg["language"]
    extensions: list[str] = cfg["extensions"]
    ext_set = set(extensions)
    package_name = cfg["package_name"] or auto_package_name(root, language)
    path_aliases: dict[str, str] = cfg["path_aliases"]
    max_lines: int = cfg["max_file_lines"]
    excluded = set(cfg["size_excluded_files"])
    hard_map: dict[str, set[str]] = {k: set(v) for k, v in cfg["hard_forbidden_layers"].items()}
    ratchet_rules: list[dict[str, Any]] = cfg["ratchet_layer_edges"]
    cross_cfg = cfg["cross_module"]
    cross_layer = cross_cfg["root_layer"] if cross_cfg else None

    hard_violations: list[tuple[str, str, str, str]] = []
    ratchet_actual: dict[str, set[str]] = {r["name"]: set() for r in ratchet_rules}
    cross_actual: set[str] = set()
    oversized: dict[str, int] = {}
    ignores: Counter[str] = Counter()

    for path in sorted(source_root.rglob("*")):
        if not path.is_file() or path.suffix not in ext_set:
            continue
        if "__pycache__" in path.parts:
            continue
        rel = path.relative_to(source_root).as_posix()
        text = path.read_text(encoding="utf-8", errors="ignore")
        if max_lines > 0 and rel not in excluded:
            line_count = len(text.splitlines())
            if line_count > max_lines:
                oversized[rel] = line_count

        for spec in extract_ignores(text, language):
            ignores[f"{rel}::{spec}"] += 1

        src_layer = layer_of(rel)
        src_mod = module_of(rel, cross_layer) if cross_layer else None
        for target in extract_targets(
            source_root, path, text, language, package_name, extensions, path_aliases
        ):
            if target == rel:
                continue
            dst_layer = layer_of(target)
            edge = f"{rel} -> {target}"
            if dst_layer in hard_map.get(src_layer, set()):
                hard_violations.append((rel, target, src_layer, dst_layer))
                continue
            for rule in ratchet_rules:
                if src_layer == rule["from_layer"] and dst_layer in rule["to_layers"]:
                    ratchet_actual[rule["name"]].add(edge)
            if cross_layer and src_mod is not None:
                dst_mod = module_of(target, cross_layer)
                if dst_mod is not None and dst_mod != src_mod:
                    cross_actual.add(edge)

    return {
        "hard_violations": hard_violations,
        "ratchet_layer_edges": {name: sorted(edges) for name, edges in ratchet_actual.items()},
        "cross_module": sorted(cross_actual),
        "oversized_files": oversized,
        "ignore_baseline": dict(sorted(ignores.items())),
    }


def evaluate(root: pathlib.Path, cfg: dict[str, Any], config_label: str) -> dict[str, Any]:
    scan = scan_project(root, cfg)
    src_prefix = cfg["source_root"].rstrip("/")
    max_lines = cfg["max_file_lines"]
    findings: list[tuple[str, str, str]] = []

    for src, dst, src_layer, dst_layer in scan["hard_violations"]:
        findings.append(
            ("FAIL", f"{src_prefix}/{src}", f"禁止的层间反向依赖（{src_layer} -> {dst_layer}）：{src} -> {dst}")
        )

    for rule in cfg["ratchet_layer_edges"]:
        name = rule["name"]
        actual_set = set(scan["ratchet_layer_edges"][name])
        base_set = set(rule.get("baseline", []))
        for edge in sorted(actual_set - base_set):
            src = edge.split(" -> ", 1)[0]
            findings.append(("FAIL", f"{src_prefix}/{src}", f"新增未登记的 {name} 依赖：{edge}"))
        for edge in sorted(base_set - actual_set):
            findings.append(("WARN", config_label, f"{name} 基线项已消除，请移除以收紧门禁：{edge}"))

    if cfg["cross_module"] is not None:
        actual_cross = set(scan["cross_module"])
        base_cross = set(cfg["cross_module"].get("baseline", []))
        for edge in sorted(actual_cross - base_cross):
            src = edge.split(" -> ", 1)[0]
            findings.append(("FAIL", f"{src_prefix}/{src}", f"新增未登记的跨模块直连：{edge}"))
        for edge in sorted(base_cross - actual_cross):
            findings.append(("WARN", config_label, f"cross_module 基线项已消除，请移除以收紧门禁：{edge}"))

    if max_lines > 0:
        actual_over = scan["oversized_files"]
        base_over = set(cfg["oversized_files"])
        for rel in sorted(set(actual_over) - base_over):
            findings.append(
                ("FAIL", f"{src_prefix}/{rel}", f"文件行数 {actual_over[rel]} 超过上限 {max_lines}（请拆分模块）")
            )
        for rel in sorted(base_over - set(actual_over)):
            findings.append(
                ("WARN", config_label, f"oversized_files 基线项已降至 {max_lines} 行以内或已移除，请删除：{rel}")
            )

    actual_ignores: dict[str, int] = scan["ignore_baseline"]
    base_ignores: dict[str, int] = cfg["ignore_baseline"]
    for key in sorted(set(actual_ignores) | set(base_ignores)):
        a_cnt = actual_ignores.get(key, 0)
        b_cnt = base_ignores.get(key, 0)
        rel = key.split("::", 1)[0]
        if a_cnt > b_cnt:
            findings.append(
                ("FAIL", f"{src_prefix}/{rel}", f"新增未登记的忽略注释（实际 {a_cnt} > 基线 {b_cnt}）：{key}")
            )
        elif a_cnt < b_cnt:
            findings.append(
                ("WARN", config_label, f"ignore_baseline 已减少（实际 {a_cnt} < 基线 {b_cnt}），请收紧基线：{key}")
            )

    debt = {
        "ratchet_layer_edges": {k: len(v) for k, v in scan["ratchet_layer_edges"].items()},
        "cross_module": len(scan["cross_module"]),
        "oversized_files": len(scan["oversized_files"]),
        "ignores": sum(actual_ignores.values()),
    }
    return {"findings": findings, "debt": debt, "scan": scan, "max_file_lines": max_lines}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="通用架构边界与代码熵增自检（只读）")
    parser.add_argument("--root", default=str(ROOT), help="目标项目根目录，默认为脚本所属仓库根")
    parser.add_argument("--config", default=None, help="架构配置 JSON 路径，默认读取 <root>/arch.config.json")
    parser.add_argument("--strict", action="store_true", help="将 WARN 也视为失败")
    parser.add_argument("--json", action="store_true", dest="as_json", help="输出 JSON 格式结果")
    parser.add_argument("--dump-baseline", action="store_true", help="只读打印当前扫描的存量债务快照 JSON")
    args = parser.parse_args(argv)

    root = pathlib.Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"[ERROR] 项目根目录不存在：{root}", file=sys.stderr)
        return 2

    if args.config:
        cfg_path = pathlib.Path(args.config).expanduser()
        if not cfg_path.is_absolute():
            cfg_path = (root / cfg_path).resolve()
        else:
            cfg_path = cfg_path.resolve()
    else:
        cfg_path = (root / DEFAULT_CONFIG_NAME).resolve()
        if not cfg_path.is_file():
            if args.as_json:
                print(json.dumps({"skipped": True, "reason": f"未找到 {DEFAULT_CONFIG_NAME}", "fail": 0, "warn": 0}, ensure_ascii=False))
            else:
                print("== 架构边界自检 ==")
                print(f"SKIP · 未配置 {DEFAULT_CONFIG_NAME}（可参考 templates/arch-guard.json 按项目结构启用）")
            return 0

    try:
        cfg_label = cfg_path.relative_to(root).as_posix()
    except ValueError:
        cfg_label = str(cfg_path)

    try:
        cfg = load_config(root, cfg_path)
        report = evaluate(root, cfg, cfg_label)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    if args.dump_baseline:
        scan = report["scan"]
        snapshot = {
            "hard_violations": [f"{s} -> {d} ({sl}->{dl})" for s, d, sl, dl in scan["hard_violations"]],
            "ratchet_layer_edges": scan["ratchet_layer_edges"],
            "cross_module": scan["cross_module"],
            "oversized_files": sorted(scan["oversized_files"].keys()),
            "ignore_baseline": scan["ignore_baseline"],
        }
        print(json.dumps(snapshot, ensure_ascii=False, indent=2))
        return 1 if scan["hard_violations"] else 0

    findings = report["findings"]
    fails = [f for f in findings if f[0] == "FAIL"]
    warns = [f for f in findings if f[0] == "WARN"]
    debt = report["debt"]

    if args.as_json:
        payload = {
            "skipped": False,
            "fail": len(fails),
            "warn": len(warns),
            "debt": debt,
            "findings": [{"level": lv, "path": p, "message": msg} for lv, p, msg in findings],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("== 架构边界自检 ==")
        print(f"FAIL {len(fails)} · WARN {len(warns)}")
        ratchet_parts = [f"{k} {v}" for k, v in debt["ratchet_layer_edges"].items()]
        summary_parts = ratchet_parts + [
            f"cross-module {debt['cross_module']}",
            f">{report['max_file_lines']}行文件 {debt['oversized_files']}",
            f"ignore {debt['ignores']}",
        ]
        print("存量基线：" + " · ".join(summary_parts))
        for level, path, msg in findings:
            print(f"[{level}] {path}: {msg}")

    if fails or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
