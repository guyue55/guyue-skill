# 设计 Token 架构与交互状态完备性 (Design Tokens & Interactive States)

> 按需加载：新建样式系统、对接 `DESIGN.md` / Tailwind v4 或实现交互组件状态机时读取。

## 1. 最小语义 Token 架构（`:root` / Tailwind v4 `@theme`）

- 优先沿用仓库已有设计系统与样式方案；仅在新建项目或补充缺失语义层时建立最小 Token 集，采用感知均匀的 `oklch()` 或高对比色值：
  - **表面层级**：`--bg-page`（主画布）、`--bg-surface`（次级表面/卡片）、`--border-subtle`（`1px` 边界）
  - **文本层级**：`--text-primary`（主文本）、`--text-muted`（次要文本，需满足与背景 `>= 4.5:1` WCAG AA 对比度）
  - **行动与语义状态**：`--accent-primary`（唯一主强调色），以及仅用于真实交互/语义状态的状态色（`--status-success`、`--status-warning`、`--status-danger`）
- 色彩克制：主色调不超过 5 种；除非用户明确要求，避免惯性使用“暖米白 + 陶土红”或“白底紫蓝渐变”。

## 2. 现代响应式布局（Container Queries）

- 组件级响应式优先使用原生容器查询（`@container`），并默认设置 `container-type: inline-size`（**禁止使用 `container-type: size`**，防止浏览器 200% 字体缩放时高度锁死导致文本截断）。
- 固定/吸顶导航页面须为锚点与编程聚焦元素配置：
  `:target, [tabindex="-1"] { scroll-margin-top: calc(var(--header-height, 64px) + 20px); }`

## 3. 组件化与 6 级状态选型树

- **二次出现即组件化**：按钮、弹窗、Toast、空状态、加载态、表单校验、权限提示与格式化显示只要出现第 2 个使用点，先抽成共享组件/Hook/Token 再调用。
- **状态管理从简（Prop Drilling `<= 3` 层）**：
  1. 局部 UI 状态（展开/输入） -> `useState` / 组件本地状态
  2. 兄弟组件共享 -> 状态提升（Lifted State）
  3. 跨层低频全局 UI（主题/鉴权态） -> Context
  4. 筛选/分页/Tab 可分享状态 -> URL `searchParams`
  5. 服务端异步数据 -> 复用项目已有请求层（如 SWR / React Query）
  6. 复杂跨模块客户端状态 -> 仅在已有或确有需要时使用全局 Store

## 4. 交互状态完备性清单（Production State Completeness）

- **Loading（加载态）**：优先使用与终态等高的 Skeleton 骨架屏并标注 `aria-busy="true"`，避免加载完成后发生剧烈布局偏移（CLS）。
- **Empty（空状态）**：清晰说明当前为空的原因（首次使用 vs 筛选无结果）并给出唯一明确的主恢复动作（创建/重置筛选）。
- **Error（错误态）**：用用户可理解的语言说明影响与下一步操作（重试/联系管理员），不裸露后端堆栈；登录/鉴权错误不得泄露账号是否存在。
- **Optimistic UI（乐观更新）**：高频轻量操作（点赞/切换状态）可先更新界面，同时保留失败回滚逻辑与可见错误 Toast。
- **真实占位数据**：禁止使用 `Lorem ipsum` 或无意义乱码填充，使用贴合业务领域的真实样例文本与边界长度测试换行/截断。
