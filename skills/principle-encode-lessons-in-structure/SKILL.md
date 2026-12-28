---
name: principle-encode-lessons-in-structure
description: 发现自己在写第二遍同一句指令时，把它编码为 lint、元数据、运行时检查或脚本，而不是继续加文字。
disable-model-invocation: true
---

# Encode lessons in structure（把教训编码为结构）

何时使用：同类问题反复出现；准备在文档里再补一条规则时。

- 同一句话写第二遍，就把它编码为结构：lint、配置开关、元数据标记、运行时检查、自检脚本。
- 优先选择能在提交前自动失败的位置（检查脚本、门禁、测试断言），而不是依赖记忆。
- 规则文字用于解释原因和边界，不承担执法；执法交给可执行的检查。
- 与 lee 规则的关系：`scripts/check-workflow.py`、`scripts/check-arch.py` 是这套做法；工作流自身维护也要求「反复出现的问题改流程或加检查项」。

来源：改写自 pstack（MIT）的 principle-encode-lessons-in-structure。
