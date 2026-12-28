# 宿主（harness）适配

lee-ai-workflow v2 的规则不绑定具体宿主：硬底线在 `AGENTS.md` 受管块，技能在项目根 `skills/`，步骤文档全部是普通 Markdown。本文件说明让入口在不同 AI 编码宿主中被读到的通用做法；宿主能力以本机版本为准，遇到差异时以「直接读取文件」为兜底。

## 通用三件事

1. **入口**：宿主自动加载 `AGENTS.md`（或 `CLAUDE.md` 等约定文件）时无需额外动作；若宿主只读某个自有入口文件，在项目里加一行导入或提示——例如 Claude Code 可在 `CLAUDE.md` 写 `@AGENTS.md`，或在新会话首条消息写明「先读 AGENTS.md 与 skills/lee-mode/SKILL.md」。这类项目文件不属于受管理文件，升级不会覆盖。
2. **技能触发**：受管块已要求「开始改动前先读 `skills/lee-mode/SKILL.md`」，因此即使宿主不扫描 `skills/`，直接读文件也能工作。若宿主支持斜杠命令并扫描技能目录，可把 `skills/` 下的技能目录链接或复制到宿主约定目录（如 `.claude/skills/`、`.cursor/skills/`、`.agents/skills/`，以宿主文档为准），即可用 `/lee-mode` 触发。复制与软链接属于项目自定义，不纳入安装基线。
3. **工具映射**：本包不写死任何模型名或宿主专属工具名。子 Agent 仅在 [multi-agent](../../skills/lee-mode/playbooks/multi-agent.md) 获授权后使用；设备、构建、截图命令一律来自项目 [适配表](../workflow.md)。

## 常见宿主对照

| 宿主 | 入口文件 | 不注册技能时的兜底 | 备注 |
|---|---|---|---|
| Claude Code | 读 `CLAUDE.md`；项目只有 `AGENTS.md` 时可用 `@AGENTS.md` 导入或首条消息提示 | 直接读 `skills/lee-mode/SKILL.md` | 若把技能目录链接到 `.claude/skills/`，可用 `/lee-mode`；`disable-model-invocation: true` 表示技能凭斜杠命令或显式读取触发，不被自动调用 |
| Cursor | 项目根 `AGENTS.md`（版本支持时自动读取） | 直接读 `skills/lee-mode/SKILL.md` | 同类规则也可放 `.cursor/rules/`；本包不要求固定模型 slug |
| Codex | 读 `AGENTS.md` | 直接读 `skills/lee-mode/SKILL.md` | 技能说明同为普通 Markdown，无需插件 |
| 其他宿主 | 先确认是否加载 AGENTS.md 类文件，否则会话首条消息提示 | 直接读 `skills/lee-mode/SKILL.md` | 不要求插件、Node 或额外依赖 |

## 说明

- 表中「读某文件」是常见行为，具体版本差异以各宿主文档与本机实测为准；本包尚未在所有宿主上逐一实测。
- 斜杠命令、插件市场与决策画布（可选）都不是工作流的运行前提；没有它们时 Markdown 流程完整可用。
- 提交、推送、发布等授权规则与宿主无关。宿主自带的自动提交、自动建 PR、自动循环，在未获项目 Runbook 明确开启时一律不启用。

相关：[工作流索引](../ai-workflow.md)、[从 v1.x 升级到 v2](../migration-v1-v2.md)。
