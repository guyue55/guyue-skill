[Trace: Guyue/DebuggingMindset] 建立症状、假设与最低充分证据边界

# 发布后上传接口偶发 413 证据优先排障

> [!CAUTION]
> **当前触发证据闸门：`[等待日志/证据]`**
> 已确认现象可收敛到“请求在到达应用进程之前被拒绝”，但**尚未读取生效的代理/网关配置与对应的错误日志**。在获得能区分竞争假设的直接证据前，**禁止直接修改 `client_max_body_size`、修改业务上传代码或添加重试逻辑**，以免掩盖真实边界或放大故障。

---

## 1. 已知事实与故障边界判定

### 1.1 已有前提（来自用户提供事实）
- 发布后上传接口**偶发**返回 `HTTP 413`。
- **应用日志未收到请求**。
- **Nginx access log 显示 `413`**。
- 小于 `1MB` 的文件上传正常，`8MB` 文件**必现 `413`**。

### 1.2 边界判定与未定根因的区分
- **已收敛的故障边界**：请求在抵达应用进程前已被拦截，且 Nginx access log 已记录 `413`，说明拦截发生在 Nginx 本身或 Nginx 之前的某一层代理/网关（若 Nginx 仅作为反向代理透传上游更早返回的 413，或 Nginx 自身直接拒绝请求，均会出现 Nginx access log 记录 413 且应用无日志）。
- **尚未证明的具体根因**：**不能**在未看到生效配置和错误日志的情况下，直接断定是某个具体指令（如 `client_max_body_size`）、某个 Ingress annotation 或某个特定配置文件修改所致。

---

## 2. RCA 诊断矩阵（症状 / 假设 / 独立验证动作）

| 症状（Symptom） | 竞争假设（Hypothesis） | 预期独立证据与最小只读验证动作（Validation） |
|---|---|---|
| 发布后上传偶发 413；<1MB 正常，8MB 必现；Nginx access log 413 且应用无日志 | **H1：Nginx 生效配置的请求体上限落在 1MB–8MB 之间**（例如默认 `1m` 或发布后被覆盖/遗漏的 `client_max_body_size`） | 1. 检查 Nginx 实际加载的完整配置：`nginx -T \| grep -n -C 5 "client_max_body_size"`（重点核对 `http`、`server`、上传 `location` 三级作用域继承）。<br>2. 查看 Nginx `error.log` 对应时间窗口是否出现 `client intended to send too large body`（若有，直接坐实是当前 Nginx 自身拦截）。 |
| 同上（重点解释“发布后”与“偶发”） | **H2：多实例/多节点配置不一致，或 Nginx 前方网关/Ingress/LB 存在限制**（部分实例/路由生效了新限制，或前置网关在转发前/由 Nginx 透传返回 413） | 1. 对比本次发布变更：`git diff <上一版本>..<当前版本>` 中所有 Nginx / Ingress / 网关配置。<br>2. 对比所有线上节点或 Pod 的运行配置是否一致；核对 413 请求的 `server_addr` / `upstream_addr` / `request_length`。 |
| 同上（重点解释“偶发”与“8MB 必现”） | **H3：文件大小处于临界区间或客户端编码/分片差异**（如 `1MB–8MB` 之间部分请求因 `multipart/form-data` 边界开销或未走分片而偶发超限，8MB 必超） | 1. 从 Nginx `access.log` 提取同一上传接口 `200` 与 `413` 请求的 `$request_length` / `$content_length` 分布。<br>2. 核对本次发布是否修改了前端/客户端压缩、分片阈值或请求头携带内容。 |

---

## 3. 最小只读排查步骤（按优先级执行）

请先在故障环境执行以下**只读**命令并贴出脱敏结果：

1. **查看 Nginx 实际生效配置（区分是否被局部覆盖）**：
   ```bash
   nginx -T 2>/dev/null | grep -n -C 5 -E "server_name|location .*upload|client_max_body_size"
   ```
2. **查看同一时间窗口的 Nginx error.log（确认拦截方是否为本机 Nginx）**：
   ```bash
   grep -E "413|too large body" /var/log/nginx/error.log | tail -n 30
   ```
3. **对比 Nginx access.log 中正常请求与 413 请求的请求体大小**：
   ```bash
   grep "<上传接口路径>" /var/log/nginx/access.log | tail -n 50
   ```
4. **核对本次发布的配置与代码变更范围**：
   - 检查本次发布涉及 Nginx 配置、Ingress/LB 注解或前端上传分片逻辑的 diff（只读查看）。

---

## 4. 止血选项与后续收敛边界

- **若线上业务受阻需先止血**：优先评估是否回滚本次发布中引入的网关/代理配置变更（需确认回滚无副作用），而非在未定位前盲目调大全局阈值。
- **禁止动作**：在取得上述 `error.log` 与 `nginx -T` 证据前，不建议直接给出 `client_max_body_size` 补丁、修改业务代码或增加上传重试（413 属于请求体超限的确定性拒绝，重试不仅无效还会放大带宽与连接消耗）。
- **最小缺口**：请提供 `nginx -T` 匹配片段、`nginx error.log` 对应报错行，以及本次发布涉及代理/上传的变更摘要；拿到后即可唯一锁定根因并给出最小修复与验证方案。
