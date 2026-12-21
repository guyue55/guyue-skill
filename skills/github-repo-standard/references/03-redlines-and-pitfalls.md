# 红线、实战踩坑与 P0/P1/P2 落地清单

## 六、安全与防幻觉红线（强制）

1. **禁止在 `SKILL.md` / `AGENTS.md` / `README.md` / 导出 Skill 胶囊包中写入**：
   - 真实客户数据、私有截图、默认生产密码或任何 `.env` 密钥；
   - 隐藏 HTML 注释（`<!-- -->`）或不可见 Unicode 指令；
   - `curl ... | sh` / `wget ... | bash` 等未经校验的远程执行命令。
2. **最小权限 `allowed-tools`**：公开发布及业务导出的 `SKILL.md` 默认**不声明**宽泛 `allowed-tools`（如 `shell:*`），避免绕过用户确认被提示注入利用。
3. **单一权威源（SSOT）**：版本号、发版步骤、暂缓项只维护一处；用 CI 脚本强校验一致性。
4. **可复现与防浮动**：容器镜像（含 `.devcontainer`）与核心依赖锁定版本或 `sha256` digest，严禁在生产编排使用 `:latest`。
5. **诚实标注验证边界**：未做项与暂缓项统一记录在 `docs/plans/deferred-heavy-items.md`，并在 `AGENTS.md` 中显式索引；禁止将「仅结构校验」「替身单测」或「本机 `/ready=200`」宣称为完整生产业务验收。
6. **下载即验签**：CI 中拉取的第三方发布二进制（如 `mcp-publisher`）须先通过 `cosign verify-blob` 验证 Sigstore 签名与证书身份后再执行。

---

## 七、实战踩坑与避坑清单（来自 `v0.1.10`–`v0.1.15` 真实发版）

| 坑位 | 真实症状 / 原因 | 标准解法 |
| :--- | :--- | :--- |
| **1. `GITHUB_TOKEN` 创建的 Release 不触发下游工作流** | `release.yml` 用内置 `GITHUB_TOKEN` 创建 Release 后，监听 `on: release` 的 `publish-mcp.yml` **不会被 GitHub 触发**。 | 在 `release.yml` 的 `create-release` 完成后通过 **`workflow_call`** 直接串联调用 `publish-mcp.yml`（同时保留 `workflow_dispatch` + `dry_run`）。 |
| **2. MCP Registry `server.json` 描述超长** | 官方 Registry 对 `description` 有 **`<= 100` 字符**硬限制，超长直接返回 HTTP `422`。 | 保持描述精炼（本项目缩短至 93 字符后通过），发版前通过 `dry_run` 校验。 |
| **3. `uv.lock` 版本批量替换撞号** | 第三方依赖（如 `markitdown 0.1.10`）可能与项目自身版本号完全相同，全局替换 `version = "0.1.10"` 会改坏第三方锁条目导致 `--offline` 校验失败。 | **严禁全局替换**，必须按 `name = "<local-pkg>"\nversion = "..."` 精准正则匹配，并跑 `uv lock --check --offline`。 |
| **4. 开源协议变更是否重写历史** | 从 `MIT` 切换到 `Apache-2.0` 时，若强推重写公开 Git 历史会导致已有 Release Tag / 镜像 Provenance 溯源断裂。 | **只向前切换**（更新 `LICENSE` + 新增 `NOTICE` + 在 `CHANGELOG.md` 注明历史版本发布时为 MIT），不重写公开历史。 |
| **5. macOS 大小写不敏感文件名冲突** | 同目录存在 `TablePagination.tsx` 与 `tablePagination.ts` 时，`tsc` 报 `TS1261`，且重命名后旧 Vite dev server 可能继续缓存小写路径导致浏览器白屏 `404`。 | 命名必须跨平台唯一（如 `paginationItems.ts`）；重命名后重启 Vite 清理模块缓存，并在浏览器实际刷新验证。 |
| **6. 后端批量鉴权上限** | OpenFGA `/batch-check` 默认单批上限 `50` 条，文档较多时整批提交会直接报错。 | 在客户端封装层按 `<= 50` 自动分片调用（如 `batch_check_documents`）。 |
| **7. 三端 OpenAPI 静默漂移** | 版本号变更或路由增删后，仓库文件、本机热运行进程与 Pages 静态契约容易不一致。 | 每次发版重导 `apps/web/openapi.json`，重启无热重载的本机 `uvicorn`，比对 `repo` / `live` / `pages` 三端的版本、路径数与规范化 SHA-256 摘要。 |

---

## 八、新项目分阶段落地清单（按 ROI 排序）

### P0 · 建仓即做（15–30 分钟）
- [ ] 根目录：`README.md`、`LICENSE`（推荐 `Apache-2.0`）、`NOTICE`、`CONTRIBUTING.md`、`SECURITY.md`、`CHANGELOG.md`、`.editorconfig`、`.gitignore`
- [ ] `.github/`：`PULL_REQUEST_TEMPLATE.md`、`ISSUE_TEMPLATE/`（建议 `.yml` Forms）、`dependabot.yml`、`copilot-instructions.md`
- [ ] AI 入口：`AGENTS.md` + `CLAUDE.md`（`@AGENTS.md`）+ `skills/<repo-name>/SKILL.md`（用 `npx -y skills@latest add <owner>/<repo> --list` 实测）
- [ ] CI 与保护：`ci.yml` + `scripts/check-version-sync.py` + GitHub **Repository Rulesets** + **Secret Scanning & Push Protection**

### P1 · 开放生态与协作升级（有外部用户 / 团队协作时）
- [ ] `CODE_OF_CONDUCT.md` + `.github/CODEOWNERS`（团队 Handle）
- [ ] `site/llms.txt`（随 GitHub Pages 发布）与交互式 `openapi.json` / `api.html`
- [ ] 纯虚构脱敏演示数据与高质量 `README` 截图
- [ ] 若提供 MCP 服务：暴露 `/.well-known/mcp/server-card.json`，编写 `server.json`（`<= 100` 字符描述）并用 `workflow_call` 接入官方 MCP Registry 无密钥发布
- [ ] 可选：拆分纯使用者向只读查询 `SKILL.md`（`skills/<repo>-query/`）与极简 `CLI --json`

### P2 · 企业级信任与产品差异化（正式商业化 / 试点前）
- [ ] Release 流水线接入 **SPDX SBOM + SLSA v1 Provenance + 无密钥验签**（`gh attestation verify`）
- [ ] `.devcontainer/devcontainer.json`（固定 `sha256` digest 隔离沙箱）
- [ ] CI 接入真实有标注黄金集 `evals/`（分离拒答、隔离、检索命中、回答忠实度）与 OpenSSF Scorecard Action
- [ ] 进阶产品创新：业务资产**一键导出为标准 `SKILL.md` 能力包**（脱敏 + 无 `allowed-tools`），或暴露只读 A2A `/.well-known/agent-card.json`

### 新项目从 0 到 1 建仓执行顺序（5 步闭环）
1. **初始化与防泄密**：建仓时立刻落入 `LICENSE`、`NOTICE`、`.gitignore`、`.env.example`、`.editorconfig`、`.gitattributes`，并在 GitHub Settings 开启 Secret Scanning + Push Protection。
2. **双读者入口**：编写 `README.md`、`AGENTS.md`（`< 150` 行）+ 薄壳 `CLAUDE.md` / `.github/copilot-instructions.md` + `skills/<repo>/SKILL.md`（实测 `npx skills add --list`）。
3. **协作与 CI 门禁**：配置 `CONTRIBUTING.md`、`SECURITY.md`、`CHANGELOG.md`、PR/Issue 模板、`dependabot.yml` 与加固版 `ci.yml`（跑通首次绿灯）。
4. **分支与发布保护**：配置 **Repository Rulesets**（保护 `main` 与 `v*` Tag）、**Environments** 部署审批及（按需）**Immutable Releases**。
5. **生态与可信交付**：接入 GitHub Pages（`llms.txt` + `openapi.json`）、MCP `server.json`（`workflow_call` 无密钥发布）、SBOM/SLSA 验签，并在 `docs/plans/deferred-heavy-items.md` 如实维护未做项。

---

## 九、本仓库对照现状与验证边界

- **已在 `ai-knowledge-platform @ v0.1.15` 落地并实测确认**：
  - 社区与基础文件：`README.md`（198L）、`LICENSE`（`Apache-2.0`）、`NOTICE`、`CONTRIBUTING.md`、`CODE_OF_CONDUCT.md`、`SUPPORT.md`、`SECURITY.md`、`CHANGELOG.md`、`.editorconfig`、`.gitattributes`（含 `linguist-generated`）、`.gitignore`、`.dockerignore`、`infra/.env.example`（85L）、`docs/adr/0001-core-stack-and-dev-prod-parity.md`、`docs/adr/template.md`、`.github/CODEOWNERS`、`.github/release.yml`、`.github/dependabot.yml`、`.github/PULL_REQUEST_TEMPLATE.md`、`.github/ISSUE_TEMPLATE/`（YAML Issue Forms：`bug-report.yml`、`feature-request.yml`）；
  - AI 入口与分发：`AGENTS.md`（67L / 13.5 KiB，符合 `<150L` / `<32KiB`）、`CLAUDE.md`、`.github/copilot-instructions.md`、双 `SKILL.md` 矩阵（`ai-knowledge-platform`、`ai-kb-query`）、`site/llms.txt`、`server.json`、`/.well-known/mcp/server-card.json`、`/.well-known/agent-card.json`、知识胶囊一键导出 `export-skill`（真实 PG17 + OpenFGA + 浏览器下载 `200 OK`）；
  - 门禁与供应链：`ci.yml` / `release.yml` / `publish-mcp.yml` / `pages.yml`（均已补齐最小 `permissions`、`concurrency`、`timeout-minutes` 与 `persist-credentials: false`）、`scripts/check-version-sync.py`（17 处强校验）、`release.yml` 全链路（`verify` → `api`/`web` 镜像 + SPDX SBOM + SLSA v1 Provenance → `create-release` → `workflow_call` 调用 `publish-mcp.yml`）、双镜像 `gh attestation verify` 通过、官方 MCP Registry 收录 `0.1.15`（`isLatest=True`）、三端 OpenAPI 摘要完全一致（`('0.1.15', 52, '4ca42dea61709de1')`）、固定 digest `.devcontainer/devcontainer.json`。
- **本仓库待调整（对照本规范实查发现的真实差距）**：
  - **高优先（需容器实测后再改，避免破坏发版）**：`services/api/Dockerfile` 与 `apps/web/Dockerfile` 已有 `HEALTHCHECK`，但均未配置非 root `USER`；其中 `apps/web/Dockerfile`（Caddy）监听特权端口 `80`，切换非 root 须同步调整端口（如 `8080`）及 Compose 代理配置并实测镜像启动。
  - **中优先（按需）**：`.pre-commit-config.yaml`、`Justfile`（当前已有 `scripts/verify-all.sh`）。
  - **按需可选（当前阶段不必强加）**：`.github/FUNDING.yml`、`GOVERNANCE.md`、`MAINTAINERS.md`、`DEPRECATION.md`、`CITATION.cff`、`LICENSES/` + `REUSE.toml`、`.cursor/rules/*.mdc`、`site/llms-full.txt`、`/.well-known/agent-skills/index.json`、`actionlint`/`pinact`/`zizmor`、CycloneDX SBOM、CodeQL、OpenSSF Scorecard Action 与多架构镜像；
  - GitHub Repository Rulesets（含 `v*` Tag 保护）、**Environments** 部署审批、**Immutable Releases**（启用前须先将 `release.yml` 改为 Draft → 附件 → Publish）、Private Vulnerability Reporting、Secret Scanning / Push Protection、Topics 与合并策略属仓库后台设置，需在 GitHub Settings 页面手动确认；
  - 外部第三方 MCP 目录（Glama / Smithery）需账号手动导入；`services/ingestion` 重型 `docling` 镜像暂未自动构建；GHCR 包匿名可见性需确认 Public；
  - 正式 VM 冷启动、跨组件备份恢复与有标注 `evals/golden/seed_evals.jsonl` 仍按 `docs/plans/deferred-heavy-items.md` 暂缓待办。
- **新项目复用前须二次核查外部最新规范**：MCP Registry `server.schema.json` 最新版本、A2A `agent-card.json` 字段演进、GitHub Repository Rulesets / OpenSSF Scorecard API 与 Cosign / Syft / Attestation Action 的最新主版本及最小 `permissions`。
