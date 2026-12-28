---
name: principle-build-the-lever
description: 任何非平凡工作，先造出能完成或证明它的工具（脚本、生成器、检查器），而不是手工做一次。
disable-model-invocation: true
---

# Build the lever（造工具）

何时使用：需要重复性操作、批量核对、可复跑证伪的非平凡工作；准备手工做第二遍时。

- 造出能完成或证明它的工具：脚本、codemod、生成器、核对器。工具本身是评审者可以重跑的证据。
- 一次性的目测、截图或手工对照，优先升级为可复跑的脚本输出。
- 检查项应能退出 0/1 并打印清晰结果，方便接入门禁与 CI。
- 与 lee 规则的关系：项目适配表中的验证命令、`scripts/` 下的自检与门禁、证据目录里的原始输出都是这个思路；新增工具仍按风险留痕并测试。

来源：改写自 pstack（MIT）的 principle-build-the-lever。
