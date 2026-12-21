# Project Name

1–2 句话说明仓库定位、核心技术栈与目录分工。

## 常用命令（Command-First）
- **安装依赖**：`uv sync --frozen` / `pnpm install --frozen-lockfile`
- **运行全部测试**：`./scripts/verify-all.sh`
- **单测定位**：`uv run pytest tests/unit/test_xxx.py`
- **构建/类型检查**：`pnpm typecheck && pnpm build`

## 边界与红线
- **Never**：提交 `.env` 或真实密钥；绕过权限校验；直接修改生成物（如手改 `openapi.json`）。
- **Always**：改动后跑对应测试与 `git diff --check`；诚实区分已实测与未验证项。
- **Ask first**：新增第三方依赖、修改数据库 Schema/迁移、扩大权限范围、正式发版/部署。

## 代码与提交约定
- 提交格式：`type(scope): 中文说明`
- 复用优先：先搜现有组件/工具函数再新增。
- 细则索引：发版见 `docs/releasing.md`，暂缓项见 `docs/plans/deferred-heavy-items.md`。
