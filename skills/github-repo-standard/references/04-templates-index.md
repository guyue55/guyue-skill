# 可直接复制模板索引（`assets/` → 目标仓库）

> 所有文件均为开箱即用模板；复制后请替换 `<owner>` / `<repo>` / `@guyue55` 等占位符。

| 技能内模板路径 | 目标仓库落位路径 | 说明 |
| :--- | :--- | :--- |
| `assets/README.template.md` | `README.md` | `standard-readme` + 认知漏斗（定位 → 启动 → AI 入口 → 目录 → 许可） |
| `assets/AGENTS.template.md` | `AGENTS.md` | AAIF 规范，建议 `< 150` 行、Command-First、`Never / Always / Ask first` |
| `assets/CLAUDE.md` | `CLAUDE.md` | 薄壳引用 `@AGENTS.md` |
| `assets/CONTRIBUTING.md` | `CONTRIBUTING.md` | 贡献指南（含 DCO 与 AI 自审） |
| `assets/CODE_OF_CONDUCT.md` | `CODE_OF_CONDUCT.md` | 社区行为准则 |
| `assets/SUPPORT.md` | `SUPPORT.md` | 求助渠道（新建 Issue 时自动展示） |
| `assets/SECURITY.md` | `SECURITY.md` | 私密漏洞上报指引 |
| `assets/CHANGELOG.md` | `CHANGELOG.md` | Keep a Changelog 骨架 |
| `assets/editorconfig` | `.editorconfig` | 跨编辑器缩进/换行规范（去掉前导点防冲突） |
| `assets/gitattributes` | `.gitattributes` | LF 换行 + `linguist-generated=true` |
| `assets/gitignore` | `.gitignore` | 防 `.env`/私钥/构建产物入库 |
| `assets/env.example` | `.env.example` | 环境变量占位符模板 |
| `assets/adr-template.md` | `docs/adr/template.md` | MADR 架构决策记录模板 |
| `assets/release-guide.template.md` | `docs/releasing.md` | 发版指南参考样板（来源于 `ai-knowledge-platform`） |
| `assets/github/CODEOWNERS` | `.github/CODEOWNERS` | PR 自动指派评审人（复制后替换负责人） |
| `assets/github/copilot-instructions.md` | `.github/copilot-instructions.md` | Copilot 薄壳引用 |
| `assets/github/dependabot.yml` | `.github/dependabot.yml` | 自动依赖更新配置 |
| `assets/github/PULL_REQUEST_TEMPLATE.md` | `.github/PULL_REQUEST_TEMPLATE.md` | PR 模板 |
| `assets/github/release.yml` | `.github/release.yml` | 自动生成分类 Release Notes |
| `assets/github/ISSUE_TEMPLATE/bug-report.yml` | `.github/ISSUE_TEMPLATE/bug-report.yml` | YAML Issue Form（缺陷） |
| `assets/github/ISSUE_TEMPLATE/feature-request.yml` | `.github/ISSUE_TEMPLATE/feature-request.yml` | YAML Issue Form（需求） |
| `assets/github/workflows/ci.yml` | `.github/workflows/ci.yml` | 最小加固 CI 模板 |
| `assets/skills/SKILL.template.md` | `skills/<repo-name>/SKILL.md` | `agentskills.io` 标准 6 字段模板 |
| `assets/site/llms.txt` | `site/llms.txt` | `llmstxt.org` 轻量文档索引 |
| `assets/server.json` | `server.json` | MCP Registry `2025-12-11` schema（`description <= 100` 字符） |
