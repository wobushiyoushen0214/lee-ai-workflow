---
name: principle-separate-before-serializing-shared-state
description: 多个并行执行者可能写同一文件、分支、键或对象时，先消除共享，再考虑串行化。
disable-model-invocation: true
---

# Separate before serializing shared state（先隔离再串行）

何时使用：多 Agent 或并行任务会触碰同一文件、分支、缓存键或可变对象；准备加锁排队时。

- 默认拆分目标而不是加锁：每个执行者有互斥的写作用域（文件、目录、分支、worktree）。
- 共享文件由 Lead 统一修改，或明确单一 owner；并行编辑同一文件必然互相覆盖。
- 真正的共享不变量才串行化，并写清不变量是什么。
- 与 lee 规则的关系：多 Agent 协作需要明确授权；主 Agent 定义写作用域、处理共享文件与最终检查与交付；并行仅在写作用域互斥时使用。

来源：改写自 pstack（MIT）的 principle-separate-before-serializing-shared-state。
