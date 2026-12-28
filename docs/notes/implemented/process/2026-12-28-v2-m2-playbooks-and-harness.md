# Agent Note: 补齐 v2 剩余 playbook、harness 适配与 v1→v2 升级说明（v2.1.0 / M2）

Status: implemented

## Problem

v2.0.0（M1）只落了 `bug-fix`、`feature`、`release` 三个 playbook，其余任务（纯 UI 微调、重构、性能、hotfix、只读调研、多 Agent 协作）在入口路由里只有「暂按索引通用规则执行」的兜底；同时缺少面向不同宿主的入口说明，以及已接入 v1.x 项目的升级步骤与做法落点对照。

## Decision

发布 `v2.1.0`（M2），在 M1 结构上补齐以下内容，安装与分发机制不变：

- **新增 6 个 playbook**（`skills/lee-mode/playbooks/`）：
  - `visual-parity.md`：纯 UI 微调与视觉对齐；沿用适配表的视觉目标（如 95% 一致，不追求逐像素），强调先确认纯视觉、格式/静态检查 + 最终一次画面核对、不跑行为测试，并写明与 pstack 零像素差做法的差别。
  - `refactoring.md`：行为不变的结构调整；基线先行、小步可回滚、`check-arch.py` 门禁与存量债务只减不增；跨 3+ 模块或架构职责变化升级为 feature/高风险。
  - `perf.md`：可量化优化；先定义指标与测量方法、profiling 定位、一次一个假设、没帮助的改动回滚、指标对比表；保留 hillclimb 节奏但不自动进入 PR 栈/持续循环。
  - `hotfix.md`：线上紧急缺陷的最短路径；复现、根因、定向验证、证据、发布记录、复盘不可省。
  - `investigation.md`：只读调研与排障；出处、区分事实/推断/猜测、不改文件不提交，发现需改动时交给对应 playbook 与授权。
  - `multi-agent.md`：明确授权后的多 Agent 协作；Lead/Worker/Reviewer 角色、写作用域互斥、共享文件归 Lead、每个任务自验 + Lead 最终检查、高风险时独立只读审查按验收问题实际执行、交接模板；不自动派子 Agent，不按固定模型 slug 路由。
- **新增 2 条原则**：`skills/principle-explain-the-number/`（资料来自 pstack，MIT）与 `skills/principle-outcome-oriented-execution/`，共 12 条；`skills/lee-mode/SKILL.md` 路由表与原则索引同步更新，成为 v2.1 的完整路由集合。
- **新增文档**：
  - `docs/harness/README.md`：宿主（Claude Code、Cursor、Codex、其他）入口与技能触发方式、工具映射、无注册时的「直接读取 SKILL.md」兜底；明确不写死模型名与宿主专属工具名，且宿主自带自动提交/自动建 PR/自动循环默认不启用。
  - `docs/migration-v1-v2.md`：已接入 v1.x 项目的升级步骤、v1 常见做法在 v2 的落点对照表、冲突与回退说明、验证边界。
- **分发与索引同步**：`scripts/install-workflow.py` 的 `FIXED_FILES` 加入 `docs/harness/README.md` 与 `docs/migration-v1-v2.md`（否则安装后的项目会断链）；`docs/ai-workflow.md` 更新任务路由、原则数、v1 章节对照、自检与维护链接及变更记录；`skills/README.md`、`README.md`、`docs/distribution.md` 同步；`workflow-package.json` 升至 2.1.0。

## Alternatives considered

- **把 harness 适配拆成每个宿主一份文件（如 pstack 的 docs/harness/*.md）**：目前只有入口与技能触发的少量差异，单文件对照表足够维护且不产生重复内容；若后续某宿主需要大段专属映射再拆分子文件。
- **为 pure-UI 视觉对齐引入图像 diff 门槛**：与 v1.7 明确的项目适配表视觉目标（95% 一致、不追求逐像素）冲突，且多数项目无此基建；保留「先有基线、不篡改基线」的纪律，门槛交给适配表。
- **一次性补齐 pstack 全部 playbook（arena、swarm、interrogate、autopilot 等）与全部 24 条原则**：多依赖子 Agent/模型路由与 PR 栈工作流，与默认单 Agent、授权边界冲突；M2 只补与 lee 治理兼容的 6 个任务路由与 2 条原则，其余按需在后续版本评估。
- **修改受管块补充 playbook 清单**：受管块已是「薄常驻内核」，不应再罗列路由细节；路由留在 `skills/lee-mode/SKILL.md`，避免常驻上下文膨胀和升级时受管块冲突范围扩大。

## Validation

- **首次失败记录（不计通过）**：加入路由回归后运行 `python3 -m unittest discover -s scripts -p 'test_*.py'`，3 项安装类测试失败：临时安装项目里 `docs/harness/README.md`、`docs/migration-v1-v2.md` 未随包分发导致断链（`check-workflow` 报 5 处断链）。已把两份文档加入 `FIXED_FILES`。
- **脚本回归（V2）**：全量 `python3 -m unittest discover -s scripts -p 'test_*.py' -v` 81/81 通过（原 79 项 + 新增 2 项：`test_every_routed_playbook_exists_and_is_indexed` 校验 9 个 playbook 与入口路由、索引一致；`test_principles_are_indexed_and_exist` 校验 12 条原则均被入口索引）。
- **工作流严格自检（V2）**：`python3 scripts/check-workflow.py --strict --commits 0` → 退出码 0，`FAIL 0 · WARN 0`（含新 playbook 与原则的 frontmatter、链接检查）。
- **架构门禁（V2）**：`python3 scripts/check-arch.py --strict` → 退出码 0（`SKIP`，本仓库未配置 `arch.config.json`）。
- **临时项目升级往返（V2）**：
  - v1.7.0 源目录安装 → 当前工作树 `update --apply`：处理 41 项，68 个受管文件，版本 2.1.0；`skills/lee-mode/playbooks/` 含 9 个 playbook，`docs/harness/README.md` 与 `docs/migration-v1-v2.md` 均就位；`check-workflow --root <临时项目> --strict --commits 0` → `FAIL 0 · WARN 0`，AGENTS 块外内容与项目适配文件保留。
  - M1 态源目录（`git archive db30b4d`）安装 → 当前工作树 `update --apply`：处理 18 项，同样 68 个受管文件、版本 2.1.0，严格自检通过。
- **本决策记录首跑失败（已修复，不计通过）**：记录初稿中链接写成 `../../../docs/migration-v1-v2.md` 导致 `check-workflow --strict` 报 1 处断链，改为 `../../../migration-v1-v2.md` 后复跑 `FAIL 0 · WARN 0`。
- **真实项目升级发现（已修正文档，V2）**：在 v1.7.0 的两个业务项目（`momofish-flutter`、`wisdomcity-app`）上用项目内的旧版 `scripts/lee-workflow.py update` 预览时只列出 16 个旧文件，未包含 `skills/` 与两份新文档（旧安装器的受管清单没有新路径）。改用 v2 源目录的安装器 `python3 <v2>/scripts/lee-workflow.py update <project> --source <v2> --apply` 后正确预览并应用 41 项，两个项目升级后 `check-workflow --strict` 结果：`momofish-flutter` `FAIL 0 · WARN 0`；`wisdomcity-app` 仅剩升级前既有的 `docs/BUILD.md` 2 处 APK 断链，与升级无关。已把「v1.x 须用 v2 安装器或执行两次 update」写入 `docs/migration-v1-v2.md` 与 `docs/distribution.md`。
- **未验证**：未在各宿主实际注册并触发 `/lee-mode`；未在真实已接入项目执行 `update --apply`；如需真实业务项目升级，按 [migration-v1-v2.md](../../../migration-v1-v2.md) 先预览再执行。

## Consequences

- 已接入 v1.x 或 v2.0.0 的项目升级到 v2.1.0 时会新增 6 个 playbook 文件、2 个原则目录和两份文档并更新索引/入口技能，其余记录与适配文件不变。
- 路由集合已覆盖 v1.7 全部章节（异常与多 Agent 迁入 hotfix/multi-agent），不再有「暂无独立 playbook」的兜底行。
- 后续可选项：更多 pstack 原则、按宿主拆分子文件、决策画布接入 lee-mode；均不在本次范围。
