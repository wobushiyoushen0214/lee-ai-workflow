# skills/

lee-ai-workflow v2 的按需技能库，采用 Agent Skills 目录格式（`<name>/SKILL.md`，YAML frontmatter + Markdown 正文）。

- `lee-mode/`：入口技能；`playbooks/` 放任务步骤，v2.1（M2）含 9 个：`bug-fix`、`feature`、`visual-parity`、`refactoring`、`perf`、`hotfix`、`investigation`、`multi-agent`、`release`。
- `principle-*/`：12 条执行原则，只在本次引用时读取对应文件。

## 与宿主的关系

- 支持斜杠命令的宿主（如 Claude Code、Cursor）可用 `/lee-mode` 触发入口技能；不支持时由 AI 直接读取 `skills/lee-mode/SKILL.md`。
- 技能文件随 install/update 分发并受 SHA-256 基线管理，项目的本地修改会被升级冲突检查保护。
- 技能的优先级低于 `AGENTS.md` 受管块与项目适配表；冲突裁决见 [工作流索引](../docs/ai-workflow.md)。

## 来源与许可

`principle-*` 与部分 playbook 写法改写自 [pstack](https://github.com/backnotprop/pstack)（MIT License，原作者 Lauren Tan / Poteto，镜像维护 backnotprop），已按 lee-ai-workflow 的授权边界、留痕与验证规则改写。许可证原文见 [pstack-LICENSE.txt](../reference/pstack-LICENSE.txt)。
