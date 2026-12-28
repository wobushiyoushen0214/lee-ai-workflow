# Refactoring（行为不变的结构调整）

适用：不改变外部行为的整理与收敛——提取/内联、去重、拆分超长文件、收敛跨模块依赖、清理死代码与存量债务。需要改变外部行为、契约或架构职责时改走 [feature](feature.md)。

原则：[laziness-protocol](../../principle-laziness-protocol/SKILL.md)、[sequence-verifiable-units](../../principle-sequence-verifiable-units/SKILL.md)、[model-the-domain](../../principle-model-the-domain/SKILL.md)、[outcome-oriented-execution](../../principle-outcome-oriented-execution/SKILL.md)、[encode-lessons-in-structure](../../principle-encode-lessons-in-structure/SKILL.md)。

1. **受理（G0）**：写清重构动机（消除什么复杂度/债务）与「行为不变」的验证方式（既有测试、特征测试、前后对照脚本）；`git status --short` 保护已有改动。
2. **风险判断**：只动局部结构、可逐步回滚 → 轻量路径；一次跨越 3+ 个业务模块的结构重构、架构职责变化或数据契约变化 → 命中高风险 / 重要决定，先按 [feature](feature.md) 写 `proposed` Note 并准备全量非设备回归与独立只读审查。
3. **基线**：先跑相关测试与静态检查确认起点状态，记录基线失败（既有失败不混入重构结论）；缺测试时先补最小行为特征测试。
4. **实施（G3）**：拆成各自以检查收尾的小步，每步可独立回滚，验证一步再进下一步；只改结构不改行为，发现缺陷另记不顺手修；迁移先改调用方再删旧 API，不保留无人调用的兼容层；删除优先于新增抽象。
5. **架构门禁**：改动目录结构、跨模块导入、千行文件或 lint ignore 时执行 `python3 scripts/check-arch.py --strict`（项目配置了 `arch.config.json` 时）。硬分层规则零容忍；存量债务只减不增，未登记的新增依赖/超长文件/忽略项先收敛或按重要决定处理，不擅自放宽 `arch.config.json`。
6. **验证（G4/G5）**：按适配表运行相关断言与静态检查；行为不变的结论要靠前后结果一致来证明，不把「结构更好」当验证；纯移动代码可用测试通过数与输出对照作为证据。
7. **记录与交付（G6/G7）**：有架构决定（分层调整、边界变化）时 Note 转 `implemented`；纯小步整理不补 Note。按 [交付五项](../../../docs/ai-workflow.md#交付) 回复，提交与推送按授权。
