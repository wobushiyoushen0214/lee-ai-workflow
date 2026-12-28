# Feature / 重要决定

适用：新增能力；调整产品规则、架构职责、数据/接口/存储契约、权限、路由/状态机约束、依赖或构建/测试/发布策略；以及任何值得长期追溯的取舍。

原则：[model-the-domain](../../principle-model-the-domain/SKILL.md)、[boundary-discipline](../../principle-boundary-discipline/SKILL.md)、[sequence-verifiable-units](../../principle-sequence-verifiable-units/SKILL.md)、[prove-it-works](../../principle-prove-it-works/SKILL.md)、[laziness-protocol](../../principle-laziness-protocol/SKILL.md)。

1. **受理（G0）**：读约定、适配表、相关 Note 与模块入口；明确目标、范围外、验收问题与验证手段；`git status --short` 保护已有改动。
2. **方案（G1）**：重要决定先写 `proposed` Note（模板 [note-proposed.md](../../../templates/note-proposed.md)，路径 `docs/notes/proposed/<分类>/YYYY-MM-DD-<kebab-topic>.md`）；写清 Problem、Proposal、Alternatives considered、Acceptance criteria、Risks。`Alternatives considered` 写真实考虑过的备选与未选理由，不凑数量。存在多种合理形态时，先用隔离原型或竞争方案拿证据再选，不把原型代码留进主线。已有授权覆盖本任务时继续，不因写方案再次确认。
3. **设计对齐（G2）**：有设计源（设计稿、规范、接口文档、数据字典）先对齐并记录版本/编号；缺失时沿用现有规范与组件并简述假设，只有影响产品行为或重要视觉取舍的歧义才停下询问。界面按「避免不必要的次级标签与解释性文案，让布局表达含义」执行。
4. **实现（G3）**：把工作拆成各自以检查收尾的小单元，验证一个再进入下一个；先定核心类型、数据形态与状态机，再加逻辑，用类型、状态机、表或注册表承载领域规则，而不是散落的条件分支；边界处做校验，内部信任类型。迁移先改调用方再删旧 API，不保留无人调用的兼容层。遵守临时代码纪律与最小改动。
5. **校验与验证（G4/G5）**：按 [验证矩阵](../../../docs/ai-workflow.md#验证矩阵) 选最低成本手段，视觉目标以适配表为准。命中[高风险触发线](../../../docs/ai-workflow.md#高风险触发) → 全量非设备回归 + 独立干净上下文只读对抗审查；审查者按验收问题实际执行或复核证据，不只读 diff，也不直接改代码。
6. **留痕收口（G6/G7）**：Note 转 `implemented`（模板 [note-implemented.md](../../../templates/note-implemented.md)），写实际验证方式、结果、复跑命令与未验证范围；最晚与实现同一次提交；被否决的提案移入 `rejected/` 并写原因。同步实际变化的文档与链接。
7. **交付与提交（G8）**：按 [交付五项](../../../docs/ai-workflow.md#交付) 回复；提交规范见 `AGENTS.md` 与 [commit-message.txt](../../../templates/commit-message.txt)，只暂存本任务文件，提交与推送按授权；发布进入 [release](release.md)。
