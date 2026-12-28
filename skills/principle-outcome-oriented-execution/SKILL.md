---
name: principle-outcome-oriented-execution
description: 有计划的重构或迁移要有明确的阶段边界，向目标架构收敛，不保留无人调用的旧接口或临时兼容态。
disable-model-invocation: true
---

# Outcome-oriented execution（面向目标收敛）

何时使用：分阶段的重构、迁移、API 替换或架构收敛；准备「先留个兼容层以后再说」时。

- 先写清目标形态与阶段边界；每个阶段以可验证的状态收尾，再进入下一阶段。
- 向目标架构收敛：迁移调用方后删除旧 API，不保留无人调用的兼容层或过渡抽象；一次性重写优于长期双轨。
- 不把临时开关、演示数据或过渡命名带进主线；spike 隔离并在结束后删除或转成正式方案。
- 与 lee 规则的关系：跨 3+ 模块结构重构与架构职责变化属于高风险/重要决定，先写 `proposed` Note（含迁移与回滚）；目标未达成时如实写未完成范围，不宣称已收敛。

来源：改写自 pstack（MIT）的 principle-outcome-oriented-execution 与 principle-migrate-callers-then-delete-legacy-apis。
