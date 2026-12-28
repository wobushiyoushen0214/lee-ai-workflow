"""真实临时项目断言升级、配置保留、冲突、回滚及已安装命令入口；不联网。"""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("install_workflow", ROOT / "scripts/install-workflow.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class UpdateWorkflowTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.target = self.root / "已有项目 with spaces"
        self.target.mkdir()
        self.old = self.source("old", "1.4.0")
        self.new = self.source("new", "1.4.1")
        self.write(self.new, "docs/ai-workflow.md", (self.new / "docs/ai-workflow.md").read_bytes() + b"\nupdated rule\n")

    def source(self, name, version):
        source = self.root / name
        source.mkdir()
        for path in installer.files():
            self.write(source, path.relative_to(ROOT), path.read_bytes())
        package = json.loads((source / installer.PACKAGE).read_text())
        package["version"] = version
        self.write(source, installer.PACKAGE, installer.json_bytes(package))
        return source

    def write(self, root, relative, content):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def tree(self):
        return {p.relative_to(self.target).as_posix(): p.read_bytes()
                for p in self.target.rglob("*") if p.is_file() and "__pycache__" not in p.parts}

    def install(self):
        _, changes = installer.plan(self.target, self.old)
        installer.apply(changes)

    def update(self):
        _, changes = installer.plan_update(self.target, self.new)
        installer.apply(changes)
        return changes

    def test_first_install_records_source_and_hashes(self):
        self.install()
        state = installer.installed(self.target)
        self.assertEqual(state["version"], "1.4.0")
        self.assertEqual(state["repository"], "https://github.com/wobushiyoushen0214/lee-ai-workflow")
        self.assertEqual(state["files"]["docs/ai-workflow.md"], installer.digest((self.target / "docs/ai-workflow.md").read_bytes()))

    def test_update_preserves_adaptation_notes_and_agents_outer_bytes(self):
        original = b"# local rules\r\n\r\nkeep these bytes"
        self.write(self.target, "AGENTS.md", original)
        self.install()
        agents = self.target / "AGENTS.md"
        suffix = b"\r\n\r\n# additional project rules\r\n"
        agents.write_bytes(agents.read_bytes() + suffix)
        self.write(self.target, "docs/workflow.md", b"project commands")
        self.write(self.target, "workflow.config.json", b'{"project": "custom"}')
        self.write(self.target, ".agents/notes/implemented/feature/local.md", b"project note")
        entry = self.new / "templates/AGENTS-entry.txt"
        entry.write_bytes(entry.read_bytes().replace(installer.END.encode(), b"updated entry\n" + installer.END.encode()))
        self.update()
        self.assertTrue(agents.read_bytes().startswith(original + b"\n\n"))
        self.assertTrue(agents.read_bytes().endswith(suffix))
        self.assertIn(b"updated entry", agents.read_bytes())
        self.assertEqual((self.target / "docs/workflow.md").read_bytes(), b"project commands")
        self.assertEqual((self.target / "workflow.config.json").read_bytes(), b'{"project": "custom"}')
        self.assertEqual((self.target / ".agents/notes/implemented/feature/local.md").read_bytes(), b"project note")
        self.assertEqual((self.target / "docs/ai-workflow.md").read_bytes(), (self.new / "docs/ai-workflow.md").read_bytes())
        self.assertEqual(installer.installed(self.target)["version"], "1.4.1")

    def test_same_version_update_is_noop(self):
        self.install()
        _, changes = installer.plan_update(self.target, self.old)
        self.assertEqual(changes, [])
        before = self.tree()
        installer.apply(changes)
        self.assertEqual(self.tree(), before)

    def test_managed_file_conflict_blocks_entire_batch(self):
        self.install()
        self.write(self.target, "docs/ai-workflow.md", b"local rule change")
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "未写入任何文件"):
            installer.plan_update(self.target, self.new)
        self.assertEqual(self.tree(), before)

    def test_local_edit_with_unchanged_upstream_is_preserved(self):
        self.install()
        self.write(self.target, "templates/blocked.txt", b"local template")
        self.update()
        self.assertEqual((self.target / "templates/blocked.txt").read_bytes(), b"local template")
        self.assertEqual(installer.installed(self.target)["files"]["templates/blocked.txt"],
                         installer.digest((self.old / "templates/blocked.txt").read_bytes()))

    def test_agents_block_conflict_blocks_other_updates(self):
        self.install()
        agents = self.target / "AGENTS.md"
        agents.write_bytes(agents.read_bytes().replace(installer.END.encode(), b"local block\n" + installer.END.encode()))
        entry = self.new / "templates/AGENTS-entry.txt"
        entry.write_bytes(entry.read_bytes().replace(installer.END.encode(), b"new block\n" + installer.END.encode()))
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "工作流块"):
            installer.plan_update(self.target, self.new)
        self.assertEqual(self.tree(), before)

    def test_added_and_retired_managed_templates(self):
        self.write(self.old, "templates/retired.txt", b"old template")
        self.write(self.new, "templates/new.txt", b"new template")
        self.install()
        self.update()
        self.assertFalse((self.target / "templates/retired.txt").exists())
        self.assertEqual((self.target / "templates/new.txt").read_bytes(), b"new template")

    def test_local_change_to_retired_template_is_not_deleted(self):
        self.write(self.old, "templates/retired.txt", b"old template")
        self.install()
        self.write(self.target, "templates/retired.txt", b"project custom template")
        before = self.tree()
        with self.assertRaises(ValueError):
            installer.plan_update(self.target, self.new)
        self.assertEqual(self.tree(), before)

    def legacy_skill(self, content=b"legacy rules"):
        path = self.write(self.target, ".agents/skills/write-notes-like-deepseek/SKILL.md", content)
        state = installer.installed(self.target)
        state["files"][path.relative_to(self.target).as_posix()] = installer.digest(content)
        self.write(self.target, installer.STATE, installer.json_bytes(state))
        return path

    def test_old_skill_baseline_is_accepted_and_unmodified_skill_is_retired(self):
        self.install()
        path = self.legacy_skill()
        self.update()
        self.assertFalse(path.exists())
        self.assertNotIn(path.relative_to(self.target).as_posix(), installer.installed(self.target)["files"])

    def test_new_package_omits_legacy_skill_but_explicit_old_package_keeps_it(self):
        path = ".agents/skills/write-notes-like-deepseek/SKILL.md"
        self.write(self.new, path, b"old package rules")
        contents, _, _ = installer.snapshot(self.new)
        self.assertIn(path, contents)
        package = json.loads((self.new / installer.PACKAGE).read_text())
        package["version"] = "1.6.0"
        self.write(self.new, installer.PACKAGE, installer.json_bytes(package))
        contents, _, _ = installer.snapshot(self.new)
        self.assertNotIn(path, contents)

    def test_customized_legacy_skill_blocks_update_without_deleting_changes(self):
        self.install()
        path = self.legacy_skill()
        path.write_bytes(b"project custom rules")
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "本地与上游同时改动"):
            installer.plan_update(self.target, self.new)
        self.assertEqual(self.tree(), before)

    def test_note_migration_keeps_content_status_and_custom_config(self):
        self.write(self.target, "workflow.config.json", installer.json_bytes({"notes_dir": ".agents/notes", "evidence_dir": "custom/evidence"}))
        content = b"# Agent Note: legacy\n\nStatus: implemented\nArchived: 2026-11-23\n\nunchanged local edits\n"
        self.write(self.target, ".agents/notes/archived/process/2026-11-23-a.md", content)
        self.write(self.target, "docs/report.md", b'[decision](../.agents/notes/archived/process/2026-11-23-a.md#why)\n')
        before = self.tree()
        _, changes = installer.plan_note_migration(self.target)
        self.assertEqual(self.tree(), before)
        installer.apply(changes)
        self.assertEqual((self.target / "docs/notes/archived/process/2026-11-23-a.md").read_bytes(), content)
        self.assertFalse((self.target / ".agents/notes/archived/process/2026-11-23-a.md").exists())
        self.assertEqual((self.target / "docs/report.md").read_bytes(), b'[decision](../docs/notes/archived/process/2026-11-23-a.md#why)\n')
        self.assertEqual(json.loads((self.target / "workflow.config.json").read_text()), {"notes_dir": "docs/notes", "evidence_dir": "custom/evidence"})
        self.assertEqual(installer.plan_note_migration(self.target)[1], [])

    def test_note_migration_target_collision_blocks_whole_batch(self):
        relative = "implemented/process/2026-11-23-a.md"
        self.write(self.target, ".agents/notes/" + relative, b"local edits")
        self.write(self.target, "docs/notes/" + relative, b"other record")
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "迁移目标已存在"):
            installer.plan_note_migration(self.target)
        self.assertEqual(self.tree(), before)

    def test_note_migration_does_not_guess_custom_path_or_follow_symlinks(self):
        self.write(self.target, "workflow.config.json", b'{"notes_dir": "review/notes"}')
        with self.assertRaisesRegex(ValueError, "自定义"):
            installer.plan_note_migration(self.target)
        (self.target / "workflow.config.json").unlink()
        note = self.write(self.target, ".agents/notes/implemented/process/2026-11-23-a.md", b"note")
        note.unlink()
        note.symlink_to(self.write(self.root, "outside.md", b"outside"))
        with self.assertRaisesRegex(ValueError, "符号链接"):
            installer.plan_note_migration(self.target)

    def test_note_migration_concurrent_edits_and_io_failure_are_preserved(self):
        note = self.write(self.target, ".agents/notes/implemented/process/2026-11-23-a.md", b"note")
        _, changes = installer.plan_note_migration(self.target)
        note.write_bytes(b"later local edit")
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "发生变化"):
            installer.apply(changes)
        self.assertEqual(self.tree(), before)
        _, changes = installer.plan_note_migration(self.target)
        original_write = installer.atomic_write
        calls = 0
        def fail_after_move(path, content):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("fixture disk failure")
            original_write(path, content)
        with mock.patch.object(installer, "atomic_write", side_effect=fail_after_move):
            with self.assertRaisesRegex(ValueError, "已还原"):
                installer.apply(changes)
        self.assertEqual(self.tree(), before)

    def test_v17_update_distributes_arch_guard_and_downgrade_cleans_unmodified_scripts(self):
        v16 = self.source("v16", "1.6.0")
        v17 = self.source("v17", "1.7.0")
        _, changes = installer.plan(self.target, v16)
        installer.apply(changes)
        self.assertFalse((self.target / "scripts/check-arch.py").exists())
        # 项目自有 arch.config.json 不属于受管理文件，升级与回退均应保留。
        self.write(self.target, "arch.config.json", b'{"version": 1}\n')

        _, up = installer.plan_update(self.target, v17)
        installer.apply(up)
        self.assertTrue((self.target / "scripts/check-arch.py").is_file())
        self.assertTrue((self.target / "scripts/test_check_arch.py").is_file())
        self.assertTrue((self.target / "templates/arch-guard.json").is_file())
        self.assertEqual((self.target / "arch.config.json").read_bytes(), b'{"version": 1}\n')

        _, down = installer.plan_update(self.target, v16)
        installer.apply(down)
        self.assertFalse((self.target / "scripts/check-arch.py").exists())
        self.assertFalse((self.target / "scripts/test_check_arch.py").exists())
        self.assertEqual((self.target / "arch.config.json").read_bytes(), b'{"version": 1}\n')

    def strip_skills(self, source):
        shutil.rmtree(source / "skills")
        return source

    def test_v2_update_adds_skills_and_keeps_records(self):
        old = self.strip_skills(self.source("v17", "1.7.0"))
        new = self.source("v20", "2.0.0")
        _, changes = installer.plan(self.target, old)
        installer.apply(changes)
        self.assertFalse((self.target / "skills").exists())
        self.write(self.target, "docs/workflow.md", b"project commands")
        self.write(self.target, "docs/notes/implemented/process/2026-12-24-local.md", b"local note")
        _, up = installer.plan_update(self.target, new)
        installer.apply(up)
        self.assertTrue((self.target / "skills/lee-mode/SKILL.md").is_file())
        self.assertTrue((self.target / "skills/lee-mode/playbooks/bug-fix.md").is_file())
        self.assertIn("skills/lee-mode/SKILL.md", installer.installed(self.target)["files"])
        agents = (self.target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("skills/lee-mode/SKILL.md", agents)
        self.assertEqual((self.target / "docs/workflow.md").read_bytes(), b"project commands")
        self.assertEqual((self.target / "docs/notes/implemented/process/2026-12-24-local.md").read_bytes(), b"local note")
        self.assertEqual(installer.installed(self.target)["version"], "2.0.0")

    def test_downgrade_to_v17_removes_unmodified_skills(self):
        old = self.strip_skills(self.source("v17", "1.7.0"))
        new = self.source("v20", "2.0.0")
        _, changes = installer.plan(self.target, new)
        installer.apply(changes)
        _, down = installer.plan_update(self.target, old)
        installer.apply(down)
        self.assertFalse((self.target / "skills").exists())
        self.assertNotIn("skills/lee-mode/SKILL.md", installer.installed(self.target)["files"])
        self.assertEqual(installer.installed(self.target)["version"], "1.7.0")

    def test_migration_rewrites_only_local_markdown_links(self):
        text = ('old prose .agents/notes/a.md\n'
                '[note](../.agents/notes/a.md#why)\n'
                '[angle](<../.agents/notes/a.md> "title")\n'
                '[ref]: ../.agents/notes/a.md "title"\n'
                '[skill](../.agents/skills/write-notes-like-deepseek/SKILL.md)\n'
                '[remote](https://example.com/.agents/notes/a.md)\n'
                '`[code](../.agents/notes/a.md)`\n'
                '```md\n[fake](../.agents/notes/a.md)\n```\n')
        expected = text.replace('[note](../.agents/notes/', '[note](../docs/notes/').replace('[angle](<../.agents/notes/', '[angle](<../docs/notes/').replace('[ref]: ../.agents/notes/', '[ref]: ../docs/notes/').replace('[skill](../.agents/skills/write-notes-like-deepseek/SKILL.md)', '[skill](../docs/ai-workflow.md#51-方案记录规则)')
        self.assertEqual(installer.rewrite_note_links(text), expected)

    def test_migrate_notes_cli_preview_and_apply_do_not_use_network(self):
        self.write(self.target, ".agents/notes/implemented/process/2026-11-23-a.md", b"note")
        before = self.tree()
        with mock.patch.object(installer, "checkout", side_effect=AssertionError("不联网")):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(installer.main(["migrate-notes", str(self.target)]), 0)
                self.assertEqual(self.tree(), before)
                self.assertEqual(installer.main(["migrate-notes", str(self.target), "--apply"]), 0)
        self.assertTrue((self.target / "docs/notes/implemented/process/2026-11-23-a.md").is_file())

    def test_note_migration_keeps_links_to_other_repositories(self):
        self.write(self.target, ".agents/notes/implemented/process/2026-11-23-a.md", b"note")
        text = ('[local](../.agents/notes/implemented/process/2026-11-23-a.md)\n'
                '[other](../../other/.agents/notes/implemented/process/2026-11-23-a.md#why)\n'
                '[other skill](../../other/.agents/skills/write-notes-like-deepseek/SKILL.md)\n')
        path = self.write(self.target, "docs/report.md", text.encode())
        _, changes = installer.plan_note_migration(self.target)
        installer.apply(changes)
        self.assertEqual(path.read_text(), text.replace('[local](../.agents/notes/', '[local](../docs/notes/'))

    def test_new_file_collision_is_not_overwritten(self):
        self.write(self.new, "templates/new.txt", b"upstream template")
        self.install()
        self.write(self.target, "templates/new.txt", b"existing project template")
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "冲突"):
            installer.plan_update(self.target, self.new)
        self.assertEqual(self.tree(), before)

    def test_removed_local_file_stays_removed_when_upstream_is_unchanged(self):
        self.install()
        (self.target / "templates/blocked.txt").unlink()
        self.update()
        self.assertFalse((self.target / "templates/blocked.txt").exists())

    def test_adopt_keeps_project_adaptation_without_accepting_arbitrary_rules(self):
        self.install()
        (self.target / installer.STATE).unlink()
        self.write(self.target, "docs/workflow.md", b"adapted commands")
        self.write(self.target, "workflow.config.json", b"adapted configuration")
        _, changes = installer.plan(self.target, self.old, adopt=True)
        installer.apply(changes)
        self.assertEqual((self.target / "docs/workflow.md").read_bytes(), b"adapted commands")
        self.assertEqual((self.target / "workflow.config.json").read_bytes(), b"adapted configuration")
        (self.target / installer.STATE).unlink()
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "已存在不同内容"):
            installer.plan(self.target, self.new, adopt=True)
        self.assertEqual(self.tree(), before)

    def test_update_without_installation_record_is_rejected(self):
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "没有安装记录"):
            installer.plan_update(self.target, self.new)
        self.assertEqual(self.tree(), before)

    def test_invalid_record_cannot_manage_business_files(self):
        self.install()
        state = installer.installed(self.target)
        for relative in ["../outside.txt", "lib/main.dart", ".agents/notes/local.md"]:
            invalid = {**state, "files": {relative: installer.digest(b"")}}
            self.write(self.target, installer.STATE, installer.json_bytes(invalid))
            before = self.tree()
            with self.assertRaisesRegex(ValueError, "无效路径"):
                installer.plan_update(self.target, self.new)
            self.assertEqual(self.tree(), before)

    def test_symlinked_target_file_and_parent_are_rejected(self):
        self.install()
        path = self.target / "docs/ai-workflow.md"
        path.unlink()
        outside = self.write(self.root, "outside.md", b"outside")
        path.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "符号链接"):
            installer.plan_update(self.target, self.new)
        self.assertEqual(outside.read_bytes(), b"outside")
        path.unlink()
        self.write(self.target, "docs/ai-workflow.md", (self.old / "docs/ai-workflow.md").read_bytes())
        folder = self.target / "templates"
        folder.rename(self.target / "templates-original")
        folder.symlink_to(self.target / "templates-original", target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "符号链接"):
            installer.plan_update(self.target, self.new)

    def test_preview_preconditions_prevent_overwriting_later_edits(self):
        self.install()
        _, changes = installer.plan_update(self.target, self.new)
        self.write(self.target, "docs/ai-workflow.md", b"edited after preview")
        before = self.tree()
        with self.assertRaisesRegex(ValueError, "发生变化"):
            installer.apply(changes)
        self.assertEqual(self.tree(), before)

    def test_io_failure_restores_already_written_files(self):
        self.install()
        before = self.tree()
        _, changes = installer.plan_update(self.target, self.new)
        original = installer.atomic_write
        calls = 0

        def failing_write(path, content):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("fixture disk failure")
            original(path, content)

        with mock.patch.object(installer, "atomic_write", side_effect=failing_write):
            with self.assertRaisesRegex(ValueError, "已还原"):
                installer.apply(changes)
        self.assertEqual(self.tree(), before)

    def test_installed_update_command_preview_and_apply(self):
        self.install()
        command = [sys.executable, str(self.target / "scripts/lee-workflow.py"), "update",
                   "--source", str(self.new)]
        before = self.tree()
        preview = subprocess.run(command, cwd=self.target, capture_output=True, text=True)
        self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
        self.assertEqual(self.tree(), before)
        updated = subprocess.run(command + ["--apply"], cwd=self.target, capture_output=True, text=True)
        self.assertEqual(updated.returncode, 0, updated.stdout + updated.stderr)
        self.assertEqual(installer.installed(self.target)["version"], "1.4.1")

    def test_online_source_failure_does_not_change_project(self):
        self.install()
        before = self.tree()
        with mock.patch.object(installer, "checkout", side_effect=ValueError("fixture network failure")):
            with contextlib.redirect_stderr(io.StringIO()):
                result = installer.main(["update", str(self.target), "--apply"])
        self.assertEqual(result, 1)
        self.assertEqual(self.tree(), before)

    def test_source_without_valid_package_metadata_is_rejected(self):
        self.write(self.new, installer.PACKAGE, b"[]")
        with self.assertRaisesRegex(ValueError, "源目录"):
            installer.plan(self.target, self.new)
        self.assertEqual(self.tree(), {})


if __name__ == "__main__":
    unittest.main()
