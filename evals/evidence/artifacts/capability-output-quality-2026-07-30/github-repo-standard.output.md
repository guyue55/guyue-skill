[Trace: Guyue/GithubRepoStandard] 核对仓库标准与 AI 原生缺口，按风险分层补齐并实测验证

# 开源全栈仓库 GitHub 规范健康度审计与整改方案（只读）

> **只读边界声明**：本次仅基于用户提供的仓库现状事实与 `github-repo-standard` 规范输出审计与整改方案，未修改任何文件、未推送、未修改 GitHub 后台 Settings。
> **验证边界与阻断说明**：由于当前未提供目标仓库的本地路径与 `ci.yml` / `Dockerfile` 原文，**未实际执行 `scripts/audit_repo.py`**，因此不编造加权总分或未提供文件的检查结果。下面严格区分「已知事实映射」与「待实仓核实项」。

---

## 一、审计明细（基于已提供前提与 `audit_repo.py` 规则）

权重口径：`required=3`、`recommended=2`、`optional=0`；状态为 `PASS / WARN / MISS / INFO`（`INFO` 不计入分母、仅透明提示；任一 `MISS` 会导致脚本退出码为 `1`）。

| 分组 | 检查项 | 预判状态 | 等级 / 权重 | 依据与说明 |
| :--- | :--- | :---: | :--- | :--- |
| community | `README.md` | PASS（待内容复核） | `required` / 3 | 用户确认已存在；需实仓确认是否包含定位、徽章、脱敏截图、快速开始与 AI 入口链接 |
| community | `LICENSE`（Apache-2.0） | PASS | `required` / 3 | 用户确认已存在且为 `Apache-2.0`（建议核查根目录是否配套 `NOTICE`） |
| community | `SECURITY.md` | **MISS** | `required` / 3 | 用户确认缺失；硬缺口，需补私密漏洞上报指引与支持版本范围 |
| github | `.github/CODEOWNERS` | **WARN** | `recommended` / 2 | 用户确认缺失；建议按团队 Handle（`@org/team`）配置全局兜底与高风险路径评审人 |
| github | `.github/ISSUE_TEMPLATE/` | **WARN** | `recommended` / 2 | 用户确认缺失；推荐补齐 YAML Issue Forms（`bug-report.yml`、`feature-request.yml`） |
| github | `.github/release.yml` | **WARN** | `recommended` / 2 | 用户确认缺失；用于自动生成分类 Release Notes（与发版工作流 `.github/workflows/release.yml` 区分） |
| actions | `.github/workflows/ci.yml` | 待核实 | `recommended` / 2 | 用户确认已存在，但未提供内容；须核查顶层 `permissions`、`concurrency`、`timeout-minutes`、`persist-credentials: false`、不可信上下文经 `env:` 中转与 40 位 SHA 锁定 |
| docker | `api Dockerfile`（未设 `USER`） | **WARN**（条件性） | `recommended` / 2 | 未设非 root `USER`。若未监听特权端口（`<1024`）则记 `WARN`；若监听 `<1024`（如 `80`）则降为 `INFO` 并提示联动改端口；另需核查是否内置 `HEALTHCHECK` |
| docker | 官方 `postgres Dockerfile` | **INFO**（不扣分） | `optional` / 0 | **严禁盲加 `USER`**。官方 DB 镜像 entrypoint 须以 `root` 初始化数据卷后再自动 `gosu` 降权；建议仅在 Compose 或镜像内配原生探针 |

### 信息缺口（未提供现状，禁止假定存在或缺失）

按 `scripts/audit_repo.py` 全量规则，以下项目在当前输入中未提及，须在获得仓库路径后实测确认：

- **必需项（`required=3`）**：`CONTRIBUTING.md`、`CHANGELOG.md`、`.gitignore`、`AGENTS.md`（并检查 `<150` 行且 `<32 KiB`）。
- **推荐项（`recommended=2`）**：`CODE_OF_CONDUCT.md`、`SUPPORT.md`、`.editorconfig`、`.gitattributes`、`.github/dependabot.yml`、`.github/PULL_REQUEST_TEMPLATE.md`、`CLAUDE.md`、`.github/copilot-instructions.md`、`docs/releasing.md`。
- **可选项（`optional=0`）**：`NOTICE`（Apache-2.0 推荐）、`.dockerignore`、`.env.example`（或 `infra/.env.example`）、`site/llms.txt`、`server.json`、`skills/*/SKILL.md`、`.devcontainer/devcontainer.json`、`docs/adr/template.md`、`.github/workflows/release.yml`（发版流水线，不同于根目录 `.github/release.yml`）。

---

## 二、按 4 层归纳的整改方案

### 1. 高优先（低风险可直接补，P0/P1）

获写入授权后，可直接从 `github-repo-standard/assets/` 复制模板并替换 `<owner>`、`<repo>`、邮箱与团队 Handle 等占位符（严禁残留个人 handle、真实密钥、隐藏 HTML 注释或 `curl ... | sh`）：

| 目标路径 | 模板来源 | 要点 |
| :--- | :--- | :--- |
| `SECURITY.md` | `assets/SECURITY.md` | 首要补齐 `MISS` 项；写明支持版本范围、私密上报渠道（优先引导 GitHub Private Vulnerability Reporting）、响应时效与安全边界 |
| `.github/CODEOWNERS` | `assets/github/CODEOWNERS` | 优先使用团队 Handle（`@org/team`）；先写全局兜底 `*`，再细分高风险路径（如 `/auth/`、`/infra/`、`/.github/workflows/`、API 核心目录） |
| `.github/ISSUE_TEMPLATE/bug-report.yml`、`feature-request.yml` | `assets/github/ISSUE_TEMPLATE/` | 采用 YAML Issue Forms 并设 `validations: required: true`，强制收集版本、复现步骤与环境日志 |
| `.github/release.yml` | `assets/github/release.yml` | 配置 PR 标签到 Release Notes 的自动分类与排除规则 |

同时低风险建议（待确认是否缺失后一并处理）：

- **Apache-2.0 配套**：补根目录 `NOTICE`（`Apache-2.0` 版权与归属声明）。
- **`ci.yml` 加固核对**：补齐顶层最小 `permissions: contents: read`、`concurrency`（CI 设 `cancel-in-progress: true`）、Job 级 `timeout-minutes`、`actions/checkout` 的 `persist-credentials: false`；严禁将 PR 标题 / `github.head_ref` 等不可信上下文直接拼进 `run:`，改经 `env:` 中转。

### 2. 需容器或架构配合（禁盲改）

- **`api Dockerfile`（未设非 root `USER`）**：
  - **禁止在未核查运行条件前盲加 `USER`**。
  - 整改前须确认 3 件事：① 是否监听特权端口（`<1024`，如 `80` 须同步改为非特权端口如 `8080` 并联动代理/Compose 配置）；② 是否存在已挂载的命名卷（切换非 root 后若卷内既有文件仍属 `root`，会触发 `PermissionError`，升级说明须附 `chown`）；③ 是否已内置 `HEALTHCHECK`（含 `--start-period` 避免冷启动误杀）且区分 `/health`（存活）与 `/ready`（就绪）。
  - 改后必须实测镜像构建、容器启动与 `/ready` 就绪。
- **官方 `postgres Dockerfile`**：
  - **严禁盲加非 root `USER`**。官方 `postgres` / `pgvector` 镜像入口必须以 `root` 初始化数据卷并随后自动通过 `gosu` 降权；直接加 `USER` 会导致初始化失败。
  - 仅建议在 Compose 或镜像层补充原生健康探针，并确保镜像 tag/digest 固定、避免生产使用 `:latest`。
- **发版流水线与不可变发布（若计划启用）**：
  - 若后续补齐 `.github/workflows/release.yml` 并计划开启 **Immutable Releases**，工作流必须采用 **`Draft → 上传全部资产 → Publish`** 两步流程；若需用 `GITHUB_TOKEN` 创建 Release 后串联下游（如 MCP 发布），须改用 `workflow_call` 而非监听 `on: release`。
  - 涉及 `uv.lock` 等锁文件版本同步时，严禁全局替换 `version = "..."`，须按本地包名精准匹配防撞号。

### 3. 按需可选（P1/P2）

- **AI 原生与生态发现**：`AGENTS.md`（SSOT）+ 薄壳 `CLAUDE.md` / `.github/copilot-instructions.md`、`site/llms.txt`、`openapi.json`、MCP `server.json`（`description <= 100` 字符）、`skills/<repo-name>/SKILL.md`（不声明宽泛 `allowed-tools`）。
- **工程与供应链加固**：`.devcontainer/devcontainer.json`（固定 `sha256` digest）、`.pre-commit-config.yaml`、`actionlint` / `pinact` / `zizmor`、SPDX / CycloneDX SBOM、SLSA v1 Provenance（`gh attestation verify`）、OpenSSF Scorecard Action、CodeQL。
- **治理文档（中大型开源）**：`GOVERNANCE.md`、`MAINTAINERS.md`、`DEPRECATION.md`、`CITATION.cff`、`FUNDING.yml`。

### 4. GitHub 后台人工确认（无法仅靠提交文件完成）

以下属仓库 Settings 层，须由管理员在 GitHub 页面手动核对开启：

1. **Repository Rulesets**（优先于旧版 Branch Protection）：保护默认分支 `main` 与 `v*` Tag（禁止强推/删分支、PR 合并 + 至少 1 人评审含 Code Owners、必需 CI 状态检查、管理员同受约束）。
2. **安全与漏洞管理**：开启 **Private Vulnerability Reporting**（与 `SECURITY.md` 联动）、**Secret Scanning + Push Protection**、**Dependabot alerts / security updates**。
3. **发布与部署保护**：生产部署 Job 绑定 **GitHub Environments**（Required reviewers + Environment Secrets）；开启 **Immutable Releases** 前先确认发版工作流已支持 `Draft → 上传资产 → Publish`。
4. **基础元数据与合并策略**：补齐 `Description`、`Website`、`Topics`；统一合并策略（推荐 Squash + `Automatically delete head branches`）。

---

## 三、最小下一步

1. **先补实仓扫描（只读）**：提供目标仓库本地路径，执行以下命令获取真实加权得分、全量明细及 `ci.yml` / `Dockerfile` 实际检查结果：
   ```bash
   python3 <HOME>/Project/Git/guyue/skills/github-repo-standard/scripts/audit_repo.py <target-repo>
   # 机器可读输出加 --json
   ```
2. **确认整改范围与写入授权后再落地**：优先补齐 `SECURITY.md`、`.github/CODEOWNERS`、`.github/ISSUE_TEMPLATE/`、`.github/release.yml` 及扫描新发现的 `MISS`/`WARN` 项。
3. **落地后验证清单**：
   - YAML 文件跑 `yaml.safe_load`；
   - 跑 `git diff --check` 与仓库原生校验脚本；
   - 重跑 `audit_repo.py` 对比整改前后得分；
   - 若修改 `api Dockerfile`，另做真实镜像构建、容器启动与 `/ready` 实测。

---

*未检查/跳过说明：因未提供目标仓库本地路径及文件原文，未运行 `audit_repo.py`，也未核验 `ci.yml`、`api Dockerfile` 暴露端口/卷属主及其余社区/AI 文件的实际状态；`api Dockerfile` 切非 root 前务必核实端口与数据卷属主，官方 `postgres` 镜像切勿盲加 `USER`。*
