[Trace: Guyue/FrontendExpert] 识别产品类型、现有设计系统、技术栈与验证视口

## 1. 场景定位与复用边界

- **产品类型**：B2B 运维后台（工作区效率与操作稳定性优先，不使用营销型动效或装饰性视觉）。
- **技术栈与复用边界（基于用户提供前提，未核验实际仓库代码）**：沿用现有 React 技术栈、已有表单组件与 `toast` 通知入口，不新增外部状态库、UI 框架或第二套表单/Toast 组件。
- **接口适配说明**：以下关键代码片段中的 `FormField`、`TextInput`、`Button`、`toast` 均为现有组件接口的适配占位，实际接入时须替换为仓库内真实导出与 Props 签名。

## 2. 核心设计方案

### 2.1 错误不泄露账号是否存在（安全与体验边界）

- **统一错误文案**：无论后端返回“账号不存在”或“密码错误”，前端对认证失败统一展示中性提示（例如：`账号或密码错误，请检查后重试`），禁止根据不同错误码渲染“该账号未注册”或“密码错误”。
- **错误状态分层**：
  - **表单内联错误摘要（主通道）**：在表单顶部或提交按钮上方渲染可访问的错误提示区（`role="alert"` + `tabIndex={-1}`），登录失败后由前端将焦点移至该摘要或清空后的密码输入框，确保键盘与读屏用户立即感知。
  - **现有 `toast` 复用（辅助反馈）**：仅用于瞬时状态提醒（如网络超时、服务不可用 `503`），不单独依赖会自消失的 `toast` 承载表单校验或认证失败信息。
- **前后端安全边界声明**：前端的错误文案脱敏、提交按钮禁用、失败后清空密码及限流倒计时提示，**仅用于防误触与交互引导，不构成安全控制**；防枚举（统一响应时间/状态码）、频率限制（Rate Limiting）、账号锁定与审计日志必须由后端认证接口强制执行。

### 2.2 状态机与防重复提交

覆盖 4 类必要交互状态：
1. **Idle（初始/可输入）**：正常可提交，错误区隐藏。
2. **Submitting（加载中）**：提交按钮进入 loading 态并设置 `disabled` 与 `aria-busy="true"`，防止双击或键盘连续 `Enter` 重复提交。
3. **AuthError / RateLimited（失败/限流）**：
   - `401`（认证失败）：展示统一脱敏文案，清空密码字段并保留账号字段（减少运维重复输入成本），将焦点移至错误摘要或密码框。
   - `429`（后端触发限流）：依据后端返回的 `retryAfterSeconds` 展示等待提示与倒计时，避免无效重试。
   - 网络/服务异常（`5xx`/超时）：复用已有 `toast.error` 提示“服务暂时不可用，请稍后重试”，同时保留内联重试引导。

### 2.3 键盘可访问性（WCAG 2.2 AA）

- 使用原生 `<form onSubmit={...} noValidate>`，支持任意输入框内按 `Enter` 提交。
- 所有输入框绑定唯一 `<label htmlFor>`、错误态设置 `aria-invalid` 与 `aria-describedby` 关联内联提示。
- 密码可见性切换按钮（若存在）使用原生 `<button type="button">`，提供明确 `aria-label`（如 `显示密码` / `隐藏密码`）与 `aria-pressed`。
- 交互控件保留清晰 `:focus-visible` 轮廓（`>= 2px`、对比度 `>= 3:1`），点击热区 `>= 24×24 CSS px`（移动端建议 `>= 44×44px`），文本与背景对比度 `>= 4.5:1`。

### 2.4 移动端不溢出（响应式与长文本保护）

- 登录容器使用 `width: 100%; max-width: 400px; box-sizing: border-box; padding-inline: 16px;`，避免固定宽度撑破 `320px`/`390px` 视口。
- 表单内部采用单列纵向流式布局（`display: flex; flex-direction: column; gap: 16px;`），子项设置 `min-width: 0`，错误提示与超长账号文本设置 `overflow-wrap: anywhere`，确保零横向滚动（`scrollWidth <= innerWidth`）。
- 编程聚焦的错误摘要区设置 `scroll-margin-top`（如 `24px`），避免在移动端软键盘弹出或存在吸顶页头时被遮挡。

## 3. 关键代码片段

### 3.1 统一错误映射与安全边界（`loginErrorMapper.ts`）

```ts
export type LoginErrorView = {
  inlineMessage: string;
  shouldUseToast: boolean;
  retryAfterSeconds?: number;
  clearPassword: boolean;
};

/**
 * 将后端错误映射为前端展示状态。
 * 约定：所有认证失败（无论账号不存在或密码错误）统一返回中性文案，不在前端暴露枚举线索。
 * 真实防枚举、限流与锁定必须由后端强制执行。
 */
export function mapLoginError(status: number, retryAfterSeconds?: number): LoginErrorView {
  if (status === 401 || status === 403) {
    return {
      inlineMessage: '账号或密码错误，请检查后重试。',
      shouldUseToast: false,
      clearPassword: true,
    };
  }

  if (status === 429) {
    const waitTip = retryAfterSeconds ? `请在 ${retryAfterSeconds} 秒后重试。` : '请稍后再试。';
    return {
      inlineMessage: `尝试次数过多，${waitTip}`,
      shouldUseToast: false,
      retryAfterSeconds,
      clearPassword: true,
    };
  }

  return {
    inlineMessage: '登录服务暂时不可用，请检查网络或稍后重试。',
    shouldUseToast: true,
    clearPassword: false,
  };
}
```

### 3.2 登录表单失败处理与焦点管理（`OpsLoginForm.tsx`）

```tsx
import React, { useEffect, useRef, useState } from 'react';
// 复用项目已有组件与 toast，不重复实现底层控件
import { Form, FormField, TextInput, Button } from '@/components/ui/form';
import { toast } from '@/components/ui/toast';
import { mapLoginError } from './loginErrorMapper';

type LoginProps = {
  onAuthenticate: (payload: { account: string; password: string }) => Promise<void>;
};

export function OpsLoginForm({ onAuthenticate }: LoginProps) {
  const [account, setAccount] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState(0);

  const errorBannerRef = useRef<HTMLDivElement>(null);
  const accountInputRef = useRef<HTMLInputElement>(null);
  const passwordInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = window.setInterval(() => {
      setCooldown((prev) => (prev <= 1 ? 0 : prev - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [cooldown]);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (submitting || cooldown > 0) return;

    const trimmedAccount = account.trim();
    if (!trimmedAccount || !password) {
      setErrorMessage('请输入账号和密码。');
      if (!trimmedAccount) {
        accountInputRef.current?.focus();
      } else {
        passwordInputRef.current?.focus();
      }
      return;
    }

    setSubmitting(true);
    setErrorMessage(null);

    try {
      await onAuthenticate({ account: trimmedAccount, password });
    } catch (err: unknown) {
      const status = typeof err === 'object' && err !== null && 'status' in err
        ? Number((err as { status: number }).status)
        : 500;
      const retryAfter = typeof err === 'object' && err !== null && 'retryAfterSeconds' in err
        ? Number((err as { retryAfterSeconds?: number }).retryAfterSeconds)
        : undefined;

      const mapped = mapLoginError(status, retryAfter);
      setErrorMessage(mapped.inlineMessage);

      if (mapped.clearPassword) {
        setPassword('');
      }
      if (mapped.retryAfterSeconds && mapped.retryAfterSeconds > 0) {
        setCooldown(mapped.retryAfterSeconds);
      }
      if (mapped.shouldUseToast) {
        toast.error(mapped.inlineMessage);
      }

      // 下一帧将键盘焦点移至内联错误摘要，确保读屏与键盘用户即时感知
      requestAnimationFrame(() => {
        errorBannerRef.current?.focus();
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="ops-login-shell">
      <Form onSubmit={handleSubmit} noValidate aria-busy={submitting}>
        {errorMessage && (
          <div
            ref={errorBannerRef}
            role="alert"
            tabIndex={-1}
            className="ops-login-error-banner"
          >
            {errorMessage}
          </div>
        )}

        <FormField label="运维账号" htmlFor="ops-account">
          <TextInput
            ref={accountInputRef}
            id="ops-account"
            name="username"
            type="text"
            autoComplete="username"
            value={account}
            onChange={(e) => setAccount(e.target.value)}
            aria-invalid={Boolean(errorMessage && !account.trim())}
            disabled={submitting}
          />
        </FormField>

        <FormField label="登录密码" htmlFor="ops-password">
          <TextInput
            ref={passwordInputRef}
            id="ops-password"
            name="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            aria-invalid={Boolean(errorMessage)}
            disabled={submitting}
          />
        </FormField>

        <Button
          type="submit"
          loading={submitting}
          disabled={submitting || cooldown > 0}
          className="ops-login-submit"
        >
          {cooldown > 0 ? `请 ${cooldown} 秒后重试` : submitting ? '登录中...' : '登录'}
        </Button>
      </Form>
    </main>
  );
}
```

### 3.3 移动端防溢出与焦点样式约束（`ops-login.css`）

```css
.ops-login-shell {
  width: 100%;
  max-width: 400px;
  margin-inline: auto;
  padding: 24px 16px;
  box-sizing: border-box;
}

.ops-login-error-banner {
  min-width: 0;
  padding: 12px;
  border: 1px solid var(--status-danger, #c62828);
  border-radius: 6px;
  overflow-wrap: anywhere;
  scroll-margin-top: 24px;
}

.ops-login-error-banner:focus-visible,
.ops-login-submit:focus-visible {
  outline: 2px solid var(--accent-primary, #1d4ed8);
  outline-offset: 2px;
}

.ops-login-submit {
  width: 100%;
  min-height: 44px;
}
```

## 4. 验证边界说明

- 本次仅输出设计方案与关键代码片段，未修改仓库文件，也未对真实仓库组件进行静态检查（`ui_audit.py`）或浏览器多视口（`1440×900`、`390×844`、`320×568`）与无障碍树实测；落地合入后需补充上述验收。
