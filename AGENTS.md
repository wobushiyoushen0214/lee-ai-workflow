# 项目协作约定

文档与注释默认使用中文；项目已有明确规范时沿用。

<!-- momofish-workflow:start -->
## AI 工作流

日常任务按 [执行手册](docs/ai-workflow.md) §4.3 的风险选择轻量或完整路径，文件数和任务规模不单独触发完整流程。项目实际命令以 [适配表](docs/workflow.md) 为准；初次接入先填写适配表，不能将模板占位符当作真实命令。

- 用户当前指令及会话中已有授权优先；普通实现选择在授权范围内自主推进。询问边界统一见手册 §4.4；重要决定先记方案，缺独立设计稿时按 §5.3 沿用现有规范，不因此再次确认。
- 重要决定按执行手册 §5.1 留痕：先写 proposed，完成后改 implemented，否决写 rejected；每篇必含 `## Alternatives considered`。规则已并入手册，无需独立留痕 Skill。
- 可选[决策画布](docs/distribution.md#决策画布可选)用于按需浏览和回顾历史取舍；用户要求打开时在右侧浏览器展示。日常任务不自动打开或发起分析，未安装时继续原有 Markdown 工作流。
- Note 默认路径：`docs/notes/{proposed,implemented,rejected,archived}/{feature,bug-fix,simplification,architecture,process,testing}/YYYY-MM-DD-<kebab-topic>.md`；已有项目以 `workflow.config.json` 的 `notes_dir` 为准。归档保留 `Status: implemented` 并加 `Archived: YYYY-MM-DD`。
- 仅格式、无歧义重命名、错别字标 `not applicable`；常规可逆修复没有重要取舍时不写独立 Note。行为、契约、数据流、路由、状态机或测试文件改动仍跑相关测试。
- 界面设计：Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining. 优先用布局、层级和控件表达含义，避免不必要的次级标签、重复标题与解释性文案；保留必要的操作名称、错误反馈和无障碍标签。
- 纯 UI 微调按适配表做格式/静态检查与同批修改完成后的最终一次画面核对，不跑行为测试；截图用于视觉疑点、差异比较或明确要求，额外状态按风险选择。
- 验证按验收问题选择手段；满足手册 §8.4 的停止条件就收尾。结果仍有效时复用；相关新改动、失败、环境变化或明确要求才定向重验。不写、不跑没有断言价值的冒烟测试，不用「没崩」或「编译过」冒充行为正确。
- 单处文字记录：重要决定与验证结论写在同一条 Note，docs 证据目录保存原始产物，README/report 只作索引并链接 Note；无重要决定时只写必要的精简证据或回复，不补 Note。记录受检范围、环境与复跑命令；失败保留并标不计通过，临时状态恢复后补受影响核对。
- 保护用户和其他任务的未提交改动；只提交本任务文件，提交、推送和发布按用户授权执行。
- 交付写：改动 / 实际验证方式、覆盖与证据 / 未验证 / 必要未决事项 / 提交或发布状态；信息可合并表达。V 编号只作方式标签，不要求最高编号。
- 基础自检：`python3 scripts/check-workflow.py --strict --commits 0`（保持零 WARN 硬门槛；查历史提交用 `--commits 20`）；若项目已配置 `arch.config.json`，改动源码边界/文件结构或 lint ignore 时同时跑 `python3 scripts/check-arch.py --strict`。
- 高风险与发版回归：涉及数据库 schema/数据迁移、安全/鉴权/网络放宽配置、跨 3+ 模块架构重构或发版前，运行项目适配表指定的全量非设备自动化测试，并另开干净上下文执行一次只读对抗审查（见手册 §8.5）。
- 修改自检或安装脚本后跑：`python3 -m unittest discover -s scripts -p 'test_*.py' -v`。
- 不安装、加载或执行 Trellis skill、`.trellis` 工作流、ccpanes skill 或 slash command（browse-sessions、dispatch-todos、fork-session、launch-task、parallel-run、plantocodex、spec、workspace、workspace-migrate）。
- 单 Agent 为默认；多 Agent 章节供明确授权的协作使用，不自动启动子 Agent。
- 上游为 [lee-ai-workflow](https://github.com/wobushiyoushen0214/lee-ai-workflow)。已接入项目收到“update 工作流”时按 [升级说明](docs/distribution.md)执行 `python3 scripts/lee-workflow.py update --apply`；保留项目适配、业务约定与记录，冲突先核对，不推送业务项目。留痕使用项目内规则，无需全局技能。
<!-- momofish-workflow:end -->
