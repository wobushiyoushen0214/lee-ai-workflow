# 项目协作约定

文档与注释默认使用中文；项目已有明确规范时沿用。

<!-- momofish-workflow:start -->
## AI 工作流（lee-ai-workflow v2）

本工作流分两层：本块是始终生效的硬底线，具体步骤在按需加载的 `skills/`。开始改动前先读 [入口技能](skills/lee-mode/SKILL.md)，按任务选 playbook；规则索引与 v1 章节对照见 [工作流索引](docs/ai-workflow.md)。项目实际命令以 [适配表](docs/workflow.md) 为准；初次接入先填写适配表，不能把模板占位符当真实命令。

- **优先级**：用户当前指令与会话已有授权 > 本块与项目约定（AGENTS.md、适配表、`workflow.config.json`）> 技能与原则。技能中来自 pstack 的默认做法若与本块或适配表冲突（提交权、询问边界、单 Agent 默认、视觉目标、自动循环），以本块为准。
- **按风险选路径**：低风险机械或纯视觉改动轻量执行；重要决定（产品规则、架构职责、数据/接口/存储契约、权限、路由/状态机约束、依赖或构建/测试/发布策略）先写 proposed 再实现；高风险（数据库 schema/不兼容迁移、不可逆数据操作、安全/鉴权/网络放宽、跨 3+ 模块重构、签名/渠道变更、发版）额外全量非设备回归 + 独立只读审查。文件数和任务规模不单独触发完整流程。
- **询问边界**：可逆工作自主推进，不因写了方案或缺独立设计稿再次确认；只在需求与现有契约冲突、不可逆或破坏性动作、未授权对外动作（发布/上线/推送）、缺设备凭据且无替代、新依赖或付费服务、安全隐私问题时停下询问。
- **决定留痕**：重要决定写 Note，路径 `docs/notes/{proposed,implemented,rejected,archived}/{feature,bug-fix,simplification,architecture,process,testing}/YYYY-MM-DD-<kebab-topic>.md`（已有项目以 `workflow.config.json` 的 `notes_dir` 为准）。先 proposed，落地后改 implemented，否决写 rejected；每篇必含 `## Alternatives considered`；归档保留 `Status: implemented` 并加 `Archived: YYYY-MM-DD`。仅格式、无歧义重命名、错别字标 `not applicable`；常规可逆修复没有重要取舍时不写 Note。
- **验证**：按验收问题选最低手段（验证矩阵见 [工作流索引](docs/ai-workflow.md#验证矩阵)），V0–V5 只是方式标签。纯 UI 微调（间距/字号/颜色/文案/对齐，无行为变化且未改测试文件）只做格式与静态检查和同批完成后的最终一次画面核对，不跑行为测试；涉及行为、契约、数据流、路由、状态机或测试文件必须跑相关断言。满足停止条件就收尾，结果仍有效时复用，只重验受影响部分。不用「没崩」「编译过」冒充行为正确，不写没有断言价值的冒烟测试。
- **记录单处**：决定与验证结论写在同一条 Note；原始产物放证据目录（默认 `docs/ux-evidence/<日期>-<主题>/`），README/report 只作索引并链接 Note；失败保留并标不计通过；不静默改写历史证据。
- **交付**：改动 / 实际验证方式、覆盖与证据 / 未验证 / 必要未决事项 / 提交或发布状态，可合并表达。
- **授权与提交**：保护用户和其他任务的未提交改动；只暂存本任务文件；无授权默认不提交、不推送、不发布；对外动作需明确授权。界面设计避免不必要的次级标签和解释性文案，让布局表达含义。
- **单 Agent 默认**：多 Agent 仅在明确授权后使用，不自动启动子 Agent。不安装、加载或执行 Trellis skill、`.trellis` 工作流、ccpanes skill 或 slash command。
- **自检**：`python3 scripts/check-workflow.py --strict --commits 0`（保持零 WARN 常态）；改动源码边界/文件结构或 lint ignore 时跑 `python3 scripts/check-arch.py --strict`；修改自检或安装脚本后跑 `python3 -m unittest discover -s scripts -p 'test_*.py' -v`。
- **升级与可选组件**：上游为 [lee-ai-workflow](https://github.com/wobushiyoushen0214/lee-ai-workflow)。收到“update 工作流”时按 [升级说明](docs/distribution.md)执行 `python3 scripts/lee-workflow.py update --apply`；保留项目适配、业务约定与记录，冲突先核对，不推送业务项目。[决策画布](docs/distribution.md#决策画布可选)按需打开，日常任务不自动打开。
<!-- momofish-workflow:end -->
