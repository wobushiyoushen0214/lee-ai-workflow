# Multi-agent（获授权的多 Agent 协作）

适用：用户或项目约定**明确授权**的多 Agent / 多人协作。未获授权时保持单 Agent 闭环，不自动启动子 Agent；本 playbook 的默认做法来自 pstack 的并行思想，但授权边界以 `AGENTS.md` 受管块为准。

原则：[separate-before-serializing-shared-state](../../principle-separate-before-serializing-shared-state/SKILL.md)、[sequence-verifiable-units](../../principle-sequence-verifiable-units/SKILL.md)、[prove-it-works](../../principle-prove-it-works/SKILL.md)。

1. **授权与任务板（G0）**：写明授权范围、任务清单、每项的写作用域（文件/目录/分支/worktree）、共享文件 owner、依赖关系与验收标准；超出授权范围的工作不启动。
2. **角色**：
   - **Lead**：拆任务、定写作用域与依赖、统一修改共享文件、最终检查与汇总、对发起人交付。
   - **Worker**：在自身写作用域内实现、验证并留证据，不越界改文件；交付格式与 [交付五项](../../../docs/ai-workflow.md#交付) 一致。
   - **Reviewer**：只读评审（方案/实现/证据），给可执行意见（指到文件、章节或行为），不直接改代码；需要改时交回执行者并重新验证。
3. **写作用域互斥**：并行前先消除共享写目标（独立 worktree/分支或目录）；重叠则拆任务或串行；共享文件由 Lead 统一修改；不回滚或覆盖他人改动，不擅自 stash 用户工作区。
4. **执行与验证（G3–G5）**：每个 Worker 按对应任务 playbook 执行并自验；每个任务以检查收尾，不把检查堆到最后；Lead 在每个任务完成后抽查 diff、跨任务冲突、证据链接与 DoD，不替 Worker 自证。
5. **独立审查**：命中[高风险触发线](../../../docs/ai-workflow.md#高风险触发)或多人修改同一子系统时，安排不共享实现上下文的 Reviewer 只读审查；高风险下审查者应能按验收问题实际执行或复核证据，而不只读 diff。审查意见由执行者修复，修复后补受影响验证。
6. **交接与收尾**：会话中断、换人或换 Agent 时使用 [交接模板](../../../templates/handoff.txt)（状态、已完成、未完成、关键文件、证据、验证情况、风险、下一步）；全部完成后由 Lead 汇总证据、更新任务状态并按交付五项统一回复；提交、推送与发布按授权。

与 pstack 默认的差别：不自动派子 Agent，不默认并行开工，不按固定模型 slug 路由；是否使用子 Agent、允许几个、写作用域如何划分，由用户授权与项目适配表决定。
