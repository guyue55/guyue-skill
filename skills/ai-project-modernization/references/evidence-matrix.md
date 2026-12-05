# 来源与蒸馏边界

观察日期：2026-11-05。此表为来源记录，不是依赖锁定、最新版本声明或全产品验收。

| 来源 | 已观察内容 | 采用及限制 |
| --- | --- | --- |
| [MCP 规范发布说明 2026-07-28](https://blog.modelcontextprotocol.io/posts/2026-07-28/) 与 [架构规范](https://modelcontextprotocol.io/specification/2026-07-28/architecture) | 官方发布说明确认 2026-07-28 为新规范版本；协议核心转向无会话请求/响应，新增 MRTR、HTTP 路由头、可缓存列表响应和正式扩展框架 | 不把 2025-11-25 规范当作当前版本；升级前逐项评估破坏性变化和 SDK 兼容性。MCP host/client/server 是协议角色，不推导 AI 或服务部署位置 |
| [MCP 授权规范 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)、[stdio 传输规范](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) 与 [版本发布说明](https://blog.modelcontextprotocol.io/posts/2026-07-28/) | 授权规范明确仅定义 HTTP-based transports；授权可选。HTTP 实现支持授权时 SHOULD 遵循该规范；STDIO SHOULD NOT 遵循该 OAuth 规范，而应从环境获取凭证。发布说明记录 `iss` 验证、令牌绑定签发方、CIMD 优先及 DCR 弃用但保留兼容 | 按传输分别设计：远程 HTTP 依规范实现 OAuth 资源服务器／客户端流程；本地 STDIO 从宿主环境或受保护的本地凭证提供者取凭证，并落实最小暴露、日志脱敏与进程边界。不得把“STDIO 不走该 OAuth 规范”误读为“STDIO 无需认证或安全控制”；发布说明不替代逐条实现规范和互操作测试 |
| [AG-UI](https://docs.ag-ui.com/introduction) | 用户界面与 Agent 事件交互 | 候选事件层，不强制 AG-UI 或 CopilotKit |
| [OpenAI function calling](https://developers.openai.com/api/docs/guides/function-calling) | schema、执行循环、工具集控制 | 不依赖页面模型名或固定数量 |
| [Anthropic tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) | 直接访问 403，正文未核实 | 不当作已读证据，实施前补官方核验及测试 |
| 本地通用办公模板，提交 3c8dfaf | 定向读 config.py、toolsets.py、assistant-transport.js | 配置、工具分组、断线语义；未验证全项目或部署 |
| 本地媒体项目，提交 5b8c654c | 定向读 web/src/services/api/agent-assistant.ts | 同源代理、不可用原因与活动展示；未读全部模型实现 |
| 用户提供的本会话记录 | 配置、参数、部署与 UI 失败反馈 | 场景种子，非独立运行证据；不复制品牌、业务与原始日志 |

本轮未声称审阅全部历史会话、所有下载仓库或参考项目全部源码。参考仅蒸馏方法，不复制业务字段、客户品牌和私密配置。外部网页可变化，采用依赖前重新核验版本、许可证与运行证据。

共享服务授权不意味着所有项目必须服务端部署；只读常驻/写入按需只是可验证候选。协议、检索和助手形态均由目标项目决定。


## 本次制作校验（2026-11-05）

- Doctor：必需依赖就绪；可选依赖提示未作为安装授权。
- `python3 scripts/run_eval.py`：134 个提示词、89 个行为契约；确定性路由 89/89、能力路由 134/134；required action execution 0/89（该项需独立活体证据）。
- `python3 scripts/check_capability_chain.py`：能力路由 134/134、协作 12/12、内部触发 479/479、外部候选 41/41、易误触发反例 246/246。脚本同时报告全仓实时激活和输出质量证据过期／不完整；这些警告不是本技能行为回放通过。
- `python3 scripts/doctor.py`：必需依赖就绪；可选依赖来源未验证或未安装，均未作为安装授权或阻塞。
- 技能目录 Markdown 本地链接扫描通过；相关 JSON 解析与格式检查通过；`git diff --check` 通过。上述检查只覆盖结构与格式，不证明行为质量或运行时激活。
- 尚未做真实模型激活、独立留出场景行为回放、跨项目部署或收益验收；以上只证明路由、依赖探针和结构性检查，不能将本技能标为生产验证完成。
- `python3 scripts/ci_validate_skills.py` 未通过：失败点为 Guyue showcase 首次运行证明。`python3 scripts/try_guyue.py --json` 指向发布载荷不完整：当前工作树修改导致旧 `release-payload.lock.json` 哈希不匹配，且新技能尚未列入锁文件。这是未进入发布准备造成的门禁失败，不等同于技能路由评测失败；本轮不重建发布锁、不伪装成已发布载荷。若进入发布流程，须在完整最终候选上按仓库流程重建锁并重新执行发布门禁。
- 保留另一会话已有 skill-crafting 改动；未安装、提交、推送或发布。本次校验快照不替代后续当前状态核验。
