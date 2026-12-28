---
name: principle-fix-root-causes
description: 调试时把每个症状追到系统第一处出错点并在那里修复；先有运行时证据再改代码，假设被推翻就回滚它引发的改动。
disable-model-invocation: true
---

# Fix root causes（修复根因）

何时使用：定位缺陷；准备加入防御性代码或回退时。

- 沿症状追到系统第一处出错的位置并在那里修。防御性代码只有在它处理的状态合法时才算修复。
- 先拿运行时证据确认机制，再改代码；「可能有帮助」的防御不是修复，不落地。假设被证据推翻时，回滚由它引发的改动。
- 同一问题连续多次修补仍复发，说明共用的前提错了：写下前提并直接检验它，而不是再写一个基于同一前提的补丁。
- 与 lee 规则的关系：缺陷先复现再修；同一问题连续 3 次修不好就停下重选方案（见 [bug-fix](../lee-mode/playbooks/bug-fix.md)）。

来源：改写自 pstack（MIT）的 principle-fix-root-causes 与 principle-attack-the-premise。
