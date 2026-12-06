#!/usr/bin/env python3
"""通用 Agent Skill 脚手架、agentskills.io 规范校验与 .skill 打包工具。"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

import yaml

# agentskills.io 官方规范允许的 6 个 Frontmatter 字段白名单
ALLOWED_FRONTMATTER_KEYS = frozenset(
    {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
)
KEBAB_CASE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
AT_PRELOAD_RE = re.compile(r"(?<!\w)@(?:skills/|\.{1,2}/)[^\s`]+SKILL\.md")
REDUNDANT_HUMAN_DOCS = frozenset(
    {"README.md", "CHANGELOG.md", "INSTALLATION_GUIDE.md", "QUICK_REFERENCE.md"}
)
PACKAGE_EXCLUDE_DIRS = frozenset({"__pycache__", "node_modules", ".git", "evals"})
PACKAGE_EXCLUDE_FILES = frozenset({".DS_Store"})

SKILL_TEMPLATE = """---
name: {name}
description: Use when [具体触发场景、用户动词与症状]; do not use for [明确负向边界].
---

# {title}

<一句话说明唯一职责；保持正文精简（< 500 行），重型资料放入 references/。>

## 适用与边界
- **适用**：<明确触发条件>
- **不适用**：<相邻技能或明确排除场景>

## 执行流程
1. **核对前提与基线**：先读取目标现场事实，不凭记忆补事实。
2. **执行核心切片**：<分步操作与确定性校验>
3. **验证与停止**：<可观察的通过标准与停止条件>

## 防合理化与红旗（Anti-Rationalization & Red Flags）
| 常见借口（Excuse） | 真实约束（Reality） |
|---|---|
| “时间紧/改动小，先跳过验证直接交付” | 未经对应测试或独立核验前，严禁声称通过。 |

- **红旗信号**：一旦出现“应该没问题”“大概完成了”等念头，立即停止并补充实证。
"""


def _extract_frontmatter(text: str) -> tuple[dict[str, object] | None, str | None]:
    """解析 SKILL.md 顶部的 YAML frontmatter。"""
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return None, "SKILL.md must start with YAML frontmatter '---' on line 1"
    lines = text.splitlines()
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, "SKILL.md frontmatter closing '---' not found"
    raw_yaml = "\n".join(lines[1:end_idx])
    try:
        parsed = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        return None, f"Invalid YAML frontmatter: {exc}"
    if not isinstance(parsed, dict):
        return None, "YAML frontmatter must be a mapping"
    return parsed, None


def validate_skill_dir(skill_dir: Path, *, strict: bool = False) -> dict[str, object]:
    """按 agentskills.io 与 SDO/渐进披露规范校验单个 Skill 目录。"""
    errors: list[str] = []
    warnings: list[str] = []

    if not skill_dir.is_dir():
        return {"valid": False, "errors": [f"Directory not found: {skill_dir}"], "warnings": []}

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return {"valid": False, "errors": [f"Missing SKILL.md in {skill_dir}"], "warnings": []}

    content = skill_md.read_text(encoding="utf-8")
    lines = content.splitlines()
    if len(lines) > 500:
        errors.append(f"SKILL.md exceeds 500 lines ({len(lines)} lines)")

    frontmatter, fm_error = _extract_frontmatter(content)
    if fm_error:
        errors.append(fm_error)
    elif frontmatter is not None:
        unknown_keys = sorted(set(frontmatter.keys()) - ALLOWED_FRONTMATTER_KEYS)
        if unknown_keys:
            errors.append(f"Unexpected frontmatter keys: {', '.join(unknown_keys)}")

        name = frontmatter.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append("Missing required frontmatter field: name")
        else:
            if len(name) > 64:
                errors.append(f"name exceeds 64 chars ({len(name)})")
            if not KEBAB_CASE_RE.match(name):
                errors.append(f"name must be kebab-case without consecutive hyphens: {name!r}")
            if name != skill_dir.name:
                errors.append(f"name {name!r} does not match directory name {skill_dir.name!r}")

        description = frontmatter.get("description")
        if not isinstance(description, str) or not description.strip():
            errors.append("Missing required frontmatter field: description")
        else:
            if len(description) > 1024:
                errors.append(f"description exceeds 1024 chars ({len(description)})")
            if "<" in description or ">" in description:
                errors.append("description must not contain '<' or '>' angle brackets")

        compatibility = frontmatter.get("compatibility")
        if compatibility is not None:
            if not isinstance(compatibility, str):
                errors.append("compatibility must be a string")
            elif len(compatibility) > 500:
                errors.append(f"compatibility exceeds 500 chars ({len(compatibility)})")

    if AT_PRELOAD_RE.search(content):
        errors.append("Avoid '@' preloading references to external SKILL.md files (causes context bloat)")

    # 检查单 Skill 冗余人类文档与长参考文件目录/嵌套引用
    for doc_name in sorted(REDUNDANT_HUMAN_DOCS):
        if (skill_dir / doc_name).is_file():
            warnings.append(f"Single skill contains redundant human doc: {doc_name}")

    refs_dir = skill_dir / "references"
    if refs_dir.is_dir():
        for ref_file in sorted(refs_dir.rglob("*.md")):
            ref_lines = ref_file.read_text(encoding="utf-8").splitlines()
            if len(ref_lines) > 100 and not any(
                line.startswith("## ") for line in ref_lines[:35]
            ):
                warnings.append(
                    f"Reference file >100 lines lacks early section headers/TOC: {ref_file.name}"
                )

    if strict and warnings:
        errors.extend(warnings)
        warnings = []

    return {
        "valid": len(errors) == 0,
        "skill_dir": str(skill_dir),
        "line_count": len(lines),
        "errors": errors,
        "warnings": warnings,
    }


def init_skill(
    target_parent: Path,
    name: str,
    resources: list[str] | None = None,
) -> Path:
    """按规范初始化标准单 Skill 目录骨架。"""
    if len(name) > 64 or not KEBAB_CASE_RE.match(name):
        raise ValueError(f"Invalid skill name {name!r}: must be <=64 chars kebab-case")
    skill_dir = target_parent / name
    if skill_dir.exists():
        raise FileExistsError(f"Target skill directory already exists: {skill_dir}")
    skill_dir.mkdir(parents=True, exist_ok=False)
    title = " ".join(part.capitalize() for part in name.split("-"))
    (skill_dir / "SKILL.md").write_text(
        SKILL_TEMPLATE.format(name=name, title=title),
        encoding="utf-8",
    )
    for res in resources or []:
        clean = res.strip()
        if clean in {"references", "scripts", "assets"}:
            (skill_dir / clean).mkdir(exist_ok=True)
    return skill_dir


def package_skill(skill_dir: Path, out_dir: Path, *, strict: bool = False) -> Path:
    """先校验规范再打包为可分发 .skill zip 包（自动排除测试与缓存目录）。"""
    report = validate_skill_dir(skill_dir, strict=strict)
    if not report["valid"]:
        raise ValueError(f"Validation failed: {'; '.join(report['errors'])}")
    out_dir.mkdir(parents=True, exist_ok=True)
    archive_path = out_dir / f"{skill_dir.name}.skill"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for item in sorted(skill_dir.rglob("*")):
            if not item.is_file():
                continue
            rel = item.relative_to(skill_dir)
            if any(part in PACKAGE_EXCLUDE_DIRS for part in rel.parts):
                continue
            if item.name in PACKAGE_EXCLUDE_FILES or item.suffix == ".pyc":
                continue
            zf.write(item, arcname=str(Path(skill_dir.name) / rel))
    return archive_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Initialize a new Skill directory")
    init_parser.add_argument("target_dir", type=Path)
    init_parser.add_argument("--name", required=True)
    init_parser.add_argument(
        "--resources",
        default="",
        help="Comma-separated optional resource dirs: references,scripts,assets",
    )

    val_parser = subparsers.add_parser("validate", help="Validate a Skill directory")
    val_parser.add_argument("skill_dir", type=Path)
    val_parser.add_argument("--strict", action="store_true")
    val_parser.add_argument("--json", action="store_true")

    pkg_parser = subparsers.add_parser("package", help="Validate and package a Skill as .skill zip")
    pkg_parser.add_argument("skill_dir", type=Path)
    pkg_parser.add_argument("--out", type=Path, required=True)
    pkg_parser.add_argument("--strict", action="store_true")

    args = parser.parse_args()
    if args.command == "init":
        res = [part for part in args.resources.split(",") if part.strip()]
        created = init_skill(args.target_dir, args.name, resources=res)
        print(f"Initialized Skill at: {created}")
        return 0
    if args.command == "validate":
        report = validate_skill_dir(args.skill_dir, strict=args.strict)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            status = "PASS" if report["valid"] else "FAIL"
            print(f"[{status}] {report['skill_dir']} ({report['line_count']} lines)")
            for err in report["errors"]:
                print(f"  ERROR: {err}")
            for warn in report["warnings"]:
                print(f"  WARN: {warn}")
        return 0 if report["valid"] else 1
    if args.command == "package":
        archive = package_skill(args.skill_dir, args.out, strict=args.strict)
        print(f"Packaged Skill archive: {archive}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
