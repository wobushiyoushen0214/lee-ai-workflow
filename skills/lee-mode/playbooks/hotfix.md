# Hotfix（线上紧急缺陷）

适用：已发布版本出现严重问题，需要最短路径修复并发布。允许缩短方案与评审，**不可省**：复现、根因、定向验证、证据、发布记录、复盘。

原则：[fix-root-causes](../../principle-fix-root-causes/SKILL.md)、[prove-it-works](../../principle-prove-it-works/SKILL.md)、[encode-lessons-in-structure](../../principle-encode-lessons-in-structure/SKILL.md)。

1. **受理与止损（G0）**：确认线上现象、影响范围与已知良好版本；需要先回滚时按项目 Runbook 回滚（见 [release](release.md) 第 8 步）；对外动作（发布/回滚上线）必须在明确授权范围内。
2. **复现与根因**：在匹配的版本/环境复现并保留失败证据；定位第一处出错点（[fix-root-causes](../../principle-fix-root-causes/SKILL.md)），没有运行时证据不改代码；时间紧急也先写明复现与根因结论。
3. **最小修复（G3）**：单独分支或版本号，不夹带其他改动；最小 diff；不改断言凑绿；临时诊断按临时代码纪律结束后移除。
4. **校验与验证（G4/G5）**：格式/静态检查 + 针对根因与回归路径的断言，贴原始输出；受影响行为与发布产物核对不省。命中高风险触发线时仍做全量非设备回归；条件实在不允许时，明确写出跑了什么、没跑什么、风险由谁承担，失败记录标「不计通过」。
5. **发布（G9）**：按 [release](release.md) 简化执行：版本构建、产物本地核对、授权范围内的发布、发布后核对（V5）、标签指向构建提交不移动、写明回滚方式。
6. **记录与复盘**：写发布记录并注明「hotfix」；关闭后补复盘（模板 [postmortem.md](../../../templates/postmortem.md)）：时间线、影响、根因、处置与恢复、为什么没提前发现、改进项（负责人）。把教训编码为检查、测试或规则（[encode-lessons-in-structure](../../principle-encode-lessons-in-structure/SKILL.md)），不追责个人，追流程缺口。
