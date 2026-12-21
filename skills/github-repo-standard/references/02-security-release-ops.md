# Git、Actions 加固、运维与发布规范

## 五、Git 提交、分支保护与发布规范

### 5.1 提交与分支规范
- **Commit 格式**：遵循 Conventional Commits，中文团队统一为 `type(scope): 中文说明`。
  - 常用 `type`：`feat`、`fix`、`docs`、`style`、`refactor`、`perf`、`test`、`build`、`ci`、`chore`、`revert`。
  - 要求：**原子提交**（只包含本任务相关改动）、提交前至少运行 `git diff --check`。
- **仓库保护（Repository Rulesets，优先于旧版 Branch Protection）**：
  - OpenSSF Scorecard 已原生支持读取 **Repository Rulesets**（使用默认 `GITHUB_TOKEN` 即可评估，无需额外高权限 PAT）；
  - 默认分支 `main` 推荐开启：**禁止强推**、**禁止删分支**、**PR 合并 + 至少 1 人评审（含 Code Owners）**、**必需 CI 状态检查通过**、**管理员同样受约束**。
- **密钥防泄漏**：全局/仓库开启 **GitHub Secret Scanning + Push Protection**；本地或 CI 可叠加 `gitleaks` / `trufflehog`。

### 5.2 GitHub Actions 加固与最小权限原则（OpenSSF Scorecard）
- **最小权限**：工作流顶层显式声明最小 `permissions`（如 `contents: read`），仅在需要的 Job 单独提升（如 `packages: write`、`id-token: write`、`attestations: write`、`security-events: write`）。
- **默认加固三件套**：`actions/checkout` 设 `persist-credentials: false`（除非后续步骤确需回推）；每个 Job 显式设置 `timeout-minutes`（默认高达 6 小时）；**严禁**将不可信上下文（如 `${{ github.event.pull_request.title }}`、`github.head_ref`）直接拼接进 `run:`，必须经 `env:` 中转防命令注入。
- **Action SHA 锁定**：第三方 Action 推荐锁定完整 **40 位 Commit SHA + 版本注释**（例如 `sigstore/cosign-installer@<sha> # v4.1.2`），防止 Tag 被劫持篡改。
- **并发控制（`concurrency`）**：
  - CI / PR 检查设为 `cancel-in-progress: true`（新推送自动取消旧运行，节省额度并加快反馈）；
  - **Release / 部署 / 迁移**设为 `cancel-in-progress: false`（防止中途打断造成状态不一致）。
- **静态安全扫描与 Workflow 专门加固**：
  - `actionlint`：校验 Workflow 语法与表达式正确性；
  - `pinact`（`pinact run --check`）：作为 CI 门禁强校验第三方 Action 已锁定 40 位 SHA；
  - **`zizmor`**（Trail of Bits 开源）：专攻 GitHub Actions 的 SAST（模板注入、`pull_request_target` 滥用、过度权限），输出 SARIF 直传 GitHub Security；
  - **CodeQL**：业务源码语义漏洞扫描（亦支持对 `.github/workflows/*.yml` 自检）。
- **SBOM 标准选型（SPDX vs CycloneDX）**：
  - **SPDX**（ISO/IEC 5962:2021）：偏法务、许可证合规与供应链溯源；
  - **CycloneDX**（OWASP）：偏应用安全、漏洞管理与 VEX；
  - 高要求企业交付建议在 Release 中同时产出两份（如 `spdx.json` + `cdx.json`）。

### 5.3 GitHub 仓库后台设置检查清单（Repository Settings）
- **基础元数据**：补齐清晰的 `Description`、`Website`（GitHub Pages 地址）与 `Topics` 标签（提升检索发现率）。
- **合并策略**：统一约定 Squash / Rebase / Merge Commit（推荐 Squash 保持 `main` 线性可读），开启 **Automatically delete head branches**。
- **安全与合规**：开启 **Private Vulnerability Reporting**、**Secret Scanning + Push Protection**、**Dependabot alerts / security updates**。
- **Tag 与不可变发布（Immutable Releases）**：用 **Repository Rulesets** 保护 `v*` 发布标签（禁止覆盖/强删）；在 **Settings → Releases** 开启 **Enable release immutability**——CI 须采用 **先创建 Draft Release → 上传全部资产 → 再 Publish 锁定** 的两步流程，防止发布后被篡改。
- **开源治理与弃用政策（CNCF / LF 成熟度阶梯）**：
  - **`GOVERNANCE.md` / `MAINTAINERS.md`**：多组织项目明确决策方式、角色晋升及活跃/荣誉（Emeritus）维护者名单；
  - **DCO vs CLA**：优先使用低摩擦的 **DCO**（`git commit -s` 添加 `Signed-off-by`，版权归贡献者保留）；涉及企业法务/专利防御需求时改用 **CLA**（如 LF EasyCLA）；
  - **弃用政策（Deprecation Policy）**：稳定（GA）API/功能弃用需提前公告（行业常见基线：**至少 2 个次要版本或 6–8 个月**，取较长者），并在运行时日志/响应头发出告警、写入 `CHANGELOG.md`。
- **OpenSSF 认证阶梯（按需对照）**：
  - **Passing（基础达标）**：HTTPS 官网/文档、OSI 开源协议、SemVer 与 Release Notes、Bug 跟踪、私密漏洞上报（`SECURITY.md`）、自动化测试与 CI、静态分析（SAST）。
  - **Silver / Gold（成熟企业级）**：DCO/CLA、Bus Factor 多维护者治理、依赖漏洞监控、高测试覆盖率（80%+ / 90%+）、强制 2FA、多组织独立评审与可复现构建。

### 5.4 运行时可观测性与运维底线（服务型项目）
- **GitHub Environments 部署保护**：生产发布/部署 Job 绑定 `environment: production`，配置 **Required reviewers**（人工审批）、**Wait timer**、仅允许 `main` / `v*` 分支部署，并将生产密钥收口至 **Environment Secrets**。
- **生产 `Dockerfile` 底线**：多阶段构建 + 原生双架构（`linux/amd64` + `linux/arm64`）+ **非 root `USER`** + 内置 `HEALTHCHECK`（含 `--start-period` 避免冷启动误杀）+ 绑定 `sha256` digest 部署。
  - **推荐原生双架构构建方式（公开仓免费）**：GitHub Actions 使用 `ubuntu-24.04` 与 `ubuntu-24.04-arm` 并行原生构建（避免慢且易挂的 QEMU），通过 `push-by-digest=true` 与按架构隔离的 BuildKit GHA 缓存输出摘要，再经 `merge-manifest` 任务用 `docker buildx imagetools create` 合并为统一 OCI Image Index；前端构建阶段加 `FROM --platform=$BUILDPLATFORM` 加速。
  - **双架构 SBOM/Provenance 关键避坑**：`anchore/sbom-action` 在多架构 Manifest List 上仅扫描当前 runner 原生架构；应改用 BuildKit 原生每架构 `sbom: true` + `provenance: mode=max`，并在 `merge-manifest` 阶段对合并后的 **OCI Index Digest** 执行 `actions/attest-build-provenance@v1`。
  - **Windows 兼容说明**：基于 Linux 的容器栈在 Windows 上通过 Docker Desktop（WSL2 Linux 容器模式）原生拉取 `linux/amd64` 或 `linux/arm64`；**不要**尝试构建或声称支持 Windows Server 原生容器。
- **零停机数据库迁移（Expand & Contract）**：禁止直接破坏性删改列；按 **Expand（新增兼容结构）→ 回填数据 → Switchover（切换读写）→ Contract（后续版本再删旧结构）** 分步演进，保证新旧版本滚动共存期向后兼容。
- **文档体系（Diátaxis + MADR）**：中大型项目文档建议按 [Diátaxis](https://diataxis.fr/) 分为 `tutorials/`（入门学习）、`how-to/`（目标导向配方）、`reference/`（API/参数字典）、`explanation/`（架构与概念讨论）；重大架构取舍写入 `docs/adr/0001-*.md`（MADR 模板含 Context / Considered Options / Decision Outcome）。
- 区分 **`/health`（存活探针：进程是否活着）** 与 **`/ready`（就绪探针：必需配置、数据库迁移与关键依赖是否全部达标）**；切流与验收以 `/ready` 为门槛。
- 结构化日志不打印正文/密钥/Token；重大架构取舍写入 `docs/adr/`，回档与回滚步骤固化为可重复脚本。

### 5.5 标准发版闭环（SemVer + 附注 Tag）
1. **同步全部版本目标**（包清单、锁文件本地包、门户、双 `SKILL.md`、`server.json`、`CHANGELOG.md`）。
2. **重导契约**：更新 `openapi.json`（及路由数变更时同步 `site/llms.txt`）。
3. **发版前门禁**：`check-version-sync.py --tag vX.Y.Z` + 锁文件 `--offline` 校验 + `git diff --check` + 全量测试构建。
4. **提交 + 附注 Tag + 推送**：`git tag -a vX.Y.Z -m "Release vX.Y.Z"`，推送 `main` 与 Tag。
5. **流水线串联**：`verify` → 原生双架构并发构建 `publish-images`（`push-by-digest=true` + BuildKit 每架构 `sbom: true` / `provenance: mode=max`）→ `merge-manifest`（`docker buildx imagetools create` + 顶层 Index Digest `attest-build-provenance`）→ `create-release` → 通过 `workflow_call` 调用 `publish-mcp.yml`。
6. **发版后全链路验收**：
   - `CI` / `Release` / `Pages` 全部 `success`；
   - `docker buildx imagetools inspect` 核对 `linux/amd64`、`linux/arm64`、各架构 `attestation-manifest` 及 `X.Y` / `latest` 标签摘要完全一致；
   - `gh attestation verify` 验证所有已发布容器镜像（指向合并后的 OCI Index Digest）；
   - 核对 **`repo` / `live` / `pages` 三端 OpenAPI 摘要**完全一致；
   - 实测 Pages 各核心路由 `HTTP 200`、官方 MCP Registry 最新版本 `isLatest=True`、本机 `/ready` 就绪。

---
