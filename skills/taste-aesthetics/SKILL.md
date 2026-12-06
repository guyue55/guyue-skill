---
name: taste-aesthetics
description: Review-only or pre-implementation UI taste constraints for "AI 味", anti-slop critique, product-type classification, design dials, typography/copy hygiene, and reference boundaries. Use frontend-expert to change code; do not trigger for backend-only work or prose-only copyediting.
---

# taste-aesthetics (Aesthetic Constraint Engine)

**Mission:** Eradicate generic AI UI output. Enforce deliberate, high-quality design choices based on the target audience and context.

## Workflow

### 1. Brief Inference & Dial Setting
Before writing **any** CSS/UI code or review, output your design read and Dial values:
`[Taste: Reading page as Dashboard | Dials: Variance 4, Motion 2, Density 8]`

Classify the surface first:
- **Marketing / brand page**: higher variance is allowed; visual identity, non-`50/50` hero choreography, and below-the-fold continuity matter.
- **SaaS dashboard / internal tool**: density, scan speed, table ergonomics, filters, keyboard/focus states, and direct workspace entry (no `100vh` marketing hero) matter most.
- **Report / audit page**: hierarchy, anchors, evidence cards, export readability, and mobile overflow matter most.
- **Portfolio / campaign page**: stronger visual signature is allowed, while preserving content legibility and asset rights.

### 2. The Three Dials Translation
- **DESIGN_VARIANCE (1-10)**: `< 5` uses strict grid alignment; `> 7` introduces asymmetrical padding, offset grids, or layered depth.
- **MOTION_INTENSITY (1-10)**: `< 4` allows only crisp `140ms-240ms` `hover:opacity`/color transitions; `> 7` allows choreographed entry on `transform`/`opacity`/`clip-path`.
- **VISUAL_DENSITY (1-10)**: `< 4` uses generous breathing room (`p-8`/`p-12`); `> 7` uses compact spacing (`p-2`, tight leading) and permits a 4th compact size step (`>= 12px`) **strictly inside dense data-table cells** (never for above-the-fold nav or body prose, which stay `>= 13px`).

### 3. Absolute Bans (Anti-Slop)
- **Ban reflexive palettes**: no unprompted warm beige/cream + terracotta/rust accents, and no default AI-purple gradients (`from-purple-500 to-indigo-500`).
- **Ban lazy opening templates**: no `100vh` marketing hero banners on dashboards/docs/tools/blogs, and no generic `50/50` split hero + `3-4` bottom KPI/spec strip on brand pages.
- **Ban typography bloat & copy clichés**: no default "Inter" fallback without intent; no 3rd monospace font solely for prices/timers/counts outside code/terminal UIs (use `tabular-nums`); no `.lead` oversized intro paragraphs or shrunk bullet lists; no `<br><em>` headline splits, AI filler (*"seamless"*, *"elevate"*, *"reimagined"*), or em-dashes in generated UI copy.
- **Ban broken motion patterns**: no `transition: all` / `transition-all`, no idle bobbing loops, no `opacity: 0` static first frames, and no blanket `* { animation: none !important; transition: none !important; }`.

### 4. Deterministic Anti-Slop Checks
Before approving a UI, verify these items explicitly (and run `python3 scripts/ui_audit.py <target>` when code files exist):

1. **Template tells & decorative clutter**: sections open directly with `<h1>`/`<h2>` (no `.eyebrow`/`.kicker` labels); zero decorative non-interactive capsule/square badges; zero fake `01`/`02`/Roman prefixes or synthetic `"LIVE"`/`"SCROLL"` cues; no button walls (use segmented controls/tabs/selects, at most 1 primary CTA per content section); no nested card-in-card cages.
2. **Typography & copy hierarchy**: max 2 font families cleanly loaded (`preconnect`/`@font-face`/`next/font`); max 3 body size steps below the hero (4th only in dense tables); consistent paragraph/list sizing; sentence-case UI labels; benefit-led headings; zero `< 13px` (`0.8125rem`) text above the fold.
3. **Imagery & contrast**: custom/matched aspect-ratio visuals with figure-ground separation (no fabricated external URLs or muddy full-screen dark scrims); WCAG AA `4.5:1` text contrast (`3:1` UI/large text), clear `:focus-visible`, `>= 24x24px` interactive hit targets, `scroll-margin-top` under sticky headers, `inline-size` container queries, and keyboard reachability.
4. **Responsive & below-the-fold proof**: inspect desktop (opening viewport + scrolled below-the-fold state for sustained ambition and clean header separation) and `390x844` mobile views for single-line desktop nav and zero overflow/overlap.
5. **Motion purpose**: brisk `140ms-240ms` ease-out transitions on `transform`/`opacity`/`clip-path`, honoring `@media (prefers-reduced-motion: reduce)` (or gating motion inside `no-preference`).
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
