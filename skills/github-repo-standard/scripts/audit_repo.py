#!/usr/bin/env python3
"""Deterministic GitHub & AI-native repository standard auditor (zero external deps).

Usage:
    python3 audit_repo.py [repo_path] [--json]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from dataclasses import dataclass


@dataclass
class CheckResult:
    group: str
    item: str
    status: str  # PASS | WARN | MISS
    detail: str


CORE_FILES = [
    ("community", "README.md", "必需"),
    ("community", "LICENSE", "必需"),
    ("community", "NOTICE", "Apache-2.0 推荐"),
    ("community", "CONTRIBUTING.md", "必需"),
    ("community", "CODE_OF_CONDUCT.md", "推荐"),
    ("community", "SUPPORT.md", "推荐"),
    ("community", "SECURITY.md", "必需"),
    ("community", "CHANGELOG.md", "必需"),
    ("baseline", ".editorconfig", "推荐"),
    ("baseline", ".gitattributes", "推荐"),
    ("baseline", ".gitignore", "必需"),
    ("baseline", ".dockerignore", "容器项目推荐"),
    ("github", ".github/CODEOWNERS", "推荐"),
    ("github", ".github/dependabot.yml", "推荐"),
    ("github", ".github/PULL_REQUEST_TEMPLATE.md", "推荐"),
    ("github", ".github/release.yml", "推荐"),
    ("ai", "AGENTS.md", "必需"),
    ("ai", "CLAUDE.md", "薄壳推荐"),
    ("ai", ".github/copilot-instructions.md", "薄壳推荐"),
    ("ai", "site/llms.txt", "推荐"),
    ("ai", "server.json", "MCP 项目推荐"),
    ("ai", ".devcontainer/devcontainer.json", "推荐"),
    ("docs", "docs/releasing.md", "推荐"),
    ("docs", "docs/adr/template.md", "推荐"),
]


def _read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def audit_repository(repo: pathlib.Path) -> dict:
    results: list[CheckResult] = []

    for group, rel, importance in CORE_FILES:
        p = repo / rel
        if p.exists():
            detail = "存在"
            if rel == "AGENTS.md":
                data = p.read_bytes()
                line_cnt = len(data.splitlines())
                size_kb = len(data) / 1024
                if line_cnt > 150 or len(data) > 32 * 1024:
                    results.append(
                        CheckResult(
                            group,
                            rel,
                            "WARN",
                            f"{line_cnt} 行 / {size_kb:.1f} KiB（建议 <150 行且 <32 KiB）",
                        )
                    )
                    continue
                detail = f"{line_cnt} 行 / {size_kb:.1f} KiB"
            results.append(CheckResult(group, rel, "PASS", detail))
        else:
            status = "MISS" if importance == "必需" else "WARN"
            results.append(CheckResult(group, rel, status, f"缺失（{importance}）"))

    # .env.example（支持根目录或 infra/）
    env_hits = [r for r in (".env.example", "infra/.env.example") if (repo / r).exists()]
    if env_hits:
        results.append(CheckResult("baseline", ".env.example", "PASS", f"存在：{', '.join(env_hits)}"))
    else:
        results.append(CheckResult("baseline", ".env.example", "WARN", "根目录与 infra/ 均未发现"))

    # ISSUE_TEMPLATE：YAML Issue Forms 优先于旧版 .md
    issue_dir = repo / ".github" / "ISSUE_TEMPLATE"
    if issue_dir.is_dir():
        ymls = sorted(p.name for p in issue_dir.glob("*.y*ml"))
        mds = sorted(p.name for p in issue_dir.glob("*.md"))
        if ymls:
            results.append(CheckResult("github", ".github/ISSUE_TEMPLATE/", "PASS", f"YAML 表单：{', '.join(ymls)}"))
        elif mds:
            results.append(CheckResult("github", ".github/ISSUE_TEMPLATE/", "WARN", f"仍为旧版 .md：{', '.join(mds)}"))
        else:
            results.append(CheckResult("github", ".github/ISSUE_TEMPLATE/", "WARN", "目录为空"))
    else:
        results.append(CheckResult("github", ".github/ISSUE_TEMPLATE/", "WARN", "缺失"))

    # docs/adr 实有记录
    adr_dir = repo / "docs" / "adr"
    if adr_dir.is_dir():
        adrs = [p.name for p in adr_dir.glob("*.md") if p.name != "template.md"]
        results.append(CheckResult("docs", "docs/adr/*.md", "PASS", f"{len(adrs)} 篇 ADR"))

    # skills/*/SKILL.md
    skills_dir = repo / "skills"
    if skills_dir.is_dir():
        found = sorted(str(p.relative_to(repo)) for p in skills_dir.glob("*/SKILL.md"))
        if found:
            results.append(CheckResult("ai", "skills/*/SKILL.md", "PASS", ", ".join(found)))
        else:
            results.append(CheckResult("ai", "skills/*/SKILL.md", "WARN", "未发现子 SKILL.md"))

    # GitHub Actions workflows 加固检查
    wf_dir = repo / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf in sorted(wf_dir.glob("*.y*ml")):
            text = _read_text(wf)
            rel = str(wf.relative_to(repo))
            issues: list[str] = []
            if not re.search(r"^permissions:", text, re.M):
                issues.append("缺顶层 permissions")
            if not re.search(r"^concurrency:", text, re.M):
                issues.append("缺 concurrency")
            if "timeout-minutes:" not in text:
                issues.append("缺 timeout-minutes")
            if "actions/checkout@" in text and "persist-credentials: false" not in text:
                issues.append("缺 persist-credentials: false")
            if issues:
                results.append(CheckResult("actions", rel, "WARN", "；".join(issues)))
            else:
                results.append(CheckResult("actions", rel, "PASS", "permissions/concurrency/timeout/persist-credentials 齐全"))

    # Dockerfile HEALTHCHECK & 非 root USER 检查（识别官方自动降权 DB 镜像与无 HTTP 端口 Worker）
    db_entrypoint_re = re.compile(
        r"^FROM\s+(?:docker\.io/)?(?:library/)?(?:pgvector/pgvector|postgres|mysql|mariadb|redis|mongo)[:@/\s]",
        re.M | re.I,
    )
    for df in sorted(repo.rglob("Dockerfile")):
        if any(part in {"node_modules", ".venv", ".git"} for part in df.parts):
            continue
        text = _read_text(df)
        rel = str(df.relative_to(repo))
        final_stage = text.split("\nFROM ")[-1] if "\nFROM " in text else text
        is_db_image = bool(db_entrypoint_re.search(f"FROM {final_stage}" if not final_stage.lstrip().startswith("FROM ") else final_stage))
        has_expose = bool(re.search(r"^\s*EXPOSE\s+", final_stage, re.M))
        is_worker = not has_expose and bool(re.search(r"\b(worker|taskiq|celery)\b", final_stage, re.I))
        has_hc = "HEALTHCHECK" in final_stage
        has_non_root = bool(re.search(r"^\s*USER\s+(?!root\b)\S+", final_stage, re.M))
        issues = []
        notes = []
        if not has_hc:
            if is_worker:
                notes.append("无 HTTP 端口 Worker，免 HTTP HEALTHCHECK")
            elif is_db_image:
                notes.append("官方 DB 镜像（建议在 Compose 或镜像内配原生探针）")
            else:
                issues.append("缺 HEALTHCHECK")
        if not has_non_root:
            if is_db_image:
                notes.append("官方 DB 镜像由 entrypoint 自动降权（勿盲加 USER）")
            else:
                issues.append("缺非 root USER")
        if issues:
            results.append(CheckResult("docker", rel, "WARN", "；".join(issues + notes)))
        else:
            detail = "；".join(notes) if notes else "HEALTHCHECK 与非 root USER 齐全"
            results.append(CheckResult("docker", rel, "PASS", detail))

    passed = sum(1 for r in results if r.status == "PASS")
    warned = sum(1 for r in results if r.status == "WARN")
    missed = sum(1 for r in results if r.status == "MISS")
    score = round(100 * passed / len(results)) if results else 0

    return {
        "repo": str(repo),
        "summary": {"pass": passed, "warn": warned, "miss": missed, "total": len(results), "score": score},
        "checks": [r.__dict__ for r in results],
    }


def render_markdown(report: dict) -> str:
    s = report["summary"]
    out = [
        f"# GitHub 仓库标准体检报告",
        "",
        f"- **目标路径**：`{report['repo']}`",
        f"- **通过率得分**：**{s['score']}/100**（PASS `{s['pass']}` · WARN `{s['warn']}` · MISS `{s['miss']}` / 共 `{s['total']}` 项）",
        "",
        "| 分组 | 检查项 | 状态 | 详情 |",
        "| :--- | :--- | :---: | :--- |",
    ]
    for c in report["checks"]:
        badge = {"PASS": "✅ PASS", "WARN": "⚠️ WARN", "MISS": "❌ MISS"}[c["status"]]
        out.append(f"| {c['group']} | `{c['item']}` | {badge} | {c['detail']} |")
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a GitHub repository against ai-native standards.")
    parser.add_argument("repo", nargs="?", default=".", help="Path to target repository")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    args = parser.parse_args()

    repo = pathlib.Path(args.repo).expanduser().resolve()
    if not repo.is_dir():
        print(f"ERROR: directory not found: {repo}", file=sys.stderr)
        return 2

    report = audit_repository(repo)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report), end="")
    return 1 if report["summary"]["miss"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
