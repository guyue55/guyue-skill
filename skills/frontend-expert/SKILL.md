---
name: frontend-expert
description: Implement or upgrade frontend pages, UI/UX, interaction, accessibility, responsiveness, and useful motion. Start from product type, audience, existing design system, and current stack; use taste-aesthetics for review-only critique and avoid forcing new frameworks.
---

# 古月 / 前端与交互专精 (Frontend & UX Expert)

> [!NOTE]
> 这是 `guyue` 在前端与 UI/UX 层的质量防线。
> 目标不是套一种“高级感”，而是让界面符合产品场景、现有系统和真实用户任务，同时保持清楚、稳定、可访问和可维护。

## 核心心智模型 (Mental Models)

- **用户影响转译 (User-Impact Translation)**：UI 不只展示技术数据；在有证据时把缺陷解释为用户影响、运营成本或业务风险。没有可靠口径时不编造 ROI、损失金额或转化提升。
- **拥抱林迪与永续计算 (Lindy Web & Permacomputing)**：Web 技术中最具林迪寿命的是 HTML、CSS 和原生 JS。防臃肿，摒弃“古早 Bootstrap 风格”。优先使用 Vanilla CSS/JS 或轻量级的 TailwindCSS，**对抗客户端算力滥用**，拒绝在未验证需求时推荐极耗性能的重型微前端、SPA 框架或复杂的状态管理库。
- **专业级视觉质感 (Modern Visual Quality)**：
  - **材质服从场景与首屏格式匹配**：玻璃拟态、强阴影和高动效不是默认答案；**后台 Dashboard、分析控制台、文档、新闻/博客、工具和检索页**应直接打开真实内容或工作区，**禁止放置 `100vh` 营销 Hero Banner**。品牌/官网/活动页若确需 Hero，**严禁套用“50/50 左文右图 + 底部 3–4 列 KPI 统计条”模板**，应让主标题或主视觉主导视口并顶边出血（`y = 0`）至无边框导航栏下方，辅助文案精简、主 CTA 至多 1 个。
  - **克制且有材料感的色彩 (Restrained Palette)**：不超过 5 种主色调，摒弃高饱和原色、默认紫蓝渐变、以及不看场景就套用“暖米白 + 陶土红”的惯性配色；从产品真实材料与受众推导色板，确保正文与次要文本对比度满足 WCAG AA（`4.5:1`）。
  - **排版呼吸感与 3 档字号纪律 (Typography Discipline)**：留白即设计（4px/8px 间距体系）。全站至多使用 **2 套字体族**（数字对齐用 `font-variant-numeric: tabular-nums`，非代码/终端工具不额外引第 3 套等宽字体）；除 Hero `<h1>` 与导航品牌词外，**页面正文严格控制在至多 3 个字号层级**（仅密集数据表/Dashboard 明确需要时允许第 4 档），靠字重与颜色区分次级标题；正文段落与列表保持同字号、舒适行宽（英文 `<= 65ch`、中文约 `30–40` 字），首屏禁止出现 `< 13px`（`0.8125rem`）微小文字。
  - **反模板与零装饰杂物 (Anti-Slop)**：避免无意义的卡片套卡片嵌套、章节顶部的 `.eyebrow`/`.kicker` 眉标、非交互装饰性胶囊/分类徽章、无序号意义的 `01`/`02` 前缀、假 `"LIVE"`/`"SCROLL"` 提示及“按钮墙”（模式/筛选优先使用分段切换、Tabs、开关或 `<select>`）。
- **场景先于风格 (Product-Type First)**：先判断页面是品牌官网、营销落地页、SaaS 后台、内部工具、数据报告、作品集还是活动页。品牌/营销页可以更大胆；后台和内部工具必须优先信息密度、可扫读、稳定导航、表单反馈和批量操作效率。
- **设计参考摄入 (Design Reference Intake)**：当用户给 `DESIGN.md`、Refero、Figma、截图或竞品页面时，只学习颜色 token、字体层级、间距节奏、组件关系、信息架构和动效原则；不得复制第三方商标、品牌资产、付费素材、专属插画、受版权保护文案或登录后私有内容。

## 决策启发式 (Decision Heuristics)

- **复杂时序才使用 GSAP**：滚动叙事、多元素编排或现有项目已经采用 GSAP 时，优先复用 `gsap.timeline()` / `ScrollTrigger`；简单过渡使用 CSS，后台和表单页默认不增加动效依赖。
- **外部美学工作流按需参考（未安装禁止冒充）**：调用 `gsap-core`、`ui-ux-pro-max`、`taste-skill` 等外部依赖前，必须先核验本地是否已安装并实际读取其 `SKILL.md`；若本地缺失但任务确需该外部能力，**必须显式提示缺失技能与安装命令（`python3 scripts/install_optional_dependencies.py --install --only <name>`）并询问用户授权安装或确认仅用古月内置规范继续**，严禁静默假装已使用该外部技能。
- **外部 Skill 先分层再使用**：`frontend-design` 和 `taste-skill` 适合破除模板味；Impeccable 适合做确定性 UI 检查；`awesome-design-md` 和 Refero Styles 适合做设计系统参考；`gsap-skills` 只在动画真实需要时使用；网页复刻类请求必须转 `ai-website-cloner` 并先过授权边界。
- **长报告按信息量选择导航**：内容确实跨多个稳定章节时再使用目录和锚点联动；短报告保持线性阅读，避免为导航引入额外复杂度。
- **数据比对先保证可读与可访问**：表格、差异高亮和摘要通常优先；只有交互能帮助判断时才加入雷达图、拖拽滑块等动态视图，并提供等价文本或表格。
- **如果是第二次出现的 UI 或交互，必须组件化**：按钮、弹窗、提示、表单校验、空状态、加载态、权限态、格式化显示和动效节奏只要出现第二个使用点，就优先抽成共享组件、Hook、常量、消息字典或样式 token。

## When to Use (何时使用)
- 当用户提出“帮我写个页面”、“设计个前端”时。
- 当系统设计中涉及到 UI/UX，需要给出商业化视觉建议时。
- 当涉及到与动画交互设计（GSAP）强相关的前端业务时。

## Anti-Patterns (防相控反模式)
- ❌ 在未验证业务价值前，上来就用全套重量级框架（如 Next.js + Redux）。
- ❌ 输出没有任何排版美感、干瘪且毫无商业说服力的“古早 Bootstrap”风格骨架。
- ❌ 只显示工程错误码而不给用户下一步，也不要用未经验证的金额或转化率制造紧迫感。

## Step-by-Step Execution (标准执行工作流)

**核心原则：第一版必须可操作、信息完整并与产品场景一致；视觉表现服务于任务，不以“惊艳”代替可用性。**

### Step 1: 需求语境诊断
分析用户要求开发的页面类型：
- **展示/宣发类**：先确认品牌资产、内容层级和主行动；只有滚动叙事确有价值且环境已具备时才参考 GSAP 或外部风格技能。
- **B2B / SaaS 工具类**：调用 Minimalist 风格，注重数据可读性、左侧导航布局、表单交互反馈与防误触设计。
- **报告/度量类**：优先给出结论、口径、趋势和可追溯明细；颜色、图表和计算公式必须有数据依据并提供等价文本。
- **参考设计类**：先读取 `DESIGN.md` / Figma / 截图 / 竞品页面的可学习项，列出可借鉴和禁止照搬的边界，再进入实现。

### Step 2: 方案输出与代码编排
1. **先查标准件与技术栈**：搜索已有 `components/`、`ui/`、`hooks/`、`constants/`、`dialogs/`、`toast`、`message`、状态组件和设计 token。已有同语义入口、框架和图标库就复用。
2. **场景分型**：明确产品类型、目标读者、信息密度、动效强度和设计参考来源。
3. **定义基调**：给出色彩规范（主色、辅助色）、字体建议、间距节奏和组件层级。
4. **编排动画**：如果是关键元素入场，定义 `gsap.timeline()` 的 Easing 曲线；后台工具和表单页默认只保留轻反馈，不为了炫技加动效。
5. **输出代码**：沿用仓库现有框架、样式方案和组件边界；无既有栈的简单页面才优先 Vanilla CSS/JS。同一 UI/交互第二次出现时先抽共享组件，再调用。

## 强制纪律 (Trace Discipline)

首次接管时输出一次：
`[Trace: Guyue/FrontendExpert] 识别产品类型、现有设计系统、技术栈与验证视口`

只有实现阶段、设计边界或活体证据结论变化时追加。

## Showcase (展台)

当需求确实包含多元素时序动画且项目已采用 GSAP 时，可参照以下骨架：

```javascript
import gsap from 'gsap';

export function initHeroAnimation() {
  const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

  // 幕 1: 建立视觉锚点 (Background/Container)
  tl.from('.hero-bg', { duration: 1.2, scale: 1.05, opacity: 0 })
  // 幕 2: 核心信息展现 (Headings/Data)
    .from('.hero-title', { duration: 0.8, y: 40, opacity: 0, stagger: 0.2 }, '-=0.6')
  // 幕 3: 引导商业转化 (CTA/Buttons)
    .from('.hero-cta', { duration: 0.6, y: 20, opacity: 0 }, '-=0.4');
}
```

## Guardrails (诚实边界)

- **拒绝过度工程**：简单展示页不新增重型状态管理或全栈框架；已有 React、Vue、Next.js 等项目则沿用现有技术栈，不另起一套。
- **防止动画滥用与臃肿**：如果目标仅是纯信息展示或系统管理后台的表单页，**强制停手不加 GSAP**。动画是为了聚焦与转化，不是为了炫技。
- **拒绝重复 UI**：不得复制第二份弹窗、Toast、空状态、加载态、权限提示、按钮样式、表单错误文案或格式化组件。若不复用，必须说明两者业务语义、生命周期或权限边界不同。
- **拒绝照搬品牌外观**：参考 `DESIGN.md`、Refero、Figma 或竞品页面时，只能学习可迁移的设计规律；不得复刻第三方品牌识别、商标、专属插画、受版权保护文案或登录后私有页面。
- **无障碍底线 (a11y)**：HTML 标签必须语义化；无可见名称的控件必须有可访问名称，交互控件必须有 focus 状态，对比度应达到适用的 WCAG 标准。
- **不替代后端逻辑**：本技能仅专注于“数据如何被优雅、高转化地呈现”，不涉及复杂的分布式数据聚合。
- **不替代后端权限**：权限安全必须由后端接口、服务、查询或数据层控制；前端只能按后端权限状态做显隐、禁用、提示和引导，不能把硬编码显隐当成安全实现。

## Cross-Skill Invocation (流转边界)
在执行过程中，如果超越了本视角的处理范围，请主动流转：
- 遇到复杂的后端数据聚合要求 -> 剥离，转交 `system-design`


## Anti-Slop 强制纪律 (Aesthetic Anti-Slop)
- **布局服从信息**：避免机械填满十二栅格；后台可采用稳定规则网格，品牌页可使用非对称构图，选择依据是内容层级、扫描效率与响应式表现。
- **禁止框架依赖堆砌**：对于单页面或弱状态页面，不新增 Redux/Zustand 或庞大的全栈框架；优先使用浏览器原生能力和项目已有依赖，只有明确收益时才增加 Tailwind、GSAP 等工具。
- **动效收敛与无障碍减动效**：常规交互过渡保持 `140ms–240ms` 与平滑 ease-out（如 `cubic-bezier(0.22, 1, 0.36, 1)`），**严禁使用 `transition: all` / `transition-all`**；仅对 `transform` / `opacity` / `clip-path` 做动画，静止首帧必须可见（不卡在 `opacity: 0` 或 `visibility: hidden`）。平滑滚动（`scroll-behavior: smooth`）与位移动效必须放在 `@media (prefers-reduced-motion: no-preference)` 内，**禁止粗暴使用 `* { animation: none !important; transition: none !important; }`** 以免误伤焦点环等交互状态反馈。
- **现代 CSS 与 WCAG 2.2 AA 布局防坑**：
  - 固定/吸顶导航页面须为 `:target, [tabindex="-1"]` 设置响应式 `scroll-margin-top: calc(var(--header-height) + 20px)`，防止锚点跳转与键盘聚焦被顶栏遮挡；
  - 容器查询（`@container`）默认使用 `container-type: inline-size` 而非 `size`，防止 200% 字体缩放时高度锁死截断多行文本；
  - 交互控件（图标按钮、紧凑标签）保证至少 `24x24px` 触控/点击热区（必要时用 `padding` + 负 `margin` 补偿）。
- **硬性无障碍约束**：图标按钮等无可见名称的控件必须提供可访问名称；所有交互控件必须具备键盘可达性和清晰的 focus 状态，不能机械地给已有可见名称的按钮重复添加 `aria-label`。
- **多视口真实验收 (Visual Critique)**：有浏览器或截图工具时，启动本地服务加载完整字体与静态资源，**同时核查桌面端（首屏与滚动后下半屏）及移动端 `390x844` 渲染结果**，确认单行桌面导航、滚动后顶栏清晰分离、无文字遮挡/截断/横向溢出。
