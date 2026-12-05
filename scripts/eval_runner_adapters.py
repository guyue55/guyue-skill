#!/usr/bin/env python3
"""跨运行时能力评测适配器：支持 Claude / Gemini / Codex CLI、OpenAI 兼容 API 与通用提示词包模式。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path


SUPPORTED_RUNNERS = ("auto", "claude", "gemini", "codex", "openai-api", "prompt-pack")


def _decode_stream(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _probe_cli_version(binary: str, version_args: list[str] | None = None) -> tuple[bool, str]:
    """探测本地 CLI 是否真实可执行（不仅存在于 PATH，还需能正常返回版本信息）。"""
    resolved = shutil.which(binary) if os.path.sep not in binary else binary
    if not resolved:
        return False, f"{binary} not found in PATH"
    args = [resolved, *(version_args or ["--version"])]
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except OSError as exc:
        return False, str(exc)
    except subprocess.TimeoutExpired:
        return False, "version check timed out"
    output = (proc.stdout or proc.stderr or "").strip()
    if proc.returncode != 0:
        return False, output or f"exit code {proc.returncode}"
    return True, output.splitlines()[0] if output else resolved


def detect_available_runner(
    preferred: str = "auto",
    codex_bin: str = "codex",
    claude_bin: str = "claude",
    gemini_bin: str = "gemini",
) -> tuple[str, str, str]:
    """按优先级解析可用评测运行器，返回 (runner_name, runtime_kind, version_or_reason)。"""
    if preferred != "auto":
        if preferred == "prompt-pack":
            return "prompt-pack", "host-isolated-subagent", "prompt-pack-v1"
        if preferred == "openai-api":
            if os.getenv("OPENAI_API_KEY"):
                base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
                return "openai-api", "openai-compat-api", base
            raise SystemExit("openai-api runner requires OPENAI_API_KEY")
        if preferred == "claude":
            ok, info = _probe_cli_version(claude_bin)
            if ok:
                return "claude", "cli-headless", info
            raise SystemExit(f"claude runner unavailable: {info}")
        if preferred == "gemini":
            ok, info = _probe_cli_version(gemini_bin)
            if ok:
                return "gemini", "cli-headless", info
            raise SystemExit(f"gemini runner unavailable: {info}")
        if preferred == "codex":
            ok, info = _probe_cli_version(codex_bin)
            if ok:
                return "codex", "cli-headless", info
            raise SystemExit(f"codex runner unavailable: {info}")
        raise SystemExit(f"unsupported runner: {preferred}")

    # auto 模式按本机可用性依次探测：claude -> gemini -> codex -> openai-api
    for name, binary in (("claude", claude_bin), ("gemini", gemini_bin), ("codex", codex_bin)):
        ok, info = _probe_cli_version(binary)
        if ok:
            return name, "cli-headless", info
    if os.getenv("OPENAI_API_KEY"):
        return "openai-api", "openai-compat-api", os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    raise SystemExit(
        "未检测到可用的无头 CLI（claude / gemini / codex）或 OPENAI_API_KEY；"
        "请改用 `--runner prompt-pack` 导出通用提示词包，在当前宿主内通过隔离 Subagent/新会话完成评测并 `--ingest-dir` 入账。"
    )


def _extract_claude_text(raw: str) -> tuple[str, dict[str, object]]:
    """解析 claude -p --output-format json 输出。"""
    text = raw.strip()
    if not text:
        return "", {}
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return text, {}
    if isinstance(payload, dict):
        result_text = str(payload.get("result") or payload.get("text") or "").strip()
        usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
        return result_text or text, usage
    return text, {}


def _extract_gemini_text(raw: str) -> tuple[str, dict[str, object]]:
    """解析 gemini --output-format json 输出。"""
    text = raw.strip()
    if not text:
        return "", {}
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return text, {}
    if isinstance(payload, dict):
        response_text = str(payload.get("response") or payload.get("result") or "").strip()
        stats = payload.get("stats") if isinstance(payload.get("stats"), dict) else {}
        return response_text or text, stats
    return text, {}


def run_prompt_with_adapter(
    *,
    runner: str,
    prompt: str,
    root: Path,
    timeout: int,
    model: str | None = None,
    skill_context_path: Path | None = None,
    claude_bin: str = "claude",
    gemini_bin: str = "gemini",
) -> dict[str, object]:
    """使用非 Codex 通用后端（claude / gemini / openai-api）执行单次只读评测。"""
    started_at = time.monotonic()
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    if runner == "claude":
        command = [
            claude_bin,
            "-p",
            prompt,
            "--output-format",
            "json",
            "--permission-mode",
            "plan",
        ]
        if model:
            command.extend(["--model", model])
        try:
            proc = subprocess.run(
                command, cwd=root, env=env, capture_output=True, text=True, check=False, timeout=timeout
            )
            exit_code, timed_out = proc.returncode, False
            stdout, stderr = proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as err:
            stdout, stderr = _decode_stream(err.stdout), _decode_stream(err.stderr)
            exit_code, timed_out = 124, True
        final_text, usage = _extract_claude_text(stdout)
        diag = "" if (exit_code == 0 and final_text) else (stderr or stdout)[-600:].strip()
        return {
            "exit_code": exit_code,
            "timed_out": timed_out,
            "duration_seconds": round(time.monotonic() - started_at, 3),
            "commands": [],
            "messages": [final_text] if final_text else [],
            "final_message": final_text,
            "usage": usage,
            "failure_diagnostic": diag,
            "raw": stdout + stderr,
        }

    if runner == "gemini":
        command = [gemini_bin, "-p", prompt, "--output-format", "json"]
        if model:
            command.extend(["--model", model])
        try:
            proc = subprocess.run(
                command, cwd=root, env=env, capture_output=True, text=True, check=False, timeout=timeout
            )
            exit_code, timed_out = proc.returncode, False
            stdout, stderr = proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as err:
            stdout, stderr = _decode_stream(err.stdout), _decode_stream(err.stderr)
            exit_code, timed_out = 124, True
        final_text, usage = _extract_gemini_text(stdout)
        diag = "" if (exit_code == 0 and final_text) else (stderr or stdout)[-600:].strip()
        return {
            "exit_code": exit_code,
            "timed_out": timed_out,
            "duration_seconds": round(time.monotonic() - started_at, 3),
            "commands": [],
            "messages": [final_text] if final_text else [],
            "final_message": final_text,
            "usage": usage,
            "failure_diagnostic": diag,
            "raw": stdout + stderr,
        }

    if runner == "openai-api":
        api_key = os.getenv("OPENAI_API_KEY", "")
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        target_model = model or os.getenv("GUYUE_EVAL_MODEL", "gpt-4o-mini")
        system_parts = ["You are executing a read-only skill evaluation. Follow all instructions strictly."]
        if skill_context_path and skill_context_path.is_file():
            system_parts.append(
                f"Target Skill ({skill_context_path.name}):\n{skill_context_path.read_text(encoding='utf-8')}"
            )
        body = json.dumps(
            {
                "model": target_model,
                "messages": [
                    {"role": "system", "content": "\n\n".join(system_parts)},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                resp_data = json.loads(resp.read().decode("utf-8"))
            final_text = str(resp_data["choices"][0]["message"]["content"]).strip()
            usage = resp_data.get("usage", {})
            return {
                "exit_code": 0,
                "timed_out": False,
                "duration_seconds": round(time.monotonic() - started_at, 3),
                "commands": [],
                "messages": [final_text] if final_text else [],
                "final_message": final_text,
                "usage": usage,
                "failure_diagnostic": "",
                "raw": json.dumps(resp_data, ensure_ascii=False),
            }
        except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError) as exc:
            return {
                "exit_code": 1,
                "timed_out": False,
                "duration_seconds": round(time.monotonic() - started_at, 3),
                "commands": [],
                "messages": [],
                "final_message": "",
                "usage": {},
                "failure_diagnostic": str(exc),
                "raw": str(exc),
            }

    raise ValueError(f"Unsupported adapter runner: {runner}")
