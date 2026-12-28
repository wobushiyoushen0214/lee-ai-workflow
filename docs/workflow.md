# 项目工作流适配表

本文件绑定项目实际命令；通用规则见 [工作流索引](ai-workflow.md) 与按需入口 `skills/lee-mode/SKILL.md`，AI 入口见 [AGENTS.md](../AGENTS.md)。这是待填写的项目模板，示例不是已验证的项目事实。

| 项目项 | 实际取值（初次试用填写） |
|---|---|
| 项目名称与技术栈 | 待填写 |
| 模块地图/架构入口 | 待填写；先查项目现有 README |
| 设计源与版本 | 待填写；无界面项目写不适用 |
| 静态检查命令与前置 | 待填写 |
| 纯 UI 微调的检查与最终画面核对 | 待填写；同批修改完成后一次核对，截图按索引的停止、复用与重验规则触发 |
| 单元/数据/契约/端到端测试命令 | 待填写；写清如何只跑受影响用例，以及高风险/发版前的全量非设备测试命令 |
| 架构与熵增门禁 | 可选：将 [模板](../templates/arch-guard.json) 复制为根目录 `arch.config.json` 后执行 `python3 scripts/check-arch.py --strict`；未配置时自动跳过 |
| 高风险与发版回归 | 命中索引中的高风险触发（数据/schema 迁移、安全/网络配置、跨 3+ 模块重构、发版前）时跑全量非设备单测并做独立只读审查 |
| 真实设备/环境与隔离方式 | 待填写；测试不读取正式用户数据 |
| 证据复用与强制重验条件 | 默认按索引的停止、复用与重验规则；仅补本项目特殊要求，不默认扩大回归 |
| 上游升级 | `python3 scripts/lee-workflow.py update --apply`；保留本适配表、项目配置与 `arch.config.json`，冲突先核对 |
| 版本/构建/发布命令 | 待填写；试用不发布时写不适用（线上版本以 `git tag` 与发布记录目录为单一事实来源，不在本表手工维护逐版流水账） |
| 发布渠道、产物核对与回滚 | 待填写 |
| CI/提交策略 | 待填写；默认不自动提交、推送、发布 |
| 项目约定和规则冲突的取舍 | 待填写；用户当前要求及已有授权优先 |

固定目录在 [workflow.config.json](../workflow.config.json) 中配置：默认 Note 为 `docs/notes/`，原始证据为 `docs/ux-evidence/`，发布记录为 `docs/releases/`。重要决定及验证结论写在同一条 Note，证据入口只索引原始产物；无重要决定时写必要的精简证据或回复，不补 Note。变更路径后同步本表、AGENTS 和相关模板链接；不要只改 JSON。

## 技术栈示例

- Android Kotlin：静态编译可用 `./gradlew :app:compileDebugKotlin`；JVM 定向测试可用 `./gradlew :app:testDebugUnitTest --tests <完整类名>`。设备命令必须按本项目包名、测试宿主和已安装测试包填写。
- Flutter：纯 UI 间距、字号、颜色、文案、对齐微调只跑 `fvm dart format <改动文件>` 与 `fvm flutter analyze --no-pub`；同批修改完成后热更新到模拟器，核对最终画面一次。视觉疑点、差异比较或明确要求时才截图/量像素；涉及行为、契约、数据流、路由、状态机或测试文件时跑相关 `fvm flutter test <测试文件>`，不能用截图替代断言。
- Web/其他：采用项目现有类型检查、lint、单元/集成/端到端工具；不为接入流程新增框架依赖。

## 一轮工作

定向读约定与影响面 → 按索引与入口技能的选路规则简述目标/验证 → 重要决定先写 proposed → 已有授权内实现 → 按适配表做相关检查，满足停止条件就收尾 → 按精简记录规则留证 → 有 Note 时改 implemented 并修链接 → 适用自检与简短交付。

风险、询问、验证和证据的边界统一采用工作流索引与受管块。文件数不决定流程重量，V 编号只作方法标签；本表仅填写项目实际命令与明确的特殊要求。

上游来源与安装基线见 `.agents/workflow/installation.json`；它是安装器状态，决策正文统一在 docs。已接入后可直接要求 AI “update 工作流”。操作与旧版目录迁移见[安装与升级](distribution.md)。硬底线集中在 `AGENTS.md` 受管块，按需步骤在 `skills/`，留痕规则集中在 [工作流索引](ai-workflow.md)。

## 自检与发布记录

`python3 scripts/check-workflow.py --strict --commits 0` 检查全量结构及本地链接（建议保持零 WARN 常态）。`--commits 0` 明确不读 Git；有历史且需要检查时用 `--commits 20`。项目在根目录配置 `arch.config.json` 后，可并行执行 `python3 scripts/check-arch.py --strict` 守住层间边界、跨模块耦合、超长文件与 lint ignore 棘轮（可用 `--dump-baseline` 初始化基线）。两项脚本均只读，不运行项目构建、设备操作、网络请求或发布。

空项目允许没有发布记录。开始写版本记录后，默认每版用 `<版本>.md`、`<版本>-build.txt`、`<版本>-package.json`、`<版本>-online.json`。package 是本地产物核对，online 是发布后核对；它们可适用于安装包、网站部署或其他产物，字段见 [发布模板](../templates/release.md)。仅本地试用不造发布记录。不同项目可修改 `release_required` / `release_optional`。

## 已知边界

模板未填写时不能宣称项目构建或测试通过。自检不能验证 Markdown 锚点、截图内容、断言质量或产物摘要；原版 Android 项目和工具仅保存在 [来源参考](../reference/README.md)，不会自动安装到试用项目。
