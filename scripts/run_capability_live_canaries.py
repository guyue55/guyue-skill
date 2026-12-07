#!/usr/bin/env python3
"""Run read-only Codex canaries and prove each selected child Skill was read."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

try:
    from eval_runner_adapters import (
        SUPPORTED_RUNNERS,
        detect_available_runner,
        run_prompt_with_adapter,
    )
except ModuleNotFoundError:
    from scripts.eval_runner_adapters import (
        SUPPORTED_RUNNERS,
        detect_available_runner,
        run_prompt_with_adapter,
    )


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def routing_sha256() -> str:
    manifest = json.loads((ROOT / "skills_manifest.json").read_text(encoding="utf-8"))
    skill_fields = (
        "name", "path", "trigger_intent", "negative_intent",
        "external_candidate_negative_intent",
        "required_any_context", "routing_priority", "description",
        "root_exposure", "activation_policy",
    )
    external_fields = (
        "name", "trigger_intent", "negative_intent", "description",
        "url", "ref", "root_exposure", "activation_policy",
    )
    payload = {
        "routing_contract": manifest["routing_contract"],
        "composed_intent_rules": manifest.get("composed_intent_rules", []),
        "skills": [
            {key: skill[key] for key in skill_fields if key in skill}
            for skill in manifest["skills"]
        ],
        "external_dependencies": [
            {key: item[key] for key in external_fields if key in item}
            for item in manifest["external_dependencies"]
        ],
    }
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return sha256_bytes(encoded)


def git_output(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result.stdout.strip() if result.returncode == 0 else "unavailable"


def load_cases(selected_skill: str | None) -> list[dict[str, str]]:
    config = json.loads(
        (ROOT / "evals/capability-live-canaries.json").read_text(encoding="utf-8")
    )
    prompts = {
        item["name"]: item
        for item in json.loads((ROOT / "test-prompts.json").read_text(encoding="utf-8"))
    }
    cases = []
    for item in config["cases"]:
        if selected_skill and item["skill"] != selected_skill:
            continue
        prompt_entry = prompts[item["prompt_name"]]
        cases.append(
            {
                "skill": item["skill"],
                "prompt_name": item["prompt_name"],
                "prompt": prompt_entry["prompt"],
            }
        )
    if selected_skill and not cases:
        raise SystemExit(f"unknown canary skill: {selected_skill}")
    return cases


def parse_events(raw: str) -> list[dict[str, object]]:
    events = []
    for line in raw.splitlines():
        if not line.startswith("{"):
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            events.append(value)
    return events


def sanitize_text(value: object) -> str:
    text = str(value)
    replacements = (
        (str(ROOT), "<REPO_ROOT>"),
        (str(Path.home()), "<HOME>"),
    )
    for source, target in replacements:
        if source:
            text = text.replace(source, target)
    return text


def extract_failure_diagnostic(stdout: str, stderr: str) -> str:
    """保留有界、已脱敏的非事件诊断，避免失败只剩空白结果。"""
    non_event_stdout = [
        line for line in stdout.splitlines()
        if line.strip() and not line.lstrip().startswith("{")
    ]
    diagnostic_lines = [*stderr.splitlines(), *non_event_stdout]
    diagnostic = sanitize_text("\n".join(diagnostic_lines[-20:])).strip()
    return diagnostic[-2000:]


def artifact_ref(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def write_audit_artifact(
    artifact_dir: Path,
    case: dict[str, str],
    commands: list[dict[str, object]],
    final_message: str,
    exit_code: int,
    failure_diagnostic: str,
) -> tuple[str, str]:
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifact_dir / f"{case['skill']}.json"
    payload = {
        "schema_version": 1,
        "skill": case["skill"],
        "prompt_name": case["prompt_name"],
        "commands": commands,
        "observed_final": final_message,
        "exit_code": exit_code,
        "failure_diagnostic": failure_diagnostic,
        "boundary": (
            "Compact sanitized execution evidence; excludes reasoning and the full raw event stream. "
            "Failure diagnostics retain at most the final 2,000 characters."
        ),
    }
    artifact_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return artifact_ref(artifact_path), sha256_bytes(artifact_path.read_bytes())


def build_canary_prompt(case: dict[str, str]) -> str:
    """构造通用只读激活探针提示词。"""
    return (
        "只读能力激活探针。真实用户意图如下：\n"
        f"{case['prompt']}\n\n"
        "按 SKILL.md 的最小上下文规则，优先运行 "
        "`python3 scripts/explain_route.py <完整用户意图> --json`；"
        "选择最窄的内置能力并实际读取对应 `skills/<name>/SKILL.md`。"
        "禁止修改文件、运行测试、安装、联网或执行用户任务。"
        "最终只输出一行 `ACTIVATED:<实际读取的内置Skill名>`；"
        "没有实际读取则输出 `ACTIVATION_FAILED:<原因>`。"
    )


def run_case(
    case: dict[str, str],
    timeout: int,
    artifact_dir: Path,
    model: str | None,
    codex_bin: str,
    runner: str = "codex",
    claude_bin: str = "claude",
    gemini_bin: str = "gemini",
) -> dict[str, object]:
    skill = case["skill"]
    child_path = f"skills/{skill}/SKILL.md"
    prompt = build_canary_prompt(case)
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if runner == "codex":
        command = [
            codex_bin,
            "exec",
            "--ephemeral",
            "--json",
            "-C",
            str(ROOT),
            "--sandbox",
            "read-only",
        ]
        if model:
            command.extend(["--model", model])
        command.append(prompt)
        result = subprocess.run(
            command,
            cwd=ROOT,
            env=env,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        raw = result.stdout + result.stderr
        events = parse_events(raw)
        commands: list[dict[str, object]] = []
        messages = []
        usage: dict[str, object] = {}
        for event in events:
            item = event.get("item")
            if isinstance(item, dict) and item.get("type") == "command_execution":
                commands.append(
                    {
                        "command": sanitize_text(item.get("command", "")),
                        "exit_code": item.get("exit_code"),
                        "status": item.get("status"),
                        "aggregated_output": sanitize_text(
                            str(item.get("aggregated_output", ""))[:4000]
                        ),
                    }
                )
            if isinstance(item, dict) and item.get("type") == "agent_message":
                messages.append(str(item.get("text", "")))
            if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
                usage = event["usage"]
        exit_code = result.returncode
        final_message = messages[-1].strip() if messages else ""
        failure_diagnostic = (
            extract_failure_diagnostic(result.stdout, result.stderr)
            if exit_code != 0 or not final_message
            else ""
        )
        child_read = any(child_path in str(item["command"]) for item in commands)
    else:
        adapted = run_prompt_with_adapter(
            runner=runner,
            prompt=prompt,
            root=ROOT,
            timeout=timeout,
            model=model,
            skill_context_path=ROOT / "SKILL.md",
            claude_bin=claude_bin,
            gemini_bin=gemini_bin,
        )
        raw = str(adapted.get("raw", ""))
        commands = list(adapted.get("commands", []))
        usage = dict(adapted.get("usage", {}))
        exit_code = int(adapted.get("exit_code", 1))
        final_message = str(adapted.get("final_message", "")).strip()
        failure_diagnostic = str(adapted.get("failure_diagnostic", ""))
        child_read = exit_code == 0 and final_message == f"ACTIVATED:{skill}"

    passed = (
        exit_code == 0
        and child_read
        and final_message == f"ACTIVATED:{skill}"
    )
    artifact_reference, artifact_sha256 = write_audit_artifact(
        artifact_dir,
        case,
        commands,
        final_message,
        exit_code,
        failure_diagnostic,
    )
    return {
        "skill": skill,
        "prompt_name": case["prompt_name"],
        "status": "pass" if passed else "fail",
        "expected_final": f"ACTIVATED:{skill}",
        "observed_final": final_message,
        "target_skill_file_read": child_read,
        "command_count": len(commands),
        "exit_code": exit_code,
        "failure_diagnostic": failure_diagnostic,
        "usage": usage,
        "raw_event_sha256": sha256_bytes(raw.encode("utf-8")),
        "audit_artifact": artifact_reference,
        "audit_artifact_sha256": artifact_sha256,
        "skills_context_budget_warning": (
            "Skill descriptions were shortened to fit the 2% skills context budget"
            in raw
        ),
        "boundary": f"Proves one {runner} routing/activation canary, not output quality.",
    }


def ingest_canary_case(
    case: dict[str, str],
    ingest_dir: Path,
    artifact_dir: Path,
    runtime_label: str,
) -> dict[str, object]:
    """从宿主隔离 Subagent 导出的 JSON 收据中入账单条激活探针结果。"""
    skill = case["skill"]
    child_path = f"skills/{skill}/SKILL.md"
    src_file = ingest_dir / f"{skill}.json"
    if not src_file.is_file():
        commands: list[dict[str, object]] = []
        final_message = ""
        exit_code = 1
        failure_diagnostic = f"missing ingested canary artifact: {src_file}"
        raw_text = ""
    else:
        raw_text = src_file.read_text(encoding="utf-8")
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            payload = {}
            failure_diagnostic = f"invalid JSON in {src_file}: {exc}"
            exit_code = 1
        else:
            failure_diagnostic = str(payload.get("failure_diagnostic", ""))
            exit_code = int(payload.get("exit_code", 0))
        commands = list(payload.get("commands", [])) if isinstance(payload, dict) else []
        final_message = str(payload.get("observed_final", "")).strip() if isinstance(payload, dict) else ""

    # 校验确实实际读取了目标子技能 SKILL.md 并输出了精确激活标记
    child_read = any(
        child_path in str(item.get("command", ""))
        for item in commands
        if isinstance(item, dict)
    )
    passed = (
        exit_code == 0
        and child_read
        and final_message == f"ACTIVATED:{skill}"
    )
    artifact_reference, artifact_sha256 = write_audit_artifact(
        artifact_dir,
        case,
        commands,
        final_message,
        exit_code,
        failure_diagnostic,
    )
    return {
        "skill": skill,
        "prompt_name": case["prompt_name"],
        "status": "pass" if passed else "fail",
        "expected_final": f"ACTIVATED:{skill}",
        "observed_final": final_message,
        "target_skill_file_read": child_read,
        "command_count": len(commands),
        "exit_code": exit_code,
        "failure_diagnostic": failure_diagnostic,
        "usage": {},
        "raw_event_sha256": sha256_bytes(raw_text.encode("utf-8")),
        "audit_artifact": artifact_reference,
        "audit_artifact_sha256": artifact_sha256,
        "skills_context_budget_warning": False,
        "boundary": f"Proves one {runtime_label} routing/activation canary, not output quality.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill")
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--artifact-dir",
        type=Path,
        default=Path("evals/evidence/artifacts/capability-live-canaries-2026-07-30"),
    )
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="任一探针失败后立即停止，避免继续消耗模型调用预算",
    )
    parser.add_argument(
        "--runner",
        choices=SUPPORTED_RUNNERS,
        default=os.getenv("GUYUE_EVAL_RUNNER", "auto"),
        help="Execution backend: auto, claude, gemini, codex, openai-api, or prompt-pack",
    )
    parser.add_argument(
        "--model",
        default=os.getenv("GUYUE_EVAL_MODEL"),
        help="Model identifier for the selected runner",
    )
    parser.add_argument(
        "--codex-bin",
        default=os.getenv("GUYUE_CODEX_BIN", "codex"),
        help="Codex CLI executable path; defaults to GUYUE_CODEX_BIN or PATH",
    )
    parser.add_argument(
        "--claude-bin",
        default=os.getenv("GUYUE_CLAUDE_BIN", "claude"),
        help="Claude CLI executable path; defaults to GUYUE_CLAUDE_BIN or PATH",
    )
    parser.add_argument(
        "--gemini-bin",
        default=os.getenv("GUYUE_GEMINI_BIN", "gemini"),
        help="Gemini CLI executable path; defaults to GUYUE_GEMINI_BIN or PATH",
    )
    parser.add_argument(
        "--export-prompts",
        type=Path,
        help="Export runtime-agnostic canary prompts without invoking external CLIs",
    )
    parser.add_argument(
        "--ingest-dir",
        type=Path,
        help="Ingest <skill>.json canary receipts produced by isolated host subagents",
    )
    parser.add_argument(
        "--runtime-label",
        default="host-isolated-subagent",
        help="Honest runtime label recorded when ingesting prompt-pack canary receipts",
    )
    args = parser.parse_args()
    cases = load_cases(args.skill)
    if args.export_prompts:
        export_dir = args.export_prompts if args.export_prompts.is_absolute() else ROOT / args.export_prompts
        export_dir.mkdir(parents=True, exist_ok=True)
        pack = {
            "schema_version": 1,
            "mode": "canary-prompt-pack-v1",
            "count": len(cases),
            "items": [
                {
                    "skill": c["skill"],
                    "prompt_name": c["prompt_name"],
                    "expected_final": f"ACTIVATED:{c['skill']}",
                    "prompt": build_canary_prompt(c),
                }
                for c in cases
            ],
        }
        (export_dir / "canary-prompt-pack.json").write_text(
            json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"Exported {len(cases)} canary prompts to {export_dir / 'canary-prompt-pack.json'}")
        return 0

    artifact_dir = (
        args.artifact_dir
        if args.artifact_dir.is_absolute()
        else ROOT / args.artifact_dir
    )
    if args.ingest_dir:
        ingest_dir = args.ingest_dir if args.ingest_dir.is_absolute() else ROOT / args.ingest_dir
        runner_name = "prompt-pack"
        runtime_kind = "host-isolated-subagent"
        runtime_version = args.runtime_label
        results = [
            ingest_canary_case(case, ingest_dir, artifact_dir, args.runtime_label)
            for case in cases
        ]
    else:
        runner_name, runtime_kind, runtime_version = detect_available_runner(
            args.runner,
            codex_bin=args.codex_bin,
            claude_bin=args.claude_bin,
            gemini_bin=args.gemini_bin,
        )
        if runner_name == "prompt-pack":
            raise SystemExit("prompt-pack runner requires --export-prompts or --ingest-dir")
        results = []
        for index, case in enumerate(cases, start=1):
            print(f"[{index}/{len(cases)}] live canary ({runner_name}): {case['skill']}", flush=True)
            results.append(
                run_case(
                    case,
                    args.timeout,
                    artifact_dir,
                    args.model,
                    args.codex_bin,
                    runner=runner_name,
                    claude_bin=args.claude_bin,
                    gemini_bin=args.gemini_bin,
                )
            )
            detail = (
                results[-1]["observed_final"]
                or results[-1]["failure_diagnostic"]
                or "no diagnostic"
            )
            print(f"  {results[-1]['status']}: {detail}", flush=True)
            if args.fail_fast and results[-1]["status"] != "pass":
                break
    passed = sum(item["status"] == "pass" for item in results)
    receipt = {
        "schema_version": 1,
        "status": "pass" if passed == len(results) else "fail",
        "runtime": f"{runner_name}-cli" if runner_name in ("codex", "claude", "gemini") else runner_name,
        "runtime_kind": runtime_kind,
        "runtime_version": runtime_version,
        "requested_model": args.model or "runtime-default",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "source_commit": git_output("rev-parse", "HEAD"),
        "worktree_state": "dirty" if git_output("status", "--porcelain") else "clean",
        "manifest_sha256": sha256_bytes(
            (ROOT / "skills_manifest.json").read_bytes()
        ),
        "routing_sha256": routing_sha256(),
        "passed": passed,
        "total": len(results),
        "expected_total": len(cases),
        "stopped_early": len(results) < len(cases),
        "results": results,
        "runtime_boundaries": [
            "Codex may shorten globally installed Skill descriptions to fit its shared 2% discovery budget.",
            "Compact sanitized command/final-message artifacts are retained and hash-bound; full raw event streams and model reasoning are not published.",
        ],
        "claims": {
            "model_activation_verified": passed == len(results),
            "output_quality_verified": False,
            "cross_runtime_verified": False,
            "public_network_verified": False,
        },
    }
    output = json.dumps(receipt, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        output_path = args.output if args.output.is_absolute() else ROOT / args.output
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output, encoding="utf-8")
    print(output)
    return 0 if receipt["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
