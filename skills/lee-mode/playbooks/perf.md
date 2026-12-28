# Perf（性能与并发）

适用：启动、渲染、内存、吞吐、延迟、耗电、并发正确性等可量化优化。没有可量化指标或测量条件的「感觉更快」不算性能任务。

原则：[explain-the-number](../../principle-explain-the-number/SKILL.md)、[sequence-verifiable-units](../../principle-sequence-verifiable-units/SKILL.md)、[prove-it-works](../../principle-prove-it-works/SKILL.md)、[laziness-protocol](../../principle-laziness-protocol/SKILL.md)。

1. **受理（G0）**：先定义可量化指标、测量方法（工具、环境、样本、运行次数）与目标/停止条件；记录基线数据与原始输出；涉及数据/接口契约或跨 3+ 模块时按 [feature](feature.md) 与高风险路径处理。
2. **定位瓶颈**：用 profiling、trace、日志或对照实验找到真正的限制因素，而不是凭直觉改代码。对每个测得的数字先问：它测的是你以为的工作吗？噪声有多大（多次运行、对照样本）？见 [explain-the-number](../../principle-explain-the-number/SKILL.md)。
3. **一次一个假设**：每次只改一个变量并测前后指标；被证据支持的改进才保留，没有帮助或只增加复杂度的改动回滚，不保留「可能有帮助」的代码。每步记下迭代结果，可形成基线—改动—指标的对照表。
4. **正确性**：性能改动不得破坏行为；相关功能断言必须运行；并发改动先消除共享可变状态，再考虑串行化，并核对幂等性与失败重试路径。
5. **校验与验证（G4/G5）**：静态检查 + 相关测试 + 指标对比表（写明环境、方法、原始输出与复跑命令）；跨平台/跨设备只声明实际测过的范围。
6. **记录与交付（G6/G7）**：有算法、架构或契约取舍的重要决定写 Note（并在 Validation 记录前后指标与复跑命令）；无重要决定在回复或精简证据中记指标。交付写数字、测量条件、未验证范围与提交状态；不为凑数字编造或挑选样本。

与 pstack `hillclimb` 的差别：保留「一个假设一改、以测量决定去留」的节奏，但默认停在本地可验证单元，不自动进入 PR 栈合并或持续循环（是否开启自动循环由项目 Runbook 决定）。
