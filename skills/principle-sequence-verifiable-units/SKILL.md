---
name: principle-sequence-verifiable-units
description: 把多步工作拆成各自以检查收尾的小单元，验证一个再进入下一个，按能自证的顺序交付。
disable-model-invocation: true
---

# Sequence work into verifiable units（可验证的小单元）

何时使用：多步改动、批量替换、迁移、连续相似编辑；准备堆叠提交或分批交付时。

- 把工作拆成小单元，每个单元以一次可执行的检查收尾（测试、断言、命令输出、画面核对）。
- 验证通过再进入下一个；不要把检查都堆到最后一次做。
- 单元的顺序要能自证：前一个单元的产物是后一个的前提，或每个单元独立可回滚。
- 缺陷修复里先落失败复现再放修复，让历史本身证明问题被修掉（见 [bug-fix](../lee-mode/playbooks/bug-fix.md)）。
- 与 lee 规则的关系：同批 UI 修改集中完成后核对一次；有 Note 时最晚与实现同一次提交。

来源：改写自 pstack（MIT）的 principle-sequence-verifiable-units。
