---
name: principle-laziness-protocol
description: 重构、估 diff 或想加抽象/分层/信号传递时，偏向删除和解决问题的最小改动。
disable-model-invocation: true
---

# Laziness protocol（最小改动）

何时使用：重构、权衡 diff 大小，或想引入新抽象、新层、新配置、新依赖时。

- 先问：删掉什么能解决问题？能不能不加新层、不加新配置、不复用更多代码？
- 只改达成目标必需的文件；发现的其他问题记录下来，不静默顺手修。
- 优先复用现有契约、接口、组件与配置，不另起一套。
- 不为「以后可能用」预留抽象；一次性包装层、单调用方的转发都是负担。
- 与 lee 规则的关系：最小改动与范围不漂移（见 [feature](../lee-mode/playbooks/feature.md)、[bug-fix](../lee-mode/playbooks/bug-fix.md)）；但不要用它来做跳过验证或跳过留痕的理由。

来源：改写自 pstack（MIT）的 principle-laziness-protocol。
