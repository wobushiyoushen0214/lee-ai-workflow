#!/usr/bin/env python3
"""接入或升级 lee-ai-workflow；默认预览，--apply 才写目标项目。"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- momofish-workflow:start -->"
END = "<!-- momofish-workflow:end -->"
STATE = ".agents/workflow/installation.json"
PACKAGE = "workflow-package.json"
PROJECT_FILES = {"docs/workflow.md", "workflow.config.json"}
FIXED_FILES = [
    "docs/ai-workflow.md", "docs/distribution.md", "docs/harness/README.md", "docs/migration-v1-v2.md",
    "docs/workflow.md", "workflow.config.json", PACKAGE,
    "scripts/check-workflow.py", "scripts/check-arch.py",
    "scripts/test_check_workflow.py", "scripts/test_check_arch.py",
    "scripts/test_portable_workflow.py", "scripts/test_update_workflow.py",
    "scripts/install-workflow.py", "scripts/lee-workflow.py",
]
ARCH_FILES = {"scripts/check-arch.py", "scripts/test_check_arch.py"}
DIRECTORIES = ["templates", "reference", "skills"]
# 仅用于识别旧安装基线并安全退役，不再分发。
RETIRED_DIRECTORIES = [".agents/skills/write-notes-like-deepseek"]
HASH = re.compile(r"^[0-9a-f]{64}$")


def files(source=None):
    source = Path(source or ROOT).resolve()
    package = json.loads((source / PACKAGE).read_text(encoding="utf-8"))
    version = re.match(r"^(\d+)\.(\d+)\.(\d+)", package.get("version", ""))
    parsed_version = tuple(map(int, version.groups())) if version else None
    directories = DIRECTORIES
    # 显式回退旧包时按旧包完整分发，避免旧入口指向缺失技能。
    if parsed_version and parsed_version < (1, 6, 0):
        directories = DIRECTORIES + RETIRED_DIRECTORIES
    for name in FIXED_FILES:
        if parsed_version and parsed_version < (1, 7, 0) and name in ARCH_FILES:
            continue
        yield source / name
    for directory in directories:
        for path in sorted((source / directory).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store":
                yield path


def digest(content):
    return hashlib.sha256(content).hexdigest()


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def repository_url(value):
    if not isinstance(value, str):
        raise ValueError("仓库必须是 GitHub owner/repo 或 HTTPS 地址")
    match = re.fullmatch(r"(?:https://github\.com/)?([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?", value)
    if not match or any(part in {".", ".."} for part in match.groups()):
        raise ValueError("仓库必须是 GitHub owner/repo 或 HTTPS 地址")
    return "https://github.com/" + "/".join(match.groups())


def reference(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", value) or ".." in value:
        raise ValueError("ref 必须是有效的分支、标签或提交号")
    return value


def managed_path(relative):
    if not isinstance(relative, str):
        return False
    path = Path(relative)
    return (
        not path.is_absolute()
        and ".." not in path.parts
        and not any(part in {".git", "__pycache__"} for part in path.parts)
        and (relative in FIXED_FILES or any(relative.startswith(p + "/") for p in DIRECTORIES + RETIRED_DIRECTORIES))
    )


def destination(target, relative):
    path = target / relative
    try:
        path.resolve().relative_to(target)
    except ValueError:
        raise ValueError(relative + "：符号链接越出目标项目")
    for candidate in [path, *path.parents]:
        if candidate == target:
            break
        if candidate.is_symlink():
            raise ValueError(relative + "：目标或父路径为符号链接")
        if candidate != path and candidate.exists() and not candidate.is_dir():
            raise ValueError(relative + "：父路径不是目录")
    return path


def existing(path):
    if path.exists():
        if not path.is_file():
            raise ValueError(str(path) + "：不是文件")
        return path.read_bytes()
    return None


def entry_span(content):
    start_marker, end_marker = START.encode(), END.encode()
    if start_marker not in content and end_marker not in content:
        return None
    if content.count(start_marker) != 1 or content.count(end_marker) != 1:
        raise ValueError("AGENTS.md：入口标记重复或不完整")
    start = content.index(start_marker)
    end = content.index(end_marker) + len(end_marker)
    if start >= end - len(end_marker):
        raise ValueError("AGENTS.md：入口标记顺序错误")
    return start, end


def source_revision(source):
    if not (source / ".git").exists():
        return None
    try:
        status = subprocess.run(["git", "-C", str(source), "status", "--porcelain"],
                                capture_output=True, text=True, timeout=10, check=True)
        if status.stdout:
            return None
        result = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"],
                                capture_output=True, text=True, timeout=10, check=True)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def snapshot(source):
    source = Path(source).expanduser().resolve()
    package = json.loads((source / PACKAGE).read_text(encoding="utf-8"))
    if not isinstance(package, dict) or package.get("name") != "lee-ai-workflow" or not isinstance(package.get("version"), str):
        raise ValueError("不是有效的 lee-ai-workflow 源目录")
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?", package["version"]):
        raise ValueError("工作流版本格式无效")
    repository = repository_url(package.get("repository"))
    branch = reference(package.get("branch"))
    contents = {}
    for path in files(source):
        relative = path.relative_to(source).as_posix()
        if not managed_path(relative):
            raise ValueError("不支持的分发路径：" + relative)
        contents[relative] = destination(source, relative).read_bytes()
    entry = contents["templates/AGENTS-entry.txt"].strip()
    if entry_span(entry) != (0, len(entry)):
        raise ValueError("源目录的 AGENTS 入口块不完整")
    state = {
        "schema_version": 1, "name": "lee-ai-workflow",
        "version": package["version"], "repository": repository, "branch": branch,
        "revision": source_revision(source),
        "files": {p: digest(content) for p, content in contents.items()},
        "entry_sha256": digest(entry),
    }
    return contents, entry, state


def installed(target):
    target = Path(target).expanduser().resolve()
    content = existing(destination(target, STATE))
    if content is None:
        raise ValueError("没有安装记录；旧版先核对合并，再用 install --adopt 登记。")
    state = json.loads(content)
    if not isinstance(state, dict) or set(state) != {
        "schema_version", "name", "version", "repository", "branch", "revision", "files", "entry_sha256"
    }:
        raise ValueError("安装记录结构无效")
    if type(state["schema_version"]) is not int or state["schema_version"] != 1 or state["name"] != "lee-ai-workflow":
        raise ValueError("安装记录版本或名称无效")
    if not isinstance(state["version"], str) or not re.fullmatch(r"\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?", state["version"]):
        raise ValueError("安装记录的工作流版本无效")
    repository_url(state["repository"])
    reference(state["branch"])
    if state["revision"] is not None and (
        not isinstance(state["revision"], str) or not re.fullmatch(r"[0-9a-f]{40,64}", state["revision"])
    ):
        raise ValueError("安装记录的提交号无效")
    if not isinstance(state["files"], dict) or not state["files"]:
        raise ValueError("安装记录缺少文件摘要")
    for relative, expected in state["files"].items():
        if not isinstance(relative, str) or not managed_path(relative) or not isinstance(expected, str) or not HASH.fullmatch(expected):
            raise ValueError("安装记录包含无效路径或摘要")
    if not isinstance(state["entry_sha256"], str) or not HASH.fullmatch(state["entry_sha256"]):
        raise ValueError("安装记录的入口摘要无效")
    return state


class Changes(list):
    def __init__(self, target):
        super().__init__()
        self.target = target
        self.before = {}
        self.preserved = []

    def read(self, relative):
        path = destination(self.target, relative)
        content = existing(path)
        self.before[path] = content
        return path, content

    def write(self, path, content):
        if self.before[path] != content:
            self.append((path, content))


def plan(target, source=None, adopt=False):
    """整批检查，发现冲突时任何内容均不写；不允许写出目标根目录。"""
    target = Path(target).expanduser().resolve()
    if not target.is_dir():
        raise ValueError("目标项目必须是已存在的目录")
    source = Path(source or ROOT).expanduser().resolve()
    if target == source:
        raise ValueError("目标不能是试用包本身")
    contents, entry, state = snapshot(source)
    changes, conflicts = Changes(target), []
    for relative, content in contents.items():
        try:
            path, original = changes.read(relative)
            if original is not None and original != content:
                if adopt and relative in PROJECT_FILES:
                    changes.preserved.append(relative)
                else:
                    conflicts.append(relative + "：已存在不同内容")
            else:
                changes.write(path, content)
        except ValueError as exc:
            conflicts.append(str(exc))

    try:
        path, original = changes.read("AGENTS.md")
        if original is None:
            changes.write(path, "# 项目协作约定\n\n".encode("utf-8") + entry + b"\n")
        else:
            span = entry_span(original)
            if span:
                start, end = span
                if original[start:end] != entry:
                    conflicts.append("AGENTS.md：已有入口块与本包不同，请手工合并")
            else:
                changes.write(path, original + b"\n\n" + entry + b"\n")
    except ValueError as exc:
        conflicts.append(str(exc))

    for directory in ["docs/notes", "docs/ux-evidence", "docs/releases"]:
        try:
            path = destination(target, directory)
            if path.exists() and not path.is_dir():
                conflicts.append(directory + "：不是目录")
            elif not path.exists():
                keep, _ = changes.read(directory + "/.gitkeep")
                changes.write(keep, b"")
        except ValueError as exc:
            conflicts.append(str(exc))
    try:
        path, original = changes.read(STATE)
        if original is not None and installed(target) != state:
            conflicts.append(STATE + "：已经接入不同版本，请使用 update")
        else:
            changes.write(path, json_bytes(state))
    except ValueError as exc:
        conflicts.append(str(exc))
    if conflicts:
        raise ValueError("接入前发现冲突，未写入任何文件：\n" + "\n".join(conflicts))
    return target, changes


def plan_update(target, source):
    target = Path(target).expanduser().resolve()
    source = Path(source).expanduser().resolve()
    if not target.is_dir() or target == source:
        raise ValueError("升级目标必须是已有项目，且不能是源目录本身")
    previous = installed(target)
    contents, entry, state = snapshot(source)
    changes, conflicts = Changes(target), []
    for relative in sorted(set(previous["files"]) | set(contents)):
        try:
            path, original = changes.read(relative)
            desired = contents.get(relative)
            baseline = previous["files"].get(relative)
            if relative in PROJECT_FILES and baseline is not None:
                changes.preserved.append(relative)
                continue
            if desired == original:
                continue
            actual = digest(original) if original is not None else None
            wanted = digest(desired) if desired is not None else None
            if baseline is None:
                if original is not None:
                    conflicts.append(relative + "：新增分发文件与项目现有文件冲突")
                elif desired is not None:
                    changes.write(path, desired)
            elif actual == baseline:
                changes.write(path, desired)
            elif wanted == baseline:
                changes.preserved.append(relative + "（本地修改，上游未变）")
            else:
                conflicts.append(relative + "：本地与上游同时改动，请先合并")
        except ValueError as exc:
            conflicts.append(str(exc))
    try:
        path, original = changes.read("AGENTS.md")
        span = entry_span(original or b"")
        if not span:
            conflicts.append("AGENTS.md：受管理入口已被移除")
        else:
            start, end = span
            actual = original[start:end]
            if actual != entry:
                if digest(actual) == previous["entry_sha256"]:
                    changes.write(path, original[:start] + entry + original[end:])
                elif digest(entry) == previous["entry_sha256"]:
                    changes.preserved.append("AGENTS.md 工作流块（本地修改，上游未变）")
                else:
                    conflicts.append("AGENTS.md：工作流块与上游同时改动，请先合并")
    except ValueError as exc:
        conflicts.append(str(exc))
    path, _ = changes.read(STATE)
    changes.write(path, json_bytes(state))
    if conflicts:
        raise ValueError("升级前发现冲突，未写入任何文件：\n" + "\n".join(conflicts))
    return target, changes


def atomic_write(path, content):
    mode = path.stat().st_mode & 0o777 if path.exists() else None
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(prefix=".lee-workflow-", dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
        if mode is not None:
            temporary.chmod(mode)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def rewrite_note_links(text, document=None, root=None):
    """只迁移 Markdown 入链；保留代码样例与历史文字中的旧路径。"""
    replacements = {
        ".agents/notes/": "docs/notes/",
        ".agents/skills/write-notes-like-deepseek/SKILL.md": "docs/ai-workflow.md#51-方案记录规则",
    }
    pattern = re.compile(r"\]\([^\n)]*|^ {0,3}\[[^\]\n]+\]:[^\n]*")
    lines, fence = [], None
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if marker:
            if fence is None:
                fence = marker.group(1)
            elif marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence):
                fence = None
            lines.append(line)
            continue
        if fence:
            lines.append(line)
            continue
        def replace(match):
            value = match.group(0)
            if not any(old in value for old in replacements):
                return value
            # 外部 URL 不是项目文件路径。
            if re.match(r"(?:\]\(| {0,3}\[[^\]]+\]:)\s*<?(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)", value):
                return value
            if document is not None and root is not None:
                raw = value[2:] if value.startswith("](") else value.split("]:", 1)[1]
                raw = raw.lstrip()
                target_path = raw[1:].split(">", 1)[0] if raw.startswith("<") else raw.split()[0]
                resolved = (document.parent / unquote(target_path.split("#", 1)[0])).resolve()
                # 同级业务仓库也可能使用旧目录；迁移授权只覆盖当前项目。
                if not resolved.is_relative_to(root / ".agents/notes") and not resolved.is_relative_to(root / ".agents/skills/write-notes-like-deepseek"):
                    return value
            for old, new in replacements.items():
                value = value.replace(old, new)
            return value
        # 行内代码也不能被当作入链修改。
        parts = re.split(r"(`+.*?`+)", line)
        lines.append("".join(part if index % 2 else pattern.sub(replace, part)
                             for index, part in enumerate(parts)))
    return "".join(lines)


def plan_note_migration(target):
    """明确要求统一到 docs 时迁移默认旧目录；与 update 分开，默认预览。"""
    target = Path(target).expanduser().resolve()
    if not target.is_dir():
        raise ValueError("迁移目标必须是已有项目目录")
    changes = Changes(target)
    config_path, original = changes.read("workflow.config.json")
    config = json.loads(original) if original is not None else {}
    if not isinstance(config, dict) or config.get("notes_dir", ".agents/notes") not in {".agents/notes", "docs/notes"}:
        raise ValueError("项目使用自定义 Note 目录，请按项目实际路径迁移")
    old_root = destination(target, ".agents/notes")
    new_root = destination(target, "docs/notes")
    if (old_root.exists() and not old_root.is_dir()) or (new_root.exists() and not new_root.is_dir()):
        raise ValueError("Note 路径不是目录")
    # 先检查整批重名冲突；同名同内容也不擅自合并两条记录。
    old_files = sorted(path for path in old_root.rglob("*") if path.is_file() or path.is_symlink())
    for old in old_files:
        relative = old.relative_to(old_root)
        new = destination(target, "docs/notes/" + relative.as_posix())
        if new.exists():
            raise ValueError("迁移目标已存在，未写入任何文件：" + str(new))
        if old.is_symlink():
            raise ValueError("记录包含符号链接，未写入任何文件：" + str(old))
    ignored = {".git", ".trellis", "ccpanes", "node_modules", ".dart_tool", ".fvm", "build", "dist", "work", "reference", "skills"}
    documents = set()
    for folder, directories, filenames in os.walk(target, followlinks=False):
        directories[:] = [name for name in directories if name not in ignored]
        documents.update(Path(folder) / name for name in filenames if name.endswith(".md"))
    for path in sorted(documents | set(old_files)):
        source_path, content = changes.read(path.relative_to(target).as_posix())
        if path.is_relative_to(old_root):
            relative = path.relative_to(old_root)
            new, _ = changes.read("docs/notes/" + relative.as_posix())
            if path.suffix == ".md":
                content = rewrite_note_links(content.decode("utf-8"), path, target).encode("utf-8")
            changes.write(new, content)
            changes.write(source_path, None)
        elif path.suffix == ".md":
            rewritten = rewrite_note_links(content.decode("utf-8"), path, target).encode("utf-8")
            if rewritten != content:
                changes.write(source_path, rewritten)
            else:
                del changes.before[source_path]
    config["notes_dir"] = "docs/notes"
    changes.write(config_path, json_bytes(config))
    if not old_files and not new_root.exists():
        keep, _ = changes.read("docs/notes/.gitkeep")
        changes.write(keep, b"")
    return target, changes


def apply(changes):
    """写入前再查基线；单文件原子替换，I/O 失败还原本批已写内容。"""
    for path, expected in changes.before.items():
        checked = destination(changes.target, path.relative_to(changes.target).as_posix())
        if existing(checked) != expected:
            raise ValueError(str(path) + "：预览后文件发生变化，未写入任何文件")
    applied, created = [], []
    try:
        for path, content in changes:
            parents = []
            parent = path.parent
            while not parent.exists():
                parents.append(parent)
                parent = parent.parent
            path.parent.mkdir(parents=True, exist_ok=True)
            created.extend(reversed(parents))
            if content is None:
                path.unlink()
            else:
                atomic_write(path, content)
            applied.append((path, content))
    except OSError as exc:
        failures = []
        for path, desired in reversed(applied):
            try:
                if existing(path) != desired:
                    failures.append(str(path) + "：另有并发改动，未覆盖")
                    continue
                original = changes.before[path]
                if original is None:
                    path.unlink()
                else:
                    atomic_write(path, original)
            except OSError as error:
                failures.append(str(error))
        for directory in reversed(created):
            try:
                directory.rmdir()
            except OSError:
                pass
        message = "写入失败，已还原本批已写文件：" + str(exc)
        if failures:
            message += "\n需要核对：" + "\n".join(failures)
        raise ValueError(message) from exc
    # 文件退役/迁移成功后仅清理空目录，保留其他任务的文件。
    for path, content in reversed(applied):
        if content is None:
            parent = path.parent
            while parent != changes.target:
                try:
                    parent.rmdir()
                except OSError:
                    break
                parent = parent.parent


@contextmanager
def checkout(repository, ref):
    """获取指定 GitHub 分支/标签/提交；目标项目此时还没有写入。"""
    repository = repository_url(repository)
    ref = reference(ref)
    with tempfile.TemporaryDirectory(prefix="lee-workflow-upstream-") as directory:
        source = Path(directory)
        commands = [
            ["git", "init", "--quiet", str(source)],
            ["git", "-C", str(source), "remote", "add", "origin", repository],
            ["git", "-C", str(source), "fetch", "--quiet", "--depth", "1", "origin", ref],
            ["git", "-C", str(source), "checkout", "--quiet", "--detach", "FETCH_HEAD"],
        ]
        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True, timeout=120,
                                    env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
            if result.returncode:
                raise ValueError("获取上游失败，目标项目未修改：\n" + result.stderr.strip())
        yield source


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    action = argv.pop(0) if argv and argv[0] in {"install", "update", "migrate-notes"} else "install"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, nargs="?" if action != "install" else None,
                        default=Path.cwd() if action != "install" else None, help="已有项目目录")
    parser.add_argument("--apply", action="store_true", help="实际写入；默认只预览")
    parser.add_argument("--source", type=Path, help="使用已下载的源目录，不联网")
    parser.add_argument("--repo", help="升级来源 GitHub owner/repo 或 HTTPS 地址")
    parser.add_argument("--ref", help="升级到指定分支、标签或提交；默认上游主分支")
    parser.add_argument("--adopt", action="store_true", help="已核对的旧接入登记：保留项目适配，其余分发文件须相同")
    args = parser.parse_args(argv)
    if action != "update" and (args.repo or args.ref):
        parser.error("--repo/--ref 仅适用于 update；首次安装先克隆或指定 --source")
    if action != "install" and args.adopt:
        parser.error("--adopt 仅适用于 install")
    if action == "migrate-notes" and args.source:
        parser.error("migrate-notes 使用本地项目文件，不接受 --source")
    if args.source and (args.repo or args.ref):
        parser.error("--source 与 --repo/--ref 不能同时使用")

    def execute(source):
        if action == "migrate-notes":
            target, changes = plan_note_migration(args.target)
        else:
            target, changes = plan_update(args.target, source) if action == "update" else plan(args.target, source, args.adopt)
        print(("实际" if args.apply else "预览") + {"update": "升级：", "install": "接入：", "migrate-notes": "迁移记录："}[action], target)
        for path, content in changes:
            operation = "移除：" if content is None else "更新：" if path.exists() else "新增："
            print(operation + path.relative_to(target).as_posix())
        if changes.preserved:
            print("保留项目内容：" + "、".join(changes.preserved))
        if args.apply:
            apply(changes)
            if action == "migrate-notes":
                old_root = destination(target, ".agents/notes")
                # 旧目录可能预建了没有文件的生命周期/分类树。
                for folder, _, _ in os.walk(old_root, topdown=False, followlinks=False):
                    try:
                        Path(folder).rmdir()
                    except OSError:
                        pass
        print(f"{'已处理' if args.apply else '待处理'} {len(changes)} 项。")
        return 0

    try:
        if action == "update" and not args.source:
            state = installed(args.target.expanduser().resolve())
            with checkout(args.repo or state["repository"], args.ref or state["branch"]) as source:
                return execute(source)
        return execute(args.source or ROOT)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
