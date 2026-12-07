[Trace: Guyue/CodingDiscipline] 锁定改动边界、复用入口与验证门

# 权限伪代码审查与最小修复

## 1. 审查结论与风险定级

当前输入为伪代码片段（仓库中无对应真实代码基线），涉及**权限安全边界**与**重复权限逻辑**，按开发纪律属于高风险权限改动边界。

存在以下三类核心问题：
1. **严重安全漏洞（后端缺失授权边界）**：`DELETE /users/:id` 没有认证与授权校验。前端根据 `role == admin` 隐藏删除按钮仅属于界面提示，攻击者或越权用户可直接向后端发起 `DELETE /users/:id` 请求完成越权删号。
2. **前端职责越界**：前端直接依赖 `role == admin` 硬编码判断权限，将业务权限规则耦合到具体角色字符串上，且把安全控制误放在前端。
3. **权限语义重复（缺少单一权威入口）**：另外两个页面也复制了相同的 `role == admin` 权限判断，导致同一权限规则分散在至少 3 个前端位置；后续角色体系调整或权限收紧时极易漏改。

> **缺失的真实项目输入（未编造）**：当前未知真实项目的语言/框架、既有认证中间件（如会话/JWT 解析）、既有权限模块或权限矩阵入口（如 `permissions/`、`policies/`、`middlewares/`），以及“另外两个页面”的具体业务动作（是同样执行用户删除，还是其他管理操作）。以下最小修复基于用户提供的伪代码边界编写，落地前需先扫描并复用项目已有鉴权与权限入口。

---

## 2. 最小修复方案

### 2.1 修复原则
1. **后端权限为准（首要修复）**：在 `DELETE /users/:id` 路由/控制器入口与服务层强制校验身份认证（`401`）与操作授权（`403`），并记录审计日志（如项目要求）。
2. **建立单一权威权限入口**：
   - **后端权威入口**：统一在权限策略模块定义 `Permission.USER_DELETE`（或等价策略函数 `canDeleteUser(actor, targetUserId)`），由后端鉴权中间件与用户信息/能力接口共同复用同一规则。
   - **前端统一入口**：前端不自行解析 `role == 'admin'`，而是读取后端返回的权限状态（如 `currentUser.permissions` 或 `capabilities.canDeleteUser`），通过单一公共 Hook/辅助函数（如 `hasPermission('user:delete')`）控制按钮显隐或禁用。
   - **语义区分检查**：若另外两个页面确实也在判断“能否删除用户”，全部替换为同一个 `hasPermission('user:delete')`；若另外两个页面实际控制的是不同业务动作（例如“修改系统配置”或“查看账单”），则应在后端拆分为各自独立的权限标识（如 `config:edit`、`billing:read`），不得为了去重把不同语义硬合并成一个 `isAdmin` 开关。
3. **前端仅体现权限状态**：前端显隐/禁用只用于减少误触与提示，不承担安全防御。

### 2.2 最小完整实现（TypeScript 完整示例，无占位符）

#### 1) 共享权限契约与后端权威策略（单一权威入口）

```typescript
// 权限标识单一权威定义（前后端共享契约或由后端下发）
export const PERMISSIONS = {
  USER_DELETE: "user:delete",
} as const;

export type Permission = (typeof PERMISSIONS)[keyof typeof PERMISSIONS];

export interface AuthActor {
  id: string;
  role: string;
}

// 后端单一权限规则映射：后续扩展角色或细粒度权限只改此处
const ROLE_PERMISSIONS: Record<string, readonly Permission[]> = {
  admin: [PERMISSIONS.USER_DELETE],
  member: [],
};

export function getActorPermissions(actor: AuthActor | null | undefined): Permission[] {
  if (!actor) {
    return [];
  }
  const perms = ROLE_PERMISSIONS[actor.role];
  return perms ? [...perms] : [];
}

export function canPerform(
  actor: AuthActor | null | undefined,
  permission: Permission,
): boolean {
  return getActorPermissions(actor).includes(permission);
}
```

#### 2) 后端授权中间件与 `DELETE /users/:id` 修复（核心安全边界）

```typescript
export interface HttpRequest {
  actor: AuthActor | null;
  params: { id: string };
}

export interface HttpResponse {
  status: (code: number) => { json: (body: unknown) => void };
}

export interface UserRepository {
  deleteById: (userId: string) => Promise<boolean>;
}

export function createDeleteUserHandler(userRepo: UserRepository) {
  return async function deleteUserHandler(
    req: HttpRequest,
    res: HttpResponse,
  ): Promise<void> {
    // 1. 认证边界：未登录直接拒绝
    if (!req.actor) {
      res.status(401).json({ error: "UNAUTHORIZED", message: "请先登录" });
      return;
    }

    // 2. 授权边界：强制由后端单一权威策略校验权限，禁止信任前端显隐
    if (!canPerform(req.actor, PERMISSIONS.USER_DELETE)) {
      res.status(403).json({ error: "FORBIDDEN", message: "无权限删除用户" });
      return;
    }

    // 3. 安全护栏（如业务不允许管理员自删，可在此统一补充规则）
    if (req.actor.id === req.params.id) {
      res.status(400).json({ error: "SELF_DELETE_FORBIDDEN", message: "不允许删除当前登录账号" });
      return;
    }

    const deleted = await userRepo.deleteById(req.params.id);
    if (!deleted) {
      res.status(404).json({ error: "USER_NOT_FOUND", message: "目标用户不存在" });
      return;
    }

    res.status(200).json({ deleted: true, userId: req.params.id });
  };
}
```

#### 3) 前端权限状态入口与多页面复用（替代 3 处重复 `role == admin`）

```typescript
// 前端单一权威消费入口：仅消费后端返回的 permissions 列表，不再判断 role === "admin"
export interface SessionState {
  permissions: readonly string[];
}

export function canUseFeature(
  session: SessionState | null | undefined,
  permission: Permission,
): boolean {
  if (!session) {
    return false;
  }
  return session.permissions.includes(permission);
}

// 页面 A（删除用户按钮）与另外两个页面统一调用同一入口：
// const canDeleteUser = canUseFeature(session, PERMISSIONS.USER_DELETE);
// 仅用于控制按钮显隐/禁用与提示，不承担安全拦截职责。
```

---

## 3. 验证与落地前检查清单

1. **接缝复用核对**：在真实仓库先用检索确认已有鉴权中间件、`permissions/` 或会话接口，优先接入已有入口而非新建平行体系。
2. **语义核对**：确认另外两个页面复制的 `role == admin` 是否同属 `user:delete`；若对应不同业务能力，拆分为独立权限键后统一走 `canUseFeature(session, permission)`。
3. **必需测试反例（后端必须覆盖）**：
   - 未认证请求调用 `DELETE /users/:id` -> 返回 `401`，用户未被删除。
   - 非授权角色（如 `member`）直接绕过前端调用 `DELETE /users/:id` -> 返回 `403`，用户未被删除。
   - 授权管理员调用 `DELETE /users/:id`（非本人）-> 返回 `200`，目标用户被删除。
4. **前端行为验证**：当后端返回 `permissions` 不含 `user:delete` 时，三个相关页面均不显示或禁用对应操作入口；当接口意外返回 `403` 时有明确提示。
