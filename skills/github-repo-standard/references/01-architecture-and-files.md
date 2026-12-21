# 架构、目录骨架与单文件规范

## 一、顶层定位与 6 层全景架构

现代 GitHub 项目面向两类一等公民：**人类开发者/用户** 与 **AI Agent**。在传统「社区健康 + CI/CD + 安全」基础上，按 6 层组织：

| 层级 | 核心产物 | 职责（解决什么问题） | 加载 / 使用方式 |
| :--- | :--- | :--- | :--- |
| **1. 上下文入口层** | `AGENTS.md` · `CLAUDE.md` · `.github/copilot-instructions.md` · `.cursor/rules/*.mdc` · `site/llms.txt` | 让所有 AI Coding Agent 快速掌握架构红线、命令、目录与文档索引，避免塞爆上下文。 | `AGENTS.md` 为单一权威源（SSOT）；其余入口仅做薄壳引用或路径级规则过滤。 |
| **2. 能力分发层** | `skills/<name>/SKILL.md`（支持多技能矩阵：部署运维 + 只读查询） | 遵循 [agentskills.io](https://agentskills.io) 开放标准：发链接即可让 AI 按步骤部署/使用，或通过 `npx skills add <owner/repo>` 一键安装。 | 渐进式披露：启动只读 `name` + `description`，命中意图再读正文，按需读附属文件。 |
| **3. 协议与发现层** | `openapi.json` · `/.well-known/mcp/server-card.json` · MCP `server.json` · A2A `/.well-known/agent-card.json` | 让外部 Agent / 目录自动发现接口、工具、认证方式与能力，免去人工读长文档。 | 静态托管在 GitHub Pages 或服务端 `/.well-known/` 端点；官方 MCP Registry 通过 CI 无密钥同步。 |
| **4. 零摩擦执行层** | `.devcontainer/devcontainer.json` · `Makefile`/`Justfile` · `CLI --json` · 幂等引导脚本 | 让人和 AI 共用一致的隔离运行环境，减少环境漂移与人工交互阻塞。 | 基础镜像固定 `sha256` digest；引导/运维脚本支持 `--dry-run`、无硬编码密码与幂等重跑。 |
| **5. 可验证质量层** | `evals/` 黄金评测集 + CI 门禁 + 负例回归 + 三端 OpenAPI 摘要核对 | 把「正确性、忠实度、拒答、权限隔离、契约一致」做成可复跑证据。 | 区分「结构校验」「安全硬门禁」「有标注召回/质量分」；缺标注必须标记 `unscorable`。 |
| **6. 供应链信任层** | `LICENSE` / `NOTICE` · `SECURITY.md` · Dependabot · Rulesets · Secret Scanning · SPDX SBOM · SLSA v1 Provenance · `cosign` | 证明源码、依赖、容器镜像与下载工具来自受审 CI 工作流，未被投毒或篡改。 | GitHub Actions OIDC 无密钥签发与验签（`gh attestation verify`）；发布物固定 SemVer Tag / Digest。 |

> **分工口诀**：`README.md` 面向**人类首屏了解与上手**；`AGENTS.md` 管**仓库内部协作规矩**；`SKILL.md` 管**对外可分发的使用/部署/查询手册**；`MCP` 管**实时工具与数据协议**；`A2A` 管**只读跨 Agent 能力卡片**；`llms.txt` 管**文档站点机器可读索引**。

---

## 二、标准仓库全景目录结构（从根到子目录）

```text
<your-repo>/
├── README.md                        # 首屏总览：定位、徽章、特性、截图、快速开始、Skill/MCP 入口
├── LICENSE                          # 必须放根目录（推荐 Apache-2.0，商用与专利授权清晰）
├── NOTICE                           # Apache-2.0 版权与归属声明
├── LICENSES/ · REUSE.toml           # 可选（严格合规项目）：FSFE REUSE 机器可读版权与 SPDX 声明
├── CITATION.cff                     # 可选（研究/工具型项目）：GitHub 自动显示引用按钮与 Zenodo DOI
├── GOVERNANCE.md                    # 可选（多组织开源项目）：决策机制、角色晋升与冲突处理
├── MAINTAINERS.md                   # 可选：活跃/荣誉维护者名单、GitHub handle 与职责范围
├── DEPRECATION.md                   # 可选：API/功能弃用周期、运行时告警与迁移政策
├── CONTRIBUTING.md                  # 贡献指南：环境准备、分支、提交规范、测试与 PR 要求
├── CODE_OF_CONDUCT.md               # 社区行为准则（开源多外部协作者项目强烈建议）
├── SUPPORT.md                       # 用户求助渠道（GitHub 新建 Issue 时自动展示）
├── SECURITY.md                      # 漏洞私密上报渠道与安全边界（严禁在公开 Issue 报 0-day）
├── CHANGELOG.md                     # Keep a Changelog 格式，与发布 Tag 联动强校验
├── AGENTS.md                        # AI 内部协作单一权威源（SSOT）
├── CLAUDE.md                        # 薄壳引用：@AGENTS.md（禁止复制粘贴）
├── .editorconfig                    # 跨编辑器编码/换行/缩进规范
├── .gitattributes                   # 统一换行符与 linguist-generated（折叠锁文件/生成物 PR diff）
├── .pre-commit-config.yaml          # 本地提交前钩子（空白/YAML/大文件/密钥/lint，与 CI 共用）
├── .gitignore                       # 提前拦截 .env、私有数据、缓存与构建产物
├── .dockerignore                    # 控制 Docker 构建上下文体积与防止敏感文件打入镜像
├── server.json                      # 官方 MCP Registry 声明（2025-12-11 schema）
├── .devcontainer/
│   └── devcontainer.json            # 固定 sha256 digest 的隔离开发容器
├── .github/
│   ├── CODEOWNERS                   # 自动分配 PR 评审人（推荐团队 handle）
│   ├── FUNDING.yml                  # 可选：赞助按钮配置（GitHub Sponsors / Open Collective 等）
│   ├── release.yml                  # 可选：自动生成 Release Notes 的分类与排除标签配置
│   ├── copilot-instructions.md      # 薄壳引用 AGENTS.md
│   ├── dependabot.yml               # 自动依赖更新（github-actions / 语言包管理器，建议分组防刷屏）
│   ├── PULL_REQUEST_TEMPLATE.md     # PR 模板（变更说明、类型、测试证据、检查项）
│   ├── ISSUE_TEMPLATE/              # 推荐 YAML Issue Forms（强制必填项），兼容 Markdown 模板
│   │   ├── bug-report.yml
│   │   └── feature-request.yml
│   └── workflows/
│       ├── ci.yml                   # 常规 lint / 类型检查 / 单测 / 版本同步门禁
│       ├── pages.yml                # GitHub Pages 静态文档门户 + openapi.json + llms.txt
│       ├── release.yml              # verify → 构建推送镜像 + SBOM + SLSA → Release → workflow_call
│       └── publish-mcp.yml          # workflow_call / workflow_dispatch 无密钥发布 MCP Registry
├── apps/ · services/ · packages/    # 多端/多服务 Monorepo 分层（小项目可按 src/ 简化）
├── skills/
│   ├── <repo-name>/SKILL.md         # 面向部署/运维/集成（name 必须等于父目录名）
│   └── <repo-query>/SKILL.md        # 可选：面向纯使用者的只读查询 Skill
├── specs/                           # 关键对外能力与接口规格说明书（如 skill-export/spec.md）
├── evals/                           # 可选（AI/RAG 必选）：黄金评测集与评分运行器
├── site/
│   ├── index.html                   # GitHub Pages 静态门户
│   ├── api.html                     # 交互式 OpenAPI 文档页
│   ├── llms.txt                     # 面向 LLM 的轻量 Markdown 文档索引
│   └── llms-full.txt                # 可选：单文件全文汇总，便于 LLM 一次拉取完整上下文
├── scripts/
│   ├── check-version-sync.py        # 统一强校验清单、锁文件、门户、双 SKILL.md、server.json 与 CHANGELOG
│   ├── verify-all.sh                # 一键本地全量门禁入口
│   └── bootstrap-prod-admin.py      # 可选：幂等初始化脚本（零硬编码密码、支持 --dry-run）
└── docs/                            # 推荐按 Diátaxis 四象限组织：tutorials / how-to / reference / explanation
    ├── releasing.md                 # 唯一发版操作手册
    ├── adr/                         # 架构决策记录（推荐 MADR 格式 + template.md）
    ├── standards/                   # 可跨项目复用的规范文档
    └── plans/deferred-heavy-items.md # 暂缓项与未验收待办清单（防 AI 遗忘或误报完成）
```

> **组织级与模板仓库复用技巧**：若同一 GitHub Organization 管理多个仓库，可创建一个名为 **`.github`** 的公开仓库放置默认社区文件（`CONTRIBUTING.md`、`SECURITY.md`、`ISSUE_TEMPLATE`、`DISCUSSION_TEMPLATE` 等）；缺少本地同名文件的仓库会自动继承（注意 **`CODEOWNERS` 与 `dependabot.yml` 仍需按仓库单独配置**）。也可将骨架仓库在 **Settings → General** 勾选为 **Template repository**，实现新项目一键生成。

---

## 三、核心文件逐项规范（位置 · 职责 · 必含内容）

### 3.1 GitHub 社区治理与协作文件

| 文件 | 标准位置 | 必含内容与最佳实践 |
| :--- | :--- | :--- |
| **`README.md`** | 根目录 | 一句话定位、CI/Release/License/OpenSSF 徽章、核心能力、**纯虚构脱敏截图**、5 分钟快速开始、`npx skills add` 安装入口、文档站/OpenAPI/MCP 链接、协议声明。 |
| **`LICENSE`** | **必须在根目录**（不能放 `.github/`） | 完整官方协议原文。商用友好开源推荐 `Apache-2.0`（含清晰专利授权与免责声明），并配套 `NOTICE`；严禁仅写一句话代替全文。 |
| **`CONTRIBUTING.md`** | 根目录（或 `.github/`） | 本地环境依赖、开发/测试命令、分支与 Commit 格式、PR 提交流程、代码风格、AI 辅助提交需自审验证的声明。 |
| **`CODE_OF_CONDUCT.md`** | 根目录（或 `.github/`） | 开源协作项目推荐采用 Contributor Covenant，明确举报邮箱与处理准则。 |
| **`SUPPORT.md`** | 根目录（或 `.github/`） | 指引用户去哪里提问（GitHub Discussions / 文档 / FAQ），GitHub 在新建 Issue 页面自动展示入口。 |
| **`FUNDING.yml`** | `.github/FUNDING.yml` | 可选：配置赞助链接后，仓库顶部自动出现 Sponsor 按钮。 |
| **`SECURITY.md`** | 根目录（或 `.github/`） | 支持修复的版本范围、私密漏洞上报路径（推荐开启 GitHub Private Vulnerability Reporting）、响应时效承诺、明确安全边界。 |
| **`CODEOWNERS`** | `.github/CODEOWNERS` | 优先使用团队 Handle（`@org/team`）而非个人；先写全局兜底 `*`，再按高风险路径细分（如 `/auth/`、`/infra/`、`/.github/workflows/`）。 |
| **`ISSUE_TEMPLATE/`** | `.github/ISSUE_TEMPLATE/*.yml` | 优先使用 **YAML Issue Forms**（支持 `dropdown`、`textarea`、`validations: required: true`），强制收集版本、复现步骤、环境日志，减少无效 Issue。 |
| **`PULL_REQUEST_TEMPLATE.md`** | `.github/PULL_REQUEST_TEMPLATE.md` | 保持精简（太长会被跳过）：变更摘要、类型勾选、关联 Issue（`Closes #`）、**可复现验证证据**、破坏性变更/文档同步勾选。 |
| **`dependabot.yml`** | `.github/dependabot.yml` | 覆盖 `github-actions` 与各子目录包管理器（`npm` / `uv` / `docker` 等）；建议 `weekly` 调度、限制并发 PR 数，并用 `groups` 合并同类次要更新防刷屏。 |

### 3.2 工程基础与契约文件

| 文件 | 要点与格式要求 |
| :--- | :--- |
| **`.editorconfig`** | `root = true`、`charset = utf-8`、`end_of_line = lf`、`insert_final_newline = true`、`trim_trailing_whitespace = true`；Python 缩进 4 空格，TS/JS/JSON/YAML 2 空格，`Makefile` 使用 Tab。 |
| **`.gitattributes`** | `* text=auto eol=lf` 统一跨平台换行；为锁文件、`openapi.json`、`dist/`、`*.min.js` 标注 `linguist-generated=true`，PR diff 默认折叠且不污染仓库语言占比统计。 |
| **`.pre-commit-config.yaml`** | 本地 `git commit` 前与 CI 复用同一套轻量钩子（`trailing-whitespace`、`end-of-file-fixer`、`check-yaml`、`check-added-large-files`、密钥扫描与语言 lint），实现质量左移。 |
| **`CITATION.cff`** | 可选（科研/学术/基准项目）：放根目录后 GitHub 侧边栏自动渲染「Cite this repository」（APA/BibTeX），对接 Zenodo 可为每次 Release 自动铸造 DOI。 |
| **`LICENSES/` + `REUSE.toml`** | 可选（严格合规项目）：按 FSFE REUSE 规范为源码标注 `SPDX-FileCopyrightText` 与 `SPDX-License-Identifier`，配合 CI `reuse lint` 确保无未授权文件混入。 |
| **`.gitignore`** | 明确忽略 `.env` / `.env.*`（保留 `.env.example`）、私钥/证书、本地临时数据库/上传物、`node_modules/`、`.venv/`、构建产物与个人 IDE 缓存。 |
| **`.dockerignore`** | 忽略 `.git`、`.env*`、`node_modules`、`.venv`、测试产物、文档与截图，避免镜像臃肿和密钥泄漏。 |
| **`CHANGELOG.md`** | 遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)：顶部保留 `## [Unreleased]`，每次发版新增 `## [X.Y.Z] - YYYY-MM-DD`，分类用 `Added / Changed / Fixed / Security / Deprecated / Removed`；**只记录真实提交，禁止编造**。 |
| **`.env.example`** | **必提交模板**：列出全部环境变量与占位符（严禁真实密钥），与后端配置解析保持同步；本地复制为 `.env`（`.gitignore` 忽略）。 |
| **`Justfile` / `Makefile`** | 多语言 Monorepo 推荐 **`Justfile`**（原生支持 `set dotenv-load`、无 Tab 缩进陷阱、支持子模块与参数），统一开发/测试/迁移入口命令。 |
| **锁文件** | 必须提交（`uv.lock` / `pnpm-lock.yaml` 等），CI 用冻结安装（`--frozen` / `--frozen-lockfile` / `--offline` 校验）。 |

### 3.3 AI 原生上下文、分发与发现文件

| 文件 | 核心约束与格式要求 |
| :--- | :--- |
| **`AGENTS.md`** | 已捐赠至 Linux Foundation **Agentic AI Foundation**；无强制 frontmatter/schema，支持子目录就近覆盖（Nested `AGENTS.md`）。写清定位、目录地图、启动/测试/构建命令、架构红线、权限边界、Git 格式与暂缓项入口，**作为单一权威源**。 |
| **`CLAUDE.md` / `.github/copilot-instructions.md`** | **薄壳引用** `@AGENTS.md`，禁止复制粘贴正文，彻底消除多份指令漂移。 |
| **`.cursor/rules/*.mdc`** | 取代旧版根目录 `.cursorrules`；支持 4 种加载模式：`alwaysApply: true`（全局常驻，慎用省 Token）、`globs`（按路径自动挂载）、仅 `description`（由 Agent 按需判断）、全省略（手动 `@` 引用）。 |
| **`skills/<name>/SKILL.md`** | YAML Frontmatter：`name`（小写/数字/连字符，≤ 64 字符，**与父目录同名**）、`description`（≤ 1024 字符，写清触发时机与输入输出）、`license`、`compatibility`、`metadata`。正文建议 `< 500` 行，默认**不写宽泛 `allowed-tools`**。 |
| **`site/llms.txt` / `llms-full.txt`** | 遵循 [llmstxt.org](https://llmstxt.org)：`llms.txt` 为轻量索引（`# 项目名` + `> 一句话定位` + `## Docs`）；可选提供 `llms-full.txt` 汇总核心全文供单次拉取，随 GitHub Pages 发布。 |
| **`/.well-known/agent-skills/index.json`** | 可选（多 Skill Web 服务）：`agentskills.io` 站点级技能发现索引，方便外部 Agent 自动枚举可安装能力。 |
| **`openapi.json`** | 由源码自动导出（禁止手改），CI 与发版时比对规范化 JSON 的版本、路径数与 SHA-256 摘要，保证 `repo` / `live` / `pages` 三端一致。 |
| **`/.well-known/mcp/server-card.json`** | 描述 MCP 端点、传输协议、鉴权方式与只读工具列表，便于客户端自动发现。 |
| **`server.json`** | 遵循官方 MCP Registry `2025-12-11` schema；**`description` 必须 `<= 100` 字符**，域名与 Bearer Token 用 `variables` / `headers`（`isSecret: true`）占位。 |
| **`/.well-known/agent-card.json`** | 可选：只读 A2A 能力卡片，供外部 Agent 发现当前服务的查询与溯源能力。 |
| **`.devcontainer/devcontainer.json`** | 基础镜像必须固定 **`sha256` digest**，预装与 CI 一致的运行时与包管理器版本。 |

---
