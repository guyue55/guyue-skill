---
name: taste-aesthetics
description: Review-only or pre-implementation UI taste constraints for "AI 味", anti-slop critique, product-type classification, design dials, and reference boundaries. Use frontend-expert to change code; do not trigger for backend-only work.
---

# taste-aesthetics (Aesthetic Constraint Engine)

**Mission:** Eradicate generic AI UI output. Enforce deliberate, high-quality design choices based on the target audience and context.

**Core Philosophy:**
- AI default is bad (AI purple gradients, centered hero, identical bento boxes, generic glassmorphism).
- Read the room first.

## Workflow

### 1. Brief Inference & Dial Setting
Before writing **any** CSS/UI code, you MUST output your design read and Dial values in this format:
`[Taste: Reading page as Dashboard | Dials: Variance 4, Motion 2, Density 8]`

First classify the surface:
- **Marketing / brand page**: higher variance is allowed; visual identity and first-screen memorability matter.
- **SaaS dashboard / internal tool**: density, scan speed, table ergonomics, filters, keyboard/focus states, and predictable navigation matter more than drama.
- **Report / audit page**: hierarchy, anchors, evidence cards, export readability, and mobile overflow matter more than decorative composition.
- **Portfolio / campaign page**: stronger visual signature is allowed, but must still preserve content legibility and asset rights.

### 2. The Three Dials Translation
- **DESIGN_VARIANCE (1-10)**: If < 5, use strict grid alignment. If > 7, introduce asymmetrical padding, offset grids, or overlapping absolute layers.
- **MOTION_INTENSITY (1-10)**: If < 4, only `hover:opacity` and `transition-colors`. If > 7, use keyframes for entry (`animate-in fade-in slide-in-from-bottom`).
- **VISUAL_DENSITY (1-10)**: If < 4, use `p-8` or `p-12`. If > 7, use `p-2`, `text-xs`, tight leading.

### 3. Absolute Bans (Anti-Slop)
- 🚫 **Ban**: Reflexive warm beige/cream + clay/terracotta accents without brief fit, and AI-purple gradients (`from-purple-500 to-indigo-500`).
- 🚫 **Ban**: Generic `50/50` split hero + 3–4 bottom KPI strip template, or `100vh` marketing hero banners on dashboards/docs/tools/blogs that belong directly in live content.
- 🚫 **Ban**: "Inter" font default or adding a 3rd monospace font solely for prices/timers/counts outside code/terminal UIs (use `tabular-nums` instead).
- 🚫 **Ban**: `transition: all` / `transition-all`, idle bobbing loops, and ignoring `@media (prefers-reduced-motion: reduce)`.

### 4. Deterministic Anti-Slop Checks
Before approving a UI, check these items explicitly:

1. **Template tells & decorative clutter**: no nested card-in-card cages, no `.eyebrow`/`.kicker` labels above headings, no non-interactive decorative capsule/square badges, no decorative `01`/`02`/Roman heading prefixes or fake `"LIVE"`/`"SCROLL"` cues, no button walls (prefer segmented controls/tabs/selects and at most 1 primary CTA per content section), and no unrequested glassmorphism/purple-blue gradients.
2. **Typography & hierarchy**: max 2 font families and max 3 body font-size steps below the hero (4th allowed only for dense dashboards/tables), consistent sizing across body paragraphs and lists, zero `< 13px` (`0.8125rem`) text above the fold, and benefit-led headings without forced `<br><em>` splits.
3. **Contrast and a11y**: WCAG AA `4.5:1` text/background contrast, clear focus states, `>= 24x24px` minimum interactive hit areas, responsive `scroll-margin-top` under sticky headers, `inline-size` container queries (avoiding clipped text on zoom), labels, and keyboard reachability must be visible.
4. **Responsive & scrolled proof**: inspect both desktop (opening viewport AND scrolled below-the-fold state for clean header separation) and `390x844` mobile views to confirm single-line desktop nav and zero text overlap, clipped buttons, or horizontal overflow.
5. **Motion purpose**: transitions stay brisk (`140ms–240ms`, ease-out on `transform`/`opacity`/`clip-path`), headlines stay legible at rest, and decorative motion that slows a dashboard is a defect.
6. **Design-reference boundary**: `DESIGN.md`, Refero, Figma, screenshots, and competitor pages can inform tokens and layout logic, but cannot justify copying brand marks, proprietary illustrations, protected copy, or private screens.

### 5. Output Shape
When this skill is used for review, return:

```markdown
[Taste: Reading page as <type> | Dials: Variance X, Motion Y, Density Z]

Findings
- P1/P2 issue with concrete UI impact.

Reference Boundary
- What can be borrowed.
- What must not be copied.

Fix Direction
- 3-5 concrete changes.
```
