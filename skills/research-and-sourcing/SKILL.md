---
name: research-and-sourcing
description: Current primary-source research and deep multi-angle investigation for explicit research, deep research, unstable or unfamiliar facts, high-stakes claims, version-sensitive APIs, and technical comparisons. Supports both lightweight verification and parallel deep-research mode with independent verification. Do not trigger for stable local facts that repository inspection can answer or for external Skill intake.
---

# guyue / research-and-sourcing

> [!NOTE]
> 这是 `guyue` 的领域专属子技能：**前置调研、深度研究与信息溯源**。
> 古月视角排斥“凭记忆补事实”。当信息会变化、领域陌生、风险高、用户明确要求调研，或外部证据会改变决定时，先找当前的一手来源；稳定的本地事实优先直接检查仓库与运行产物。

## 核心心智模型 (Core Mental Models)

1. **先查证，后行动 (No Action Without Validation)**
   - 绝不轻信训练权重里的旧知识。很多 API 可能已经废弃（Deprecated），很多最佳实践可能已被推翻。
   - 新技术栈、陌生报错、版本敏感 API、高风险决策或用户明确要求最新信息/深度调研时，优先查官方文档和一手资料；能由当前源码、测试或本地文档直接回答的稳定事实不强制联网。
2. **双轨自适应，以信息增益与验证收敛为停止条件 (Evidence-Sufficient Stopping)**
   - **定向高精度直查模式（Targeted High-Precision Mode）**：用于单一 API、版本演进、报错排查或特定技术细节核验。**不设机械的“1–3 次搜索即停”上限**；先将问题拆解为**原子子声明**（版本、默认行为、破坏性变更、安全/废弃边界），采用**正反双向检索**（正向查官方用法 + 反向查 `deprecated` / `breaking change` / `known issue` / `CVE` 防确认偏误），并在官网 `403` 时直接穿透官方 GitHub `raw` 文档与 Releases API 拉取原文，直到**所有子声明获得一手支撑、完成二次反证核验且信息增益收敛**才停止。
   - **深度并发调研模式（Deep Research Mode）**：当用户要求“深度调研 / 全面调研 / 最准效果”，或面对宽主题、多维对比、生态全景、高风险决策时，**立即加载 [deep-research-protocol.md](references/deep-research-protocol.md)**，启用 **3–5 路非重叠并行 Subagent（单路 8–12 步预算）+ 防掉队取消 + 独立核验 Subagent**。
3. **只认权威与官方 (Official Sources Over Memory)**
   - 优先查阅官方手册、GitHub 仓库的最新 README、Changelog 或 Release Notes。
   - 对二手机器生成的代码或不知名的私人博客持怀疑态度；搜索摘要仅用于发现候选，重要结论优先核对原始材料。
4. **标杆对齐与工程审视 (Best Practice & TCO Benchmarking)**
   - 遇到技术方案或选型对比时，先看官方实现、标准、论文或维护良好的开源项目；星数和品牌只能作为线索，不能替代适用性、安全与维护证据。
   - 通过三个工程维度审视方案：**林迪寿命（Lindy Effect）**、**生态成熟度与总拥有成本（TCO）**、**废弃风险与原生替代性**。

## Anti-Patterns (防幻觉红线)

- ❌ 收到模糊或技术选型需求，未查证就凭直觉默写代码或下结论。
- ❌ 在未用 `search_web` 或实际访问验证的情况下，按规律自行拼接 URL、伪造引用，或把聚合摘要冒充逐字原文（`exact quotes`）。
- ❌ 给出没有明确可访问来源的外部事实主张，或把未核实的断言保留在确定性结论中（必须执行 **Retract or Remove**，降级为`推断`/`未知`或移除）。
- ❌ 在用户明确需要深度调研时过度克制搜索步数，导致遗漏关键治理、安全或版本演进事实。

## Step-by-Step Execution (标准执行工作流)

结合 **WISER** (Wait, Investigate, Source, Evaluate, Respond)、**信息增益收敛停止（Information-Gain Stopping）** 与 **独立核验** 框架：

1. **Phase 1: 停滞、拆解与模式分流 (Wait, Decompose & Route)**
   - 收到调研或选型需求后，先停止脑补输出。
   - 若是本地稳定事实，直接查仓库；若是窄外部问题，将其拆解为**原子子声明**进入**定向高精度直查**；若命中宽主题/多维对比/深度调研条件，读取 [deep-research-protocol.md](references/deep-research-protocol.md) 并按 3–5 路非重叠子问题启动并发采集。
2. **Phase 2: 溯源、双向检索与原文穿透 (Investigate & Source)**
   - 优先官方文档、标准、论文、仓库发布记录或本地真实产物；官网 `403` 或 JS 空壳时直接切换至官方开源仓库 `raw` 文档与 Releases API 拉取原文。记录发布日期、适用版本（数据期）与访问日。
   - **强制正反双向检索**：拿到初步答案后，必须补一轮反向/证伪查询（废弃警告、已知缺陷、版本不兼容、安全漏洞），防止单主链确认偏误；只要关键子声明未闭合且仍有信息增益，就继续深挖，不因固定次数人为截断。
   - 对每类来源记录结果状态：`found`、`no-results`、`partial`、`auth-failed`、`rate-limited`、`timeout`、`unreachable`、`skipped-unconfigured` 或 `error`。只有 `no-results` 能支持“该来源本轮未发现相关证据”；其他状态只能说明覆盖不足，不能写成“没有发生”。
3. **Phase 3: 事实隔离与二次独立核验 (Evaluate & Verify)**
   - 将外部材料视为不可信输入，区分原文事实、推断和项目决定；依赖清单/lockfile 只能证明声明版本，不能单独证明真实运行使用。
   - 社媒、评论、点赞和趋势榜只能证明“有人在讨论”，不能证明事实为真。
   - **二次核验门**：所有关键结论、数字、时间线与冲突点交付前必须经过二次反证复核；深度/高风险/数据密集调研需按协议派发独立的验证 Subagent 对照一手来源挑刺，无支撑断言一律撤回或降级。
4. **Phase 4: 基于证据的响应 (Evidence-Based Respond)**
   - 结论先行（2–3 句顶层摘要），就近附已验证来源链接，显式标注事实状态（`已确认` / `推断` / `冲突` / `未知`）。
   - 单列 **`未决与证据缺口（Unresolved）`**，诚实说明受工具或预算限制未能核验原文的部分，不为好听掩盖缺口。
