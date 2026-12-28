---
name: principle-model-the-domain
description: 写有状态逻辑、分支很多或重复同一种形状假设时，把领域规则放进类型、状态机、表或注册表，而不是散落的条件判断。
disable-model-invocation: true
---

# Model the domain（领域建模）

何时使用：写有状态逻辑；代码分支很多；同一种形状假设在多处重复；设计新能力的核心结构时。

- 先定核心类型、数据形态与所有权，再加逻辑。
- 用结构承载规则：状态机、带类型的模型、表或注册表、reducer、边界。
- 让非法状态在类型上不可表示；重复的形状假设收敛为一个类型或解析入口。
- 与 lee 规则的关系：重要决定先写 proposed Note，写清数据/接口契约、兼容策略与回滚；架构职责变化属于重要决定；可用 [check-arch.py](../../scripts/check-arch.py) 守住层间边界。

来源：改写自 pstack（MIT）的 principle-model-the-domain 与 principle-type-system-discipline。
