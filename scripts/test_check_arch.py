#!/usr/bin/env python3
"""scripts/check-arch.py 的多语言与契约单元测试。"""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
import pathlib
import tempfile
import unittest

SCRIPT_PATH = pathlib.Path(__file__).resolve().parent / "check-arch.py"


def load_module():
    spec = importlib.util.spec_from_file_location("check_arch", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def write_file(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def run_cli(module, argv: list[str]) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = module.main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class CheckArchTest(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load_module()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_cfg(self, data: dict) -> pathlib.Path:
        cfg = {
            "version": 1,
            "source_root": "lib",
            "language": "dart",
            "max_file_lines": 20,
            "size_excluded_files": [],
            "hard_forbidden_layers": {
                "design": ["data", "features", "app"],
                "data": ["design", "features", "app"],
            },
            "ratchet_layer_edges": [
                {
                    "name": "app->features",
                    "from_layer": "app",
                    "to_layers": ["features"],
                    "baseline": [],
                }
            ],
            "cross_module": {"root_layer": "features", "baseline": []},
            "oversized_files": [],
            "ignore_baseline": {},
        }
        cfg.update(data)
        path = self.root / "arch.config.json"
        write_file(path, json.dumps(cfg, ensure_ascii=False, indent=2))
        return path

    def test_missing_default_config_skips_cleanly_while_explicit_missing_fails(self) -> None:
        code, out, err = run_cli(self.mod, ["--root", str(self.root), "--strict"])
        self.assertEqual(code, 0, out + err)
        self.assertIn("SKIP", out)

        code_explicit, _, err_explicit = run_cli(
            self.mod, ["--root", str(self.root), "--config", "missing.json"]
        )
        self.assertEqual(code_explicit, 2)
        self.assertIn("不存在", err_explicit)

    def test_dart_hard_forbidden_comments_and_ratchets(self) -> None:
        write_file(self.root / "pubspec.yaml", "name: demo\n")
        write_file(self.root / "lib/design/theme.dart", "class Theme {}\n")
        write_file(
            self.root / "lib/data/store.dart",
            """
// import '../features/a/a.dart';
/* /* export '../design/theme.dart'; */ */
const doc = '''
import '../features/a/a.dart';
// ignore: unused_field
''';
class Store {}
""",
        )
        write_file(self.root / "lib/features/a/a.dart", "import '../../data/store.dart';\nimport '../b/b.dart';\n")
        write_file(self.root / "lib/features/b/b.dart", "class B {}\n")
        write_file(self.root / "lib/app/home.dart", "import 'package:demo/features/a/a.dart';\n")

        self.write_cfg(
            {
                "ratchet_layer_edges": [
                    {
                        "name": "app->features",
                        "from_layer": "app",
                        "to_layers": ["features"],
                        "baseline": ["app/home.dart -> features/a/a.dart"],
                    }
                ],
                "cross_module": {
                    "root_layer": "features",
                    "baseline": ["features/a/a.dart -> features/b/b.dart"],
                },
            }
        )
        code, out, err = run_cli(self.mod, ["--root", str(self.root), "--strict"])
        self.assertEqual(code, 0, out + err)
        self.assertIn("FAIL 0 · WARN 0", out)

        # 引入硬禁止依赖 + 消除旧跨模块债务
        write_file(
            self.root / "lib/data/store.dart",
            "import '../app/home.dart' if (dart.library.io) '../design/theme.dart';\n",
        )
        write_file(self.root / "lib/features/a/a.dart", "import '../../data/store.dart';\n")
        code, out, _ = run_cli(self.mod, ["--root", str(self.root), "--json"])
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["fail"], 2)
        self.assertEqual(payload["warn"], 1)

    def test_typescript_aliases_ignores_and_oversized_ratchet(self) -> None:
        write_file(self.root / "src/data/api.ts", "export const x = 1;\n")
        write_file(
            self.root / "src/features/auth/index.ts",
            "import { x } from '@/data/api';\n// eslint-disable-next-line no-console -- debug\nexport const y = x;\n",
        )
        big = "\n".join(f"export const v{i} = {i};" for i in range(25)) + "\n"
        write_file(self.root / "src/features/auth/big.ts", big)
        write_file(self.root / "src/core/generated.ts", big)

        self.write_cfg(
            {
                "source_root": "src",
                "language": "ts",
                "path_aliases": {"@/": ""},
                "max_file_lines": 20,
                "size_excluded_files": ["core/generated.ts"],
                "oversized_files": ["features/auth/big.ts"],
                "ignore_baseline": {
                    "features/auth/index.ts::eslint-disable-next-line: no-console": 1
                },
            }
        )
        code, out, err = run_cli(self.mod, ["--root", str(self.root), "--strict"])
        self.assertEqual(code, 0, out + err)

        # 行号变化不误报；新增 @ts-ignore 失败
        write_file(
            self.root / "src/features/auth/index.ts",
            "\n\nimport { x } from '@/data/api';\n// eslint-disable-next-line no-console\n// @ts-ignore\nexport const y = x;\n",
        )
        code, out, _ = run_cli(self.mod, ["--root", str(self.root)])
        self.assertEqual(code, 1, out)
        self.assertIn("@ts-ignore", out)

    def test_python_relative_imports_and_dump_baseline(self) -> None:
        write_file(self.root / "pkg/data/__init__.py", "")
        write_file(self.root / "pkg/data/repo.py", "def load():\n    return 1\n")
        write_file(self.root / "pkg/features/__init__.py", "")
        write_file(self.root / "pkg/features/alpha/service.py", "from ..beta import helper  # type: ignore[import]\n")
        write_file(self.root / "pkg/features/beta/helper.py", '"""from ..alpha import service"""\nVAL = 1\n')

        self.write_cfg(
            {
                "source_root": "pkg",
                "language": "python",
                "package_name": "pkg",
                "hard_forbidden_layers": {"data": ["features"]},
                "ratchet_layer_edges": [],
                "cross_module": {"root_layer": "features", "baseline": []},
            }
        )
        code, out, err = run_cli(self.mod, ["--root", str(self.root), "--dump-baseline"])
        self.assertEqual(code, 0, out + err)
        snap = json.loads(out)
        self.assertIn("features/alpha/service.py -> features/beta/helper.py", snap["cross_module"])
        self.assertEqual(
            snap["ignore_baseline"],
            {"features/alpha/service.py::type: ignore[import]": 1},
        )

    def test_kotlin_and_go_presets(self) -> None:
        # Kotlin
        write_file(self.root / "kt/data/Repo.kt", "import com.demo.features.shelf.Shelf\nclass Repo\n")
        write_file(self.root / "kt/features/shelf/Shelf.kt", "class Shelf\n")
        self.write_cfg(
            {
                "source_root": "kt",
                "language": "kotlin",
                "package_name": "com.demo",
                "hard_forbidden_layers": {"data": ["features"]},
                "ratchet_layer_edges": [],
                "cross_module": None,
            }
        )
        code, out, _ = run_cli(self.mod, ["--root", str(self.root), "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["fail"], 1)

        # Go
        write_file(self.root / "go.mod", "module example.com/app\n")
        write_file(
            self.root / "internal/data/store.go",
            'package data\nimport (\n\t"example.com/app/internal/features/shelf"\n)\n//nolint:errcheck\n',
        )
        write_file(self.root / "internal/features/shelf/shelf.go", "package shelf\n")
        self.write_cfg(
            {
                "source_root": "internal",
                "language": "go",
                "package_name": "example.com/app/internal",
                "hard_forbidden_layers": {"data": ["features"]},
                "ratchet_layer_edges": [],
                "cross_module": None,
            }
        )
        code, out, _ = run_cli(self.mod, ["--root", str(self.root), "--json"])
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["fail"], 2)  # 1 hard violation + 1 unregistered nolint

    def test_invalid_configs_return_exit_code_2(self) -> None:
        for bad in [
            {"version": 2},
            {"language": "rust"},
            {"source_root": "../outside"},
            {"unknown_key": 1},
            {"max_file_lines": -1},
            {"ignore_baseline": {"a.dart::ignore: x": 0}},
        ]:
            with self.subTest(bad=bad):
                self.write_cfg(bad)
                code, _, _ = run_cli(self.mod, ["--root", str(self.root)])
                self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
