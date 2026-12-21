---
name: github-repo-standard
description: Use when auditing, bootstrapping, or upgrading a GitHub repository against community health, CI/CD security hardening, release governance, and AI-native discovery standards (AGENTS.md, SKILL.md, llms.txt, MCP server.json, SBOM/SLSA). Do not use for ordinary feature coding, one-off bug fixes, or creating standalone Agent Skills unrelated to repository standards.
license: Apache-2.0
---

# github-repo-standard（GitHub 项目标准与 AI 原生规范）

面向人类协作者与 AI Agent 双重读者，对新建或存量 GitHub 仓库执行**从全局架构到单文件模板**的体检、补齐与加固。按需读取以下轻量模块（渐进式披露）：

- [01-architecture-and-files.md](references/01-architecture-and-files.md)：6 层全景架构、标准目录骨架与单文件规范表（138 行）
- [02-security-release-ops.md](references/02-security-release-ops.md)：Git、Rulesets、Actions 加固、Environments、Dockerfile、零停机迁移与发版闭环（64 行）
- [03-redlines-and-pitfalls.md](references/03-redlines-and-pitfalls.md)：6 条红线、7 条真实发版踩坑、P0/P1/P2 清单与 0→1 五步闭环（74 行）
- [04-templates-index.md](references/04-templates-index.md)：**25 份开箱即用独立模板**映射表（位于 `assets/`，已全量占位符脱敏）
- `scripts/audit_repo.py`：零依赖确定性体检脚本（支持 Markdown 表格与 `--json`）

## 首次 Trace

首次接管时输出一次：

`[Trace: Guyue/GithubRepoStandard] 核对仓库标准与 AI 原生缺口，按风险分层补齐并实测验证`

## 一、适用与排除边界

- **应触发**：新建 GitHub 仓库从 0 到 1 搭骨架；审查存量仓库社区文件、工作流加固、Dockerfile、AI 入口缺失；按模板生成/升级 `README.md`、`AGENTS.md`、`SKILL.md`、`server.json`、`llms.txt`、`CODEOWNERS`、`.gitattributes`、YAML Issue Forms、`.github/release.yml` 等。
- **不应触发**：日常业务开发或单点 Bug 排查（转 `coding-discipline` / `debugging-mindset`）；制作非仓库规范类的独立 Skill（转 `skill-crafting`）；把已有业务系统整体 AI 化并设计 MCP/Agent 架构（转 `ai-project-modernization`）；仅评估外部开源工具/技能（转 `ecosystem-scout` / `security-gate`）。

## 二、执行模式

### 模式 A：存量仓库审计（默认只读）
1. **先跑确定性脚本**（不要靠肉眼猜）：
   ```bash
   python3 <skill-dir>/scripts/audit_repo.py <target-repo>
   # 需要机器可读结果时加 --json
   ```
2. **输出固定结构**：
   - 脚本加权得分（`required=3` / `recommended=2` / `optional=0`，`PASS / WARN / MISS / INFO`；`INFO` 不计入分母、仅透明提示）与明细表；
   - 按 4 层归纳：**高优先（低风险可直接补） / 需容器或架构配合（禁盲改） / 按需可选 / GitHub 后台人工确认**。
3. **只读边界**：未获写入授权前不改目标仓库文件、不推送、不改后台 Settings。

### 模式 B：新建或补齐落地
1. **按 ROI 排序**：P0（防泄密、社区基础、AI 薄壳入口、加固 `ci.yml`）→ P1（`llms.txt`、OpenAPI、MCP `server.json`、演示截图）→ P2（SBOM/SLSA、`.devcontainer`、评测集、Scorecard）。
2. **复制模板并替换占位符**：按 [04-templates-index.md](references/04-templates-index.md) 从 `assets/` 拷入，替换 `<owner>`、`<repo>`、`<Project Name>`、域名、包管理器与真实命令。
3. **本地与远端验证**：改完 YAML 跑 `yaml.safe_load`；跑 `git diff --check`、仓库原生校验脚本（如 `check-version-sync.py`、`verify-all.sh`）并重跑 `audit_repo.py` 对比前后得分。

## 三、失败模式与 Fallback

| 异常 / 冲突 | 处置方式 |
| :--- | :--- |
| `Dockerfile` 监听特权端口（如 `80`） | 禁止盲加非 root `USER`；注明须同步改端口（如 `8080`）与代理配置并实测镜像启动。 |
| 官方 DB 镜像（`postgres`/`pgvector` 等） | 入口须以 `root` 初始化卷后自动 `gosu` 降权，**严禁盲加 `USER`**。 |
| 已有命名卷的服务切非 root `USER` | 升级前须确认卷内既有文件属主（避免写缓存时报 `PermissionError`），并在迁移说明中附 `chown`。 |
| 计划开启 GitHub **Immutable Releases** | 先确认 `release.yml` 走 `Draft → 上传资产 → Publish` 两步流程，否则发版会中断。 |
| 锁文件版本更新（如 `uv.lock`） | 严禁全局替换 `version = "..."`，必须按 `name = "<local-pkg>"` 精准匹配防撞号。 |
| `GITHUB_TOKEN` 创建的 Release 未触发下游 | 改用 `workflow_call` 在 `release.yml` 末尾串联后续发布任务。 |
| 涉及外部协议/Action 主版本变更 | 联网核对最新官方规范后再写入模板，不凭记忆填旧版本。 |

## 四、关键红线与回滚

- 严禁把 `.env`、私钥、真实客户数据、个人账号 handle、隐藏 HTML 注释或 `curl ... | sh` 写入任何模板或公开文档；公开发布的 `SKILL.md` 默认不声明宽泛 `allowed-tools`。
- 推送、打 Tag、公开 Release、MCP Registry 发布或修改后台 Settings 前须取得明确授权。
- 诚实标注验证边界：区分「脚本静态通过」「CI 绿灯」「真实容器/服务实测」与「后台人工设置」。
- **回滚路径**：移除 `skills/github-repo-standard/` 目录及 `skills_manifest.json`（与对应 `test-prompts.json` 条目）即可无残留卸载。
