# 版本发布指南（Releasing）

本项目采用 [语义化版本（SemVer）](https://semver.org/lang/zh-CN/)，Git Tag 格式为 `vX.Y.Z`（预发布版本如 `v0.2.0-rc.1`）。

## 一、需要保持版本一致的目标（建议脚本自动强校验）

`scripts/check-version-sync.py` 可作为 CI 与 Release 门禁，统一校验以下目标及 `CHANGELOG.md` 章节：

1. **核心包声明**：如 `pyproject.toml`、`package.json`、应用入口 `version`。
2. **锁文件本地包**（严禁全局替换 `version = "..."`，防第三方依赖撞号）。
3. **文档门户 / 静态资源**：`site/index.html`、`Release vX.Y.Z` 徽章与镜像示例 Tag。
4. **Agent Skills & MCP Registry**：`skills/<repo>/SKILL.md` 与 `server.json`。
5. **变更日志**：`CHANGELOG.md` 必须包含非空的 `## [X.Y.Z]` 章节。

## 二、标准发布步骤

1. 确认工作区干净且位于最新 `main`：`git checkout main && git pull origin main && git status --short`。
2. 同步更新上述版本目标、重新导出契约（如 `openapi.json`），并补充 `CHANGELOG.md`。
3. 运行本地门禁：`python3 scripts/check-version-sync.py --tag vX.Y.Z`、锁文件 `--offline` 校验、`git diff --check` 与测试构建。
4. 提交并打附注 Tag 推送：
   ```bash
   git add -A
   git commit -m "chore(release): 发布 vX.Y.Z 版本"
   git tag -a vX.Y.Z -m "Release vX.Y.Z"
   git push origin main && git push origin vX.Y.Z
   ```
5. 远端全链路验收：
   - 确认 `Release`、`CI`、`Pages` 全部 `success`（若需联动 MCP Registry 发布，在 `release.yml` 末尾通过 `workflow_call` 串联）。
   - 确认容器镜像已生成并完成来源证明验签：
     ```bash
     gh attestation verify oci://ghcr.io/<owner>/<repo>/<service>:X.Y.Z --owner <owner>
     ```
   - 核对仓库、运行中服务与 Pages 三端 OpenAPI 摘要一致，并验证 `/ready` 返回就绪。

## 三、发布异常与回滚

- **发布前发现问题**：修复后按新补丁版本 `vX.Y.(Z+1)` 发布，不强制覆盖已有公开 Tag。
- **生产回滚**：将部署镜像 Tag 切回上一稳定版本；若涉及数据库迁移，先评估兼容性与备份回档策略。
