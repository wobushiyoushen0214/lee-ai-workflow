# Agent Note: 以 pstack 为形态基底重构工作流为「薄常驻内核 + 按需技能库」（v2.0.0 / M1）

Status: implemented

## Problem

`lee-ai-workflow v1.7.0` 是一本 859 行的常驻手册：每次会话都以同一份文档承担全部规则，实际任务大多只用 §4、§8、§9；规则靠自觉执行，缺少可按任务调用的具体步骤（playbook）与可引用的短原则。与此同时，pstack（MIT，Lauren Tan / Poteto，镜像 backnotprop/pstack）提供了成熟的「入口技能 + playbook + 原则」按需组织方式与调试/验证执行标准，但其默认行为（多 Agent 优先、不等人工、随意提交、PR 栈自动合并、零像素差）与 lee-ai-workflow 的授权边界、留痕与证据治理直接冲突。

## Decision

发布 `v2.0.0`（M1 骨架），以 pstack 的**形态**为基底，保留 lee-ai-workflow 的**治理内核**与**分发基建**：

- **薄常驻内核**：重写 `templates/AGENTS-entry.txt`（同步 `AGENTS.md` 受管块）为硬底线块：优先级、按风险选路径、询问边界、决定留痕、验证、记录单处、交付五项、授权与提交、单 Agent 默认、自检、升级与可选组件。
- **按需技能库 `skills/`**（纳入 `DIRECTORIES` 分发与安装基线）：
  - `skills/lee-mode/SKILL.md`：入口技能；优先顺序、四步流程、任务路由、原则索引与交付回复格式；宿主支持时可用 `/lee-mode` 触发。
  - `skills/lee-mode/playbooks/`：`bug-fix.md`、`feature.md`、`release.md` 三个 playbook，保留 G0–G9 阶段标签与 lee 的留痕、验证、证据、授权边界。
  - `skills/principle-*/SKILL.md`：10 条改写自 pstack（MIT）的原则（prove-it-works、fix-root-causes、sequence-verifiable-units、laziness-protocol、build-the-lever、encode-lessons-in-structure、separate-before-serializing-shared-state、test-behavior-not-implementation、model-the-domain、boundary-discipline），每条写明与 lee 规则的关系。
  - `skills/README.md` 与 `reference/pstack-LICENSE.txt`：来源与 MIT 许可归属。
- **工作流索引**：`docs/ai-workflow.md` 由 859 行手册改为索引：两层结构、优先顺序与冲突裁决表（pstack 默认 vs v2 取值：单 Agent 默认、Stop & Ask 询问边界、默认不提交、视觉目标以适配表为准、自动循环仅在 Runbook 明确开启时使用、TSV 日志由 Note 取代、高风险审查者按验收问题实际执行）、任务路由、询问边界、验证矩阵、V 标签、停止/复用/重验、高风险触发、记录与交付、v1.7 章节对照、变更记录。v1.7 原文保留在 Git 历史 `v1.7.0` 标签。
- **自检与分发**：`scripts/check-workflow.py` 新增 `check_skills()`（存在 `skills/` 时校验 `<name>/SKILL.md` frontmatter 的 `name` 与目录一致、`description` 非空、正文非空及 playbook 非空；无 `skills/` 的旧布局跳过），默认 `link_globs` 与 `workflow.config.json` 加入 `skills/**/*.md`；`scripts/install-workflow.py` 的 `DIRECTORIES` 加入 `skills`，升级新增、回退移除均走既有 SHA-256 基线与冲突整批拒绝逻辑。
- **文档同步**：`README.md`、`docs/distribution.md`（新增「从 v1.x 升级到 v2」）、`docs/workflow.md` 与受影响模板的「手册 §X」表述改为索引/受管块/技能入口；`workflow-package.json` 版本升为 2.0.0。
- **记录格式不变**：`docs/notes/` 生命周期与状态行、`docs/ux-evidence/`、`docs/releases/` 与 `check-workflow.py` 断言保持 v1.7 行为。

## Alternatives considered

- **在 859 行手册上继续打补丁**：改动小，但常驻上下文成本与「规则不可调用」的问题不变；否决。
- **整套照搬 pstack（默认多 Agent、`never-block-on-the-human`、commit liberally、autopilot 到合并）**：与 lee-ai-workflow 的授权边界、默认不提交、单 Agent 默认、项目视觉目标直接冲突，且其 Cursor 专属模型 slug/工具无法跨宿主；否决，只取其形态并逐项在冲突裁决表覆盖。
- **用 pstack 的 `npx skills add` / marketplace 取代 `lee-workflow.py` 安装器**：会丢掉 SHA-256 基线、冲突整批拒绝、AGENTS 受管块与回退清理，已接入项目无法平滑升级；否决。
- **保留 24 条原则全量导入**：多数与 lee 已有规则重复或偏 Cursor 工作流（arena/swarm/interrogate 依赖子 Agent 生态）；改为精选 10 条，其余留待 M2 按需评估。
- **一次到位补齐全部 playbook（纯 UI、重构、性能、多 Agent 等）**：范围过大、评审困难；改为 M1 先落 3 个主 playbook + 索引兜底，M2 补齐其余路由。

## Validation

- **脚本回归（V2）**：`python3 -m unittest discover -s scripts -p 'test_*.py' -v` 79/79 通过（原 72 项 + 新增 7 项：`check_skills` 4 项；`test_portable_workflow` 的 `test_skills_are_distributed_and_recorded`；`test_update_workflow` 的 v1.7→v2 升级保留记录与 v2→v1.7 回退移除未修改 skills）。新增测试初次运行 1 项失败（测试在 `plan()` 前写入定制 `docs/workflow.md` 触发既有冲突保护，非实现缺陷），调整测试顺序后通过。
- **工作流严格自检（V2）**：`python3 scripts/check-workflow.py --strict --commits 0` → 退出码 0，`FAIL 0 · WARN 0`（含新 `check_skills` 与 `skills/**/*.md` 链接检查）。
- **架构门禁（V2）**：`python3 scripts/check-arch.py --strict` → 退出码 0（上游仓库未配置 `arch.config.json`，按预期 `SKIP`）。
- **入口一致性**：`AGENTS.md` 受管块与 `templates/AGENTS-entry.txt` 逐字节一致（安装器快照校验 `entry_span` 亦通过）。
- **未验证**：未在真实已接入 v1.7 的业务项目上执行 `lee-workflow.py update --apply`（仅由临时目录升级/回退用例覆盖）；未在 Claude Code/Cursor/Codex 宿主中实测 `/lee-mode` 斜杠命令触发；M2 的其余 playbook 与 harness 适配未开始。

## Consequences

- 已接入项目升级到 v2.0.0 时：受管块替换为新薄块，`docs/ai-workflow.md` 变为索引，新增 `skills/`，`docs/workflow.md`、`workflow.config.json`、项目 Note/证据/发布记录保留；无需迁移记录。若项目自定义过旧受管块或旧 `docs/ai-workflow.md` 以外未被基线记录的改动，升级会整批拒绝并提示先合并。
- 下行兼容：回退到 v1.x 源目录会移除未本地修改的 `skills/` 并恢复旧入口块；本地修改过的受管文件仍触发冲突保护。
- 后续 M2 需补：其余 playbook（纯 UI 微调、refactor、perf、hotfix、investigation、multi-agent）、v1→v2 章节文档的细化、各宿主 harness 映射与可选的 pstack 原理扩展；这些不在本次已落范围。
- `SHA256SUMS` 仍是 v1.5.0 时代的历史清单，未随本次改动重算；本次未修改它。
