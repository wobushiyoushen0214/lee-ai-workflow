---
name: principle-boundary-discipline
description: 在系统边界处校验外部输入并处理错误；内部信任已解析的类型，保持业务逻辑纯粹。
disable-model-invocation: true
---

# Boundary discipline（边界纪律）

何时使用：接外部输入、错误处理、框架适配，或准备在内部到处重复校验时。

- 在边界处解析并校验：外部数据先变成受信任类型，再进入业务逻辑。
- 内部信任已解析的类型，不层层重复校验同一字段。
- 业务逻辑保持纯粹，把 I/O、框架与 UI 适配推到边界。
- 与 lee 规则的关系：复制依据是 Android 当前源码、设计令牌与可追溯截图，不用通用默认样式替代已确认的视觉与交互；架构硬分层规则零容忍，由 [check-arch.py](../../scripts/check-arch.py) 与 `arch.config.json` 执行。

来源：改写自 pstack（MIT）的 principle-boundary-discipline。
