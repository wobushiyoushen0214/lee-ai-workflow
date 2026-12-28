---
name: lee-mode
description: lee-ai-workflow v2 入口。按任务选择 playbook，并统一留痕、验证、证据、授权与交付的边界。开始任何改动前读取本文件。
disable-model-invocation: true
---

# lee-mode

本文件是 lee-ai-workflow v2 的按需入口。始终生效的硬底线在项目 `AGENTS.md` 受管块中；本文件和 `playbooks/` 展开具体步骤；`../principle-*/SKILL.md` 提供可引用的执行原则；章节索引与旧版映射见 [工作流索引](../../docs/ai-workflow.md)。

## 优先顺序

1. 用户当前指令与会话中已有授权。
2. 项目约定：`AGENTS.md` 受管块、[适配表](../../docs/workflow.md)、`workflow.config.json`。
3. 本入口、playbook 与原则。

pstack 来源的默认做法与本流程冲突时，一律按下列取值执行：不默认派子 Agent（需明确授权）；不默认提交、推送、发布；可逆工作自主推进，不可逆与对外动作先询问；视觉目标以项目适配表为准，不追求无使用影响的逐像素相同；自动化循环只在项目 Runbook 明确开启时使用，默认停在本地可验证单元。

## 四步

1. **受理（G0）**：读适配表、相关模块入口与 Note；`git status --short` 区分已有改动；写清目标、影响面、验收问题与验证手段（普通任务一两句即可）。
2. **选路（§4.3）**：低风险轻量执行；重要决定先写 `proposed` Note；高风险额外全量非设备回归与独立只读审查。跨文件或行数不单独升级流程。
3. **执行**：按下方路由打开 playbook 并按步执行；引用原则时写明它改变了哪个具体选择。
4. **交付**：按交付五项收尾（见下）；提交、推送、发布按授权。

## 路由

| 任务 | 打开 |
|---|---|
| 可复现的行为缺陷，沿既有契约修复 | [bug-fix](playbooks/bug-fix.md) |
| 新能力、产品规则、架构、契约、依赖或策略调整；任何需要留痕的重要决定 | [feature](playbooks/feature.md) |
| 纯 UI 微调、视觉复刻与布局/样式对齐（无行为变化） | [visual-parity](playbooks/visual-parity.md) |
| 行为不变的结构整理、去重、分层与存量债务收敛 | [refactoring](playbooks/refactoring.md) |
| 性能、内存、启动、并发等可量化优化 | [perf](playbooks/perf.md) |
| 线上紧急缺陷 | [hotfix](playbooks/hotfix.md) |
| 只读调研、根因未明的排查、证据或文档核对 | [investigation](playbooks/investigation.md) |
| 明确授权后的多 Agent 协作与并行 | [multi-agent](playbooks/multi-agent.md) |
| 构建、发布、发布后核对、回滚准备（需明确授权） | [release](playbooks/release.md) |

文档与纯格式修改按 `AGENTS.md` 受管块与 [工作流索引](../../docs/ai-workflow.md) 的通用规则执行，无需独立 playbook。这是 v2.1（M2）的完整路由集合；宿主差异见 [harness 适配](../../docs/harness/README.md)。

## 原则（按需读取）

只引用本次会话读过的原则文件；引用时写出它改变了哪个决定。

- [prove-it-works](../principle-prove-it-works/SKILL.md)：对真实产物验证，不认代理指标与「编译过」。
- [fix-root-causes](../principle-fix-root-causes/SKILL.md)：沿症状追到第一处出错点，先有运行时证据再修。
- [sequence-verifiable-units](../principle-sequence-verifiable-units/SKILL.md)：每个小单元以检查收尾，再进入下一个。
- [laziness-protocol](../principle-laziness-protocol/SKILL.md)：最小改动，偏向删除。
- [build-the-lever](../principle-build-the-lever/SKILL.md)：能用脚本或工具证明的就不手工做一次。
- [encode-lessons-in-structure](../principle-encode-lessons-in-structure/SKILL.md)：同一句话写第二遍就编码为检查。
- [separate-before-serializing-shared-state](../principle-separate-before-serializing-shared-state/SKILL.md)：并行前先消除共享写目标。
- [test-behavior-not-implementation](../principle-test-behavior-not-implementation/SKILL.md)：断言可观察行为。
- [model-the-domain](../principle-model-the-domain/SKILL.md)：先把领域形状放进类型、状态机或表。
- [boundary-discipline](../principle-boundary-discipline/SKILL.md)：边界处守卫，内部信任类型。
- [explain-the-number](../principle-explain-the-number/SKILL.md)：先弄清一个数字由什么限制，再相信、汇报或依据它。
- [outcome-oriented-execution](../principle-outcome-oriented-execution/SKILL.md)：重构与迁移向目标形态收敛，不留过渡兼容层。

## 交付回复

```text
改动：<一句话>（主要文件）
验证：<实际手段、覆盖范围与结果>；证据：<Note/输出链接>
未验证：<列表；无则写「无」>
需要你确认：<仅未决的不可逆/对外/取舍事项；无则省略>
提交/发布：<未提交 / commit hash / 版本+核对结果>
```
