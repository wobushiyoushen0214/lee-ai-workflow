# 从 v1.x 升级到 v2

面向已接入 lee-ai-workflow v1.x 的项目。机制细节见[安装与升级](distribution.md#从-v1x-升级到-v2)，本文件给操作步骤与 v1 做法的落点对照。

## 步骤

1. **用 v2 源的安装器预览升级（不写文件）**：
   ```bash
   python3 /path/to/lee-ai-workflow-v2/scripts/lee-workflow.py update /path/to/project
   ```
   确认计划后再加 `--apply`。也可以加 `--source /path/to/lee-ai-workflow-v2` 离线执行，或用 `--ref <分支或标签>` 从远端获取 v2。

   > v1.x 项目内置的旧版 `scripts/lee-workflow.py` 只认识旧的受管文件清单，不认识 `skills/`、`docs/harness/README.md` 与 `docs/migration-v1-v2.md`，在项目内直接运行它只会升级旧文件。若已经这样执行过，再运行一次 `python3 scripts/lee-workflow.py update --apply`（此时已是新版安装器）即可补齐新增文件，然后按下一步核对。
2. 核对结果：`AGENTS.md` 受管块替换为薄常驻内核且块外字节保留；`docs/ai-workflow.md` 变为索引；新增 `skills/`（`lee-mode`、playbook、原则）；`docs/workflow.md`、`workflow.config.json`、`docs/notes`、`docs/ux-evidence`、`docs/releases` 未被改动。
3. 若项目自定义过 `workflow.config.json` 的 `link_globs`，加入 `skills/**/*.md` 让技能内链接进入自检。
4. 运行 `python3 scripts/check-workflow.py --strict --commits 0`；项目有 `arch.config.json` 时再运行 `python3 scripts/check-arch.py --strict`。
5. 按 [harness 适配](harness/README.md) 确认宿主入口（例如只有 `CLAUDE.md` 的项目加 `@AGENTS.md`）；项目自定义文档中仍写「手册 §X」的引用改为指向本索引或对应 playbook。

## v1 常见做法在 v2 的落点

| v1 做法 | v2 位置 |
|---|---|
| 按 §4.3 风险分级选路径 | `AGENTS.md` 受管块「按风险选路径」+ [lee-mode](../skills/lee-mode/SKILL.md) 四步 |
| §8.5 高风险全量回归 + 独立只读审查 | [索引「高风险触发」](ai-workflow.md#高风险触发)；[feature](../skills/lee-mode/playbooks/feature.md)、[release](../skills/lee-mode/playbooks/release.md)、[refactoring](../skills/lee-mode/playbooks/refactoring.md)、[hotfix](../skills/lee-mode/playbooks/hotfix.md) |
| §8.4 停止、复用、重验 | [索引「停止、复用与重验」](ai-workflow.md#停止复用与重验) |
| §9 证据与记录 | [索引「记录与交付」](ai-workflow.md#记录与交付)；模板不变 |
| §10 提交规范 | `AGENTS.md` 提交信息与 [commit-message.txt](../templates/commit-message.txt) |
| §11 发布与回滚 | [release](../skills/lee-mode/playbooks/release.md) |
| §12 异常与复盘 | [hotfix](../skills/lee-mode/playbooks/hotfix.md) + [postmortem.md](../templates/postmortem.md) |
| §13 多 Agent | [multi-agent](../skills/lee-mode/playbooks/multi-agent.md)（获得授权后） |
| §14 自动化门禁 | `scripts/check-workflow.py`（含 `check_skills`）与 `scripts/check-arch.py`，行为不变 |

## 冲突与回退

- 升级遇到「本地与上游同时改动」会整批拒绝、不写任何文件：先 diff 核对，把项目特殊要求迁入 `docs/workflow.md` 或 `arch.config.json`（这两个是项目适配文件，不被覆盖），再重试；没有 force 覆盖。
- 回退到 v1.x 源目录：未本地修改的 `skills/` 会随基线移除，入口块恢复旧版；本地修改过的受管理文件仍会阻止整批写入。
- Note 生命周期、证据入口、发布记录与提交检查的断言不变，已接入项目无需迁移记录。

## 验证边界

本说明基于临时项目的 v1.7.0 → v2 真实升级/回退往返；具体业务项目的本地定制差异按上面的冲突流程处理。
