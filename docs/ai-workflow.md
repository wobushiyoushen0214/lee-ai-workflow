# lee-ai-workflow v2 · 工作流索引

> **版本**：v2.1.0（2026-12-28）
> **定位**：从「一本 859 行的常驻手册」改为「薄常驻内核 + 按需技能库」。硬底线在项目 `AGENTS.md` 受管块；执行步骤在 `skills/`；本文件是索引、冲突裁决与 v1 章节对照。
> **记录格式不变**：`docs/notes/`、`docs/ux-evidence/`、`docs/releases/` 的目录、状态行与 `scripts/check-workflow.py` 断言与 v1.7.0 完全一致，已接入项目升级无需迁移记录。v1.7.0 完整手册原文可在本仓库 Git 历史（`v1.7.0` 标签）查阅。

## 两层结构

| 层 | 位置 | 什么时候读 |
|---|---|---|
| 常驻内核 | `AGENTS.md` 受管块（模板 [AGENTS-entry.txt](../templates/AGENTS-entry.txt)） | 每次会话自动加载：授权、留痕、验证、交付硬规则 |
| 入口技能 | [skills/lee-mode/SKILL.md](../skills/lee-mode/SKILL.md) | 每次改动前读一次，按任务路由到 playbook |
| Playbook | `skills/lee-mode/playbooks/*.md` | 只读命中的那一个 |
| 原则 | `skills/principle-*/SKILL.md` | 只读本次引用的那几条 |
| 适配表与配置 | [docs/workflow.md](workflow.md)、`workflow.config.json` | 项目真实命令、路径、特殊要求 |
| 模板 | [templates/README.md](../templates/README.md) | 写 Note、证据、发布记录、回复时 |
| 自检与门禁 | `scripts/check-workflow.py`、`scripts/check-arch.py` | 收尾与发版前 |

宿主支持斜杠命令时（如 Claude Code、Cursor）可直接用 `/lee-mode`；不支持时由 AI 直接读取 `skills/lee-mode/SKILL.md`。宿主差异与入口配置见 [harness 适配](harness/README.md)，v1 项目升级步骤见 [从 v1.x 升级到 v2](migration-v1-v2.md)。

## 优先顺序与冲突裁决

1. 用户当前指令与会话中已有授权。
2. 项目约定：`AGENTS.md` 受管块、[适配表](workflow.md)、`workflow.config.json`。
3. 入口技能、playbook 与原则。[skills/README.md](../skills/README.md) 记录了原则来源（pstack，MIT）。

pstack 来源的做法与本流程冲突时，v2 一律采用右列：

| pstack 默认 | lee-ai-workflow v2 |
|---|---|
| 默认派子 Agent、按角色写死模型 | 单 Agent 默认；授权后才进入多 Agent 协作；模型由宿主与项目适配表决定 |
| Never block on the human | 可逆工作自主推进；不可逆与对外动作按下方[询问边界](#询问边界) |
| Commit liberally | 无授权默认不提交、不推送 |
| visual-parity 零像素差 | 视觉目标以项目适配表为准 |
| autonomous-run / autopilot-full 一路到合并 | 仅在项目 Runbook 明确开启时使用；默认停在本地可验证单元 |
| show-me-your-work 的 TSV 日志 | 不引入第二套留痕：决定与验证结论写在同一条 Note |
| 仅作者自检、外部评审给 PASS | 高风险时由不共享实现上下文的审查者按验收问题实际执行或复核证据 |

## 任务路由

| 任务 | playbook（v2.1 / M2） |
|---|---|
| 可复现行为缺陷 | [bug-fix.md](../skills/lee-mode/playbooks/bug-fix.md) |
| 新能力、规则/契约/架构调整、重要决定 | [feature.md](../skills/lee-mode/playbooks/feature.md) |
| 纯 UI 微调、视觉复刻与布局/样式对齐 | [visual-parity.md](../skills/lee-mode/playbooks/visual-parity.md) |
| 行为不变的结构整理、去重、分层与债务收敛 | [refactoring.md](../skills/lee-mode/playbooks/refactoring.md) |
| 性能、内存、启动、并发等可量化优化 | [perf.md](../skills/lee-mode/playbooks/perf.md) |
| 线上紧急缺陷 | [hotfix.md](../skills/lee-mode/playbooks/hotfix.md) |
| 只读调研、根因未明排查、证据/文档核对 | [investigation.md](../skills/lee-mode/playbooks/investigation.md) |
| 明确授权后的多 Agent 协作与并行 | [multi-agent.md](../skills/lee-mode/playbooks/multi-agent.md) |
| 构建、发布、发布后核对、回滚 | [release.md](../skills/lee-mode/playbooks/release.md) |
| 文档与纯格式修改 | 无需独立 playbook：按受管块与本文件通用规则执行 |

## 原则

精选 12 条与 lee-ai-workflow 兼容或加强的原则（M1 的 10 条 + M2 新增 explain-the-number、outcome-oriented-execution），清单与适用时机见 [lee-mode · 原则](../skills/lee-mode/SKILL.md#原则按需读取)。引用原则时写明它改变了哪个具体选择。

## 询问边界

- 需求与设计源、现有契约或用户此前要求冲突，且新指令没有解决；存在影响结果的重大未决取舍。
- 未获授权的不可逆或破坏性动作：数据迁移/删除、格式不兼容、包名/签名/发布渠道、最低版本等。
- 缺设备、凭据或外部服务，必要验证无法完成且无替代；先完成不依赖它们的工作，说明受影响结论。
- 用户未提交改动与本任务同文件或同语义，无法安全合并。
- 新依赖、付费服务、构建发布链路变更未被任务范围与已有授权覆盖。
- 对外动作（发布/上线/推送/覆盖线上数据）尚未获明确授权。
- 发现安全/隐私问题（凭据泄漏、越权、数据泄露风险）：立即停并上报。

## 验证矩阵

| 改动类型 | 最低手段 | 最低证据 |
|---|---|---|
| 纯逻辑（算法/规则/解析/排序） | 单元测试 | 原始测试输出 |
| 数据/迁移/持久化 | 数据层/迁移测试 | 输出 + 前后校验 |
| 接口/网络/契约 | Mock/契约测试，必要时真实端点 | 输出 + 请求/响应样例 |
| 纯 UI 微调（无行为变化、未改测试文件） | 格式/静态检查 + 同批完成后最终一次画面核对；不跑行为测试 | 核对场景与观察；截图按需 |
| 页面布局/视觉组件 | 静态检查 + 受影响状态最终画面核对 | 观察记录；截图按需 |
| 交互/路由/状态/数据流 | 能覆盖变化的相关断言；视觉也变时补画面核对 | 原始断言输出 |
| 测试文件改动 | 运行对应有效用例，不能以纯 UI 微调为由跳过 | 原始测试输出 |
| 性能/并发 | 前后可量化指标对比 | 指标对比表 |
| 安全/权限 | 关键路径断言 + 人工核查 | 输出 + 说明 |
| 配置/构建/发布 | 构建成功 + 产物核对 | 构建日志 + 产物摘要 |
| 文档 | 链接/命令自查 | 自查记录 |

### V 标签

V0 未验证；V1 静态校验通过；V2 自动化断言通过；V3 画面/日志等实际观察核对；V4 真实环境核对；V5 发布后核对。保留 V0–V5 作兼容标签：它标识验证方式，不是质量排名，也不隐含包含其他编号；交付写实际手段、覆盖范围与未验证项。

### 停止、复用与重验

1. **集中修改后验证**：同批 UI 修改完成后核对最终画面；探索中只有具体疑点才追加核对。
2. **通过后停止**：每项验收标准有适合的证据、相关检查通过、临时状态已还原、无影响结论的后续改动即收尾；整理 Note、写回复、切换阶段不触发重跑。
3. **复用有边界**：记录受检范围、命令/场景、环境与结论；相关代码、依赖、配置、数据前提与环境未被后续改动影响时可引用。
4. **只重验受影响部分**：新改动影响结论、检查失败、环境变化或明确要求时补对应检查；清理调试状态后同样判断影响范围。
5. **截图按问题使用**：视觉疑点、溢出/对齐、前后差异比较或明确要求时截图；每张图回答具体问题。
6. **保留独立要求**：发布产物、签名、摘要与发布后核对按项目 Runbook；失败输出保留并标「不计通过」。不写不跑没有断言价值的冒烟测试，不用「没崩」「编译过」冒充行为正确。

### 高风险触发

数据库 schema 或持久化迁移；安全、鉴权、凭据或网络限制放宽（如明文 HTTP、备份权限）；一次跨越 3 个及以上业务模块的结构重构；正式发版前。命中即：

- **全量非设备回归**：运行适配表登记的全量非设备自动化测试；既有失败回跑基线确认并单列，不计通过，不跳过或删断言。
- **独立只读审查**：由不共享实现会话上下文的 Reviewer（第二个干净会话或人工）只读审查 diff 与契约；高风险下审查者应能按验收问题实际执行或复核证据，而不只读 diff；审查者不改代码，意见交回执行者。

## 记录与交付

- **单处文字记录**：有重要决定时，改动、取舍与验证结论集中在同一条 Note（Validation 小节写命令、结果、复跑命令与未验证范围）；证据目录只保存原始产物，README/report 只作索引并链接 Note。
- 无重要决定但有独立产物时写一份精简证据（[evidence-small.md](../templates/evidence-small.md)）；没有独立输出的小任务直接在回复写命令、结果与未验证范围；多环境、复杂迁移、发布或事故用 [evidence-full.md](../templates/evidence-full.md)。
- 失败记录保留并标「不计通过」；不静默改写历史证据。
- Note 模板：[note-proposed.md](../templates/note-proposed.md)、[note-implemented.md](../templates/note-implemented.md)、[note-rejected.md](../templates/note-rejected.md)、[note-archived.md](../templates/note-archived.md)。
- Note 生命周期、目录与状态一致性、归档与取代规则沿用 v1.7：`proposed → implemented → archived`，否决移入 `rejected/` 并写原因；归档保留 `Status: implemented` 加 `Archived: YYYY-MM-DD`；每篇必含 `## Alternatives considered`。

## 交付

```text
改动：<一句话>（主要文件）
验证：<实际手段、覆盖范围与结果；V 标签可选>；证据：<Note/输出链接>
未验证：<列表；无则写「无」>
需要你确认：<仅未决的不可逆/对外/取舍事项；无则省略>
提交/发布：<未提交 / commit hash / 版本+核对结果>
```

## v1.7 章节对照

| v1.7 位置 | v2 位置 |
|---|---|
| §0–§3 用法、角色、产物、状态机 | `AGENTS.md` 受管块 + [lee-mode](../skills/lee-mode/SKILL.md) 四步 |
| §4 G0 受理、§4.3 风险路径、§4.4 Stop & Ask | [lee-mode](../skills/lee-mode/SKILL.md) 优先顺序与选路；本文件[询问边界](#询问边界) |
| §5 G1/G2 方案记录与设计对齐 | [feature.md](../skills/lee-mode/playbooks/feature.md) 第 2–3 步；模板保留 |
| §6 G3 实现 | [feature.md](../skills/lee-mode/playbooks/feature.md) 第 4 步、[bug-fix.md](../skills/lee-mode/playbooks/bug-fix.md) 第 5 步 |
| §7 G4 静态校验、§8 G5 验证 | 各 playbook 的校验与验证步骤；[验证矩阵](#验证矩阵)与[停止、复用与重验](#停止复用与重验)保留在本文件 |
| §9 G6/G7 证据与归档 | [feature.md](../skills/lee-mode/playbooks/feature.md) 第 6 步、[bug-fix.md](../skills/lee-mode/playbooks/bug-fix.md) 第 7 步、本文件[记录与交付](#记录与交付) |
| §10 G8 提交、§11 G9 发布 | [release.md](../skills/lee-mode/playbooks/release.md)；提交规范见 `AGENTS.md` 与 [commit-message.txt](../templates/commit-message.txt) |
| §12 异常路径、§13 多 Agent | [hotfix.md](../skills/lee-mode/playbooks/hotfix.md)、[multi-agent.md](../skills/lee-mode/playbooks/multi-agent.md)（授权后）；复盘模板 [postmortem.md](../templates/postmortem.md) |
| §14 自动化与强制、§15 度量与审计、§16 维护 | 保留：`scripts/check-workflow.py`（新增 `check_skills`）、`scripts/check-arch.py`；审计与除草节奏沿用 v1.7 |
| §17 模板库 | [templates/README.md](../templates/README.md) 原样保留 |
| §18 硬规则、§19 DoD、§20 速查 | `AGENTS.md` 受管块 + 各 playbook 收尾步骤 |

## 自检与维护

- 结构自检：`python3 scripts/check-workflow.py --strict --commits 0`（现在同时校验 `skills/*/SKILL.md` 的 frontmatter 与 `skills/**/*.md` 的链接）。
- 架构门禁：`python3 scripts/check-arch.py --strict`（项目根目录有 `arch.config.json` 时）。
- 脚本回归：`python3 -m unittest discover -s scripts -p 'test_*.py' -v`。
- 安装与升级见 [distribution.md](distribution.md)：`python3 scripts/lee-workflow.py install|update <project> [--apply]`；升级步骤见 [从 v1.x 升级到 v2](migration-v1-v2.md)。
- 宿主适配见 [harness/README.md](harness/README.md)。

## 变更记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v1.5.0 | 2026-11-26 | 新增可选决策画布与仓库 marketplace |
| v1.6.0 | 2026-12-04 | 留痕规则并入手册，移除独立 Skill；默认记录统一到 docs |
| v1.7.0 | 2026-12-23 | 新增 `check-arch.py` 与配置模板；明确高风险全量回归与独立只读审查触发线；补反漂移与周期性除草 |
| v2.0.0 | 2026-12-28 | M1：改为「薄常驻内核 + 按需技能库」；新增 `skills/`（`lee-mode`、bug-fix/feature/release 3 个 playbook、10 条原则，改写自 pstack MIT）；本手册改为索引与 v1 章节对照；`check-workflow` 增加 `check_skills`；分发纳入 `skills/`；记录格式与安装/升级机制保持不变 |
| v2.1.0 | 2026-12-28 | M2：补齐 6 个 playbook（visual-parity、refactoring、perf、hotfix、investigation、multi-agent）与 2 条原则（explain-the-number、outcome-oriented-execution）；新增 `docs/harness/README.md` 与 `docs/migration-v1-v2.md`；安装器与 `check_skills` 行为不变 |
