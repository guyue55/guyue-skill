# 视觉、无障碍与多视口验收规程 (Visual & A11y Verification)

> 按需加载：在代码交付前、执行浏览器验真或排查 WCAG 2.2 AA / 动效 / 响应式缺陷时读取。

## 1. WCAG 2.2 AA 量化底线

- **SC 2.5.8 最小点击热区**：所有交互控件（按钮、图标按钮、复选框、紧凑标签）尺寸至少 `24 × 24 CSS px`（移动端触控建议达到 `44–48px` 或通过 `padding` + 负 `margin` 扩大热区）。
- **SC 2.4.7 / 2.4.13 焦点可见**：所有交互控件必须保留清晰的 `:focus-visible` 轮廓（推荐 `>= 2px`、与背景对比度 `>= 3:1`）。
- **SC 2.4.11 焦点不被遮挡**：键盘 Tab 聚焦的元素不得被吸顶顶栏或悬浮操作条遮挡（配合 `scroll-margin-top`）。
- **SC 1.4.3 / 1.4.11 对比度**：正文文本 `>= 4.5:1`；大号文本（`>= 24px` 常规或 `>= 18.67px` 粗体）及 UI 控件边界/图标 `>= 3:1`。
- **语义与可访问名称**：无可见文本的图标按钮必须提供可访问名称（`aria-label` 或视觉隐藏文本）；已有清晰可见文本的按钮不要机械重复添加 `aria-label`。

## 2. 动效与减动效卫生（Motion & Reduced Motion）

- 常规交互过渡保持 `140ms–240ms` 与平滑 ease-out（如 `cubic-bezier(0.22, 1, 0.36, 1)`）。
- **严禁使用 `transition: all` / `transition-all`**；仅对合成器友好属性（`transform`、`opacity`、`clip-path`）做动画。
- 静止首帧必须可见且可读（不卡在 `opacity: 0`）。
- 将位移动效与 `scroll-behavior: smooth` 放入 `@media (prefers-reduced-motion: no-preference)` 内，或在 `@media (prefers-reduced-motion: reduce)` 中仅降级特定动画类，**禁止粗暴使用 `* { animation: none !important; transition: none !important; }`**。

## 3. 确定性静态审计（Zero-Context Script）

交付前先运行静态检查脚本快速拦截常见 CSS/HTML/JSX 缺陷：

```bash
python3 scripts/ui_audit.py <target_path>
```

（若目标存在严重问题，先修复再进入浏览器多视口验真。）

## 4. 浏览器多视口与无障碍树验收

当本地存在浏览器自动化（Chrome DevTools MCP / Playwright）时，启动本地 HTTP/Dev 服务确保字体与静态资源真实加载后执行：

1. **多视口渲染检查**：
   - 桌面端（`1440×900` / `1024×768`）：核查首屏构图与**滚动到折线以下**的状态——单行桌面导航、滚动后顶栏清晰分离、无文字重叠或被裁切。
   - 平板与移动端（`768×1024`、`390×844`、`320×568`）：核查零横向溢出（`scrollWidth <= innerWidth`）、按钮不换行挤压、表单可操作。
2. **键盘与无障碍树核查**：
   - 检查无障碍树快照（`take_snapshot` / Playwright Accessibility Tree），确认标题层级与 DOM 顺序一致。
   - 使用 `Tab` / `Shift+Tab` 遍历核心流程，确认无键盘焦点陷阱与不可达控件。
3. **控制台与自动化扫描**：
   - 核查 Console 报错/警告及图片/字体 404；可用 `@axe-core/playwright` 时执行 WCAG 2.2 AA 扫描。
4. **诚实汇报边界**：若当前环境无浏览器工具或未实际运行服务，必须明确声明“仅完成静态代码与脚本检查，未执行真实浏览器多视口渲染验收”。
