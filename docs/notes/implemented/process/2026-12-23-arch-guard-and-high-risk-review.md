# Agent Note: 引入通用架构边界守门、高风险独立审查与反漂移规则（v1.7.0）

Status: implemented

## Problem

在大型多端项目长期使用 `lee-ai-workflow v1.6.0` 的实践中，暴露出三类通用工程化缺口：

1. **自动化门禁偏向文档，代码架构侧缺守门**：`scripts/check-workflow.py` 已把 Note、证据与链接卡得很严，但缺少配套的技术栈无关代码边界守门脚本，跨会话持续修改容易重新引入层间反向依赖、跨模块直连、超千行膨胀文件和随意添加 lint ignore。
2. **高风险变更与日常回归缺少升级触发线**：单 Agent 快速闭环与定向受影响测试对日常改动高效，但在数据库 schema 迁移、安全/鉴权/网络放宽配置、跨 3+ 模块架构重构或发版前，容易同时出现作者自审漏看跨改动风险与旧用例静默腐烂。
3. **入口文档与历史记录只增不剪**：入口文件（`AGENTS.md`）与适配表容易堆积过期日期流水账和写死版本号，已取代的 Note 与历史警告缺少周期性清理机制。

## Decision

将 `lee-ai-workflow` 升级到 **v1.7.0**，在不增加第三方依赖、不破坏项目适配与旧版回退的前提下落地以下通用增强：

- **通用架构与代码熵增自检器**（`scripts/check-arch.py`、`scripts/test_check_arch.py`、`templates/arch-guard.json`）：
  - 零外部依赖只读脚本，内置 `dart`、`ts`、`python`、`kotlin`、`go` 五类语言预设与自定义扩展名/路径别名。
  - 通过项目根目录可选的 `arch.config.json` 守住四类底线：零容忍硬禁止层间依赖（`hard_forbidden_layers`）、层间与跨业务模块存量债务棘轮（`ratchet_layer_edges` / `cross_module`，新增 FAIL、已消除 WARN）、单文件行数上限与排除表（`max_file_lines` / `oversized_files` / `size_excluded_files`）以及行号无关的 lint ignore 计数棘轮（`ignore_baseline`）。
  - 未显式传 `--config` 且默认 `arch.config.json` 不存在时优雅跳过并返回 0；支持 `--strict`、`--json` 与只读 `--dump-baseline`。
- **高风险回归与独立只读审查触发线**（`docs/ai-workflow.md` §1.2 / §4.3 / §8.5、`templates/AGENTS-entry.txt`、`AGENTS.md`、`docs/workflow.md`）：
  - 常规改动与纯 UI 微调继续走单 Agent 轻量路径；仅在命中数据/schema 迁移、安全/鉴权/网络放宽配置、跨 3+ 模块重构或发版前时，要求执行全量非设备自动化测试并由不共享实现上下文的 Reviewer 做一次只读对抗审查。
- **反漂移与周期性除草规则**（`docs/ai-workflow.md` §9.4 / §14 / §15.2、`docs/workflow.md`）：
  - 明确 `AGENTS.md` 只保留当前生效规则，发布版本以 `git tag` 与发布目录为单一事实来源；工作流严格模式保持零 WARN 常态；在 §15.2 增加里程碑除草清单（批量归档旧 Note、清理过期提案与大体积证据策略、收紧 `arch.config.json` 基线、修复腐烂用例）。
- **受管理分发与向后兼容**（`scripts/install-workflow.py`、`workflow-package.json`、`docs/distribution.md`、`README.md`）：
  - 将 `scripts/check-arch.py` 与 `scripts/test_check_arch.py` 纳入 `FIXED_FILES`，`templates/arch-guard.json` 随 `templates/` 分发；不自动写入项目专属 `arch.config.json`，且升级/回退均保留项目自有的 `arch.config.json`。
  - 对 `< 1.7.0` 显式回退跳过新增架构脚本，确保旧版源目录不包含新脚本时也能正常回退并安全清理未定制的新脚本。

## Alternatives considered

- **把 Dart/Flutter 专用检查逻辑直接并入上游包**：违背技术栈无关原则，无法复用到 Kotlin、TS/JS、Python 或 Go 项目；改为内置多语言预设 + 项目级 `arch.config.json` 配置驱动。
- **安装时为每个项目自动生成默认 `arch.config.json`**：不同项目源码根目录与分层差异大，猜测配置会带来误报；改为提供 `templates/arch-guard.json` 示例模板，并在无配置时优雅跳过。
- **把代码边界检查耦合进 `scripts/check-workflow.py`**：混淆文档结构检查与源码静态扫描的职责，并影响既有 CLI 参数与测试；拆分为独立只读脚本，互不干扰。
- **所有任务强制启用独立审阅与全量测试**：会显著拉长日常小修和纯 UI 微调的反馈周期；改为按明确的 4 类高风险特征触发。

## Validation

- **初跑失败记录（不计通过）**：首轮运行 `python3 -m unittest discover -s scripts -p 'test_*.py' -v`（72 项）时，`test_python_relative_imports_and_dump_baseline` 失败——原实现仅在 `from ..beta import helper` 的包目录存在 `__init__.py` 时才继续解析子模块，遗漏了 Python 3 PEP 420 命名空间包目录。已修复 `scripts/check-arch.py` 在包目录无 `__init__.py` 时继续解析子模块。
- **最终全量 Python 回归（V2）**：`python3 -m unittest discover -s scripts -p 'test_*.py' -v`，72/72 全部通过（含 6 项 `test_check_arch.py` 多语言与边界测试，以及 `test_v17_update_distributes_arch_guard_and_downgrade_cleans_unmodified_scripts` 升级/回退兼容测试）。
- **工作流与架构严格自检（V2）**：
  - `python3 scripts/check-workflow.py --strict --commits 0` → 退出码 0（`FAIL 0 · WARN 0`）。
  - `python3 scripts/check-arch.py --strict` → 退出码 0（上游仓库未配置 `arch.config.json`，按预期 `SKIP`）。
  - 实仓验证：使用临时 `arch.config.json` 对真实 11.1 万行 Dart 项目 `momofish-flutter` 运行 `scripts/check-arch.py --root /Users/lizhiwei/localProj/momofish-flutter --config <tmp> --strict` → 退出码 0（`FAIL 0 · WARN 0`，准确匹配全部 3+20+30+12+4 存量基线）。
- **入口一致性与工作区隔离**：校验 `AGENTS.md` 托管区块与 `templates/AGENTS-entry.txt` 逐字节一致；`git diff --check` 通过；仓库工作区既有未提交变更（`plugins/decision-canvas/dist/*` 与 `.agents/canvas/`）原样未触碰。
- **未验证**：未改动决策画布插件源码，未运行 `plugins/decision-canvas` 的 Node 测试；未在真实 TS/Kotlin/Go 大型仓库跑全仓扫描（仅由 `test_check_arch.py` 临时目录用例覆盖）。

## Consequences

- 已接入 `lee-ai-workflow` 的任何技术栈项目升级到 v1.7.0 后，即可零依赖获得文档门禁 + 可选架构边界/熵增门禁 + 高风险独立审查与除草规范。
- 若某下游项目此前本地自行放置了同名 `scripts/check-arch.py`（如 `momofish-flutter`），执行 `lee-workflow.py update` 时会触发冲突保护，需核对并将项目规则迁入根目录 `arch.config.json` 后再完成升级。
- 本次改动提交并推送至独立分支 `feat/v1.7.0-arch-guard-workflow`，不改动本地未推送的 `main` 与工作区既有未提交文件。
