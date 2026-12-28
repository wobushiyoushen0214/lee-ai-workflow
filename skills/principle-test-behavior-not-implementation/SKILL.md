---
name: principle-test-behavior-not-implementation
description: 写、改或保留测试时断言使用者可观察的行为，让测试在行为破坏时失败、只在内部实现变化时保持通过。
disable-model-invocation: true
---

# Test behavior, not implementation（测行为不测实现）

何时使用：新增或修改测试；评估一个测试是否值得保留。

- 断言调用方或用户能观察到的结果（输出、状态、界面、错误码、持久化数据），不断言私有方法调用次数或内部结构。
- 测试应在行为被破坏时失败，在只改内部实现时继续通过。
- 不写、不跑没有断言价值的冒烟测试；不用「没崩」「编译过」冒充行为正确。
- 保留失败记录并标「不计通过」；不改断言凑绿。
- 与 lee 规则的关系：验证矩阵要求行为变化有相关断言；测试文件改动必须运行对应用例，不能以纯 UI 微调为由跳过。

来源：改写自 pstack（MIT）的 principle-test-behavior-not-implementation。
