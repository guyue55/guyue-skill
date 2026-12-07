#!/usr/bin/env python3
"""
古月研发 Diff 与代码卫生确定性守卫脚本。
用于提交或验收前零幻觉地扫描源码中的残留调试语句、静默异常吞噬、可疑测试弱化及 Git 冲突标记。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

# 支持扫描的源码与测试文件后缀
CODE_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".go",
    ".rs",
    ".java",
    ".sh",
}
IGNORED_DIRS = {".git", "node_modules", "dist", "build", ".next", "__pycache__", ".venv", "venv"}


@dataclass
class GuardFinding:
    """单条代码卫生发现。"""

    file: str
    line: int
    severity: str  # "error" | "warning"
    rule: str
    message: str


def _line_at(content: str, pos: int) -> int:
    """根据字符索引计算 1-based 行号。"""
    return content.count("\n", 0, pos) + 1


def _is_test_file(rel_path: str) -> bool:
    """判断路径是否为测试文件。"""
    name = Path(rel_path).name.lower()
    return (
        name.startswith("test_")
        or ".test." in name
        or ".spec." in name
        or "/tests/" in f"/{rel_path.lower()}"
    )


def scan_file(file_path: Path, base_dir: Path | None = None) -> list[GuardFinding]:
    """扫描单个代码文件，返回命中的反模式条目。"""
    rel_path = str(file_path.relative_to(base_dir)) if base_dir else str(file_path)
    content = file_path.read_text(encoding="utf-8", errors="ignore")
    ext = file_path.suffix.lower()
    findings: list[GuardFinding] = []

    # 1. 未解决的 Git 合并冲突标记
    for match in re.finditer(r"^(?:<{7}\s|={7}$|>{7}\s)", content, flags=re.MULTILINE):
        findings.append(
            GuardFinding(
                file=rel_path,
                line=_line_at(content, match.start()),
                severity="error",
                rule="git-conflict-marker",
                message="检测到未解决的 Git 冲突标记。",
            )
        )

    # 2. 临时调试标记 [DEBUG-xxxx] 与交互式断点残留
    for match in re.finditer(r"\[DEBUG-[A-Za-z0-9_-]+\]", content):
        findings.append(
            GuardFinding(
                file=rel_path,
                line=_line_at(content, match.start()),
                severity="error",
                rule="leftover-debug-tag",
                message="检测到未清理的临时调试日志标记 [DEBUG-...]。",
            )
        )
    if ext == ".py":
        for match in re.finditer(r"^\s*(?:breakpoint\s*\(\s*\)|import\s+pdb\b|pdb\.set_trace\s*\()", content, flags=re.MULTILINE):
            findings.append(
                GuardFinding(
                    file=rel_path,
                    line=_line_at(content, match.start()),
                    severity="error",
                    rule="leftover-debugger",
                    message="检测到 Python 调试断点残留（breakpoint/pdb）。",
                )
            )
    elif ext in {".js", ".jsx", ".ts", ".tsx"}:
        for match in re.finditer(r"^\s*debugger\s*;?", content, flags=re.MULTILINE):
            findings.append(
                GuardFinding(
                    file=rel_path,
                    line=_line_at(content, match.start()),
                    severity="error",
                    rule="leftover-debugger",
                    message="检测到 JS/TS 调试断点残留（debugger）。",
                )
            )

    # 3. 静默异常吞噬（Silent Fallback / Swallowed Exception）
    if ext == ".py":
        for match in re.finditer(
            r"^\s*except(?:\s+Exception)?\s*:\s*\n\s*pass\b",
            content,
            flags=re.MULTILINE,
        ):
            findings.append(
                GuardFinding(
                    file=rel_path,
                    line=_line_at(content, match.start()),
                    severity="warning",
                    rule="silent-exception-swallow",
                    message="检测到裸 except/Exception: pass 静默吞异常，需记录原因或显式上抛。",
                )
            )
    elif ext in {".js", ".jsx", ".ts", ".tsx", ".java"}:
        for match in re.finditer(r"\bcatch\s*\([^)]*\)\s*\{\s*\}", content):
            findings.append(
                GuardFinding(
                    file=rel_path,
                    line=_line_at(content, match.start()),
                    severity="warning",
                    rule="silent-exception-swallow",
                    message="检测到空 catch {} 静默吞异常块。",
                )
            )

    # 4. 测试文件中的可疑跳过或占位断言（防测试作弊）
    if _is_test_file(rel_path) and ext == ".py":
        for match in re.finditer(r"^\s*assert\s+True\s*(?:#.*)?$", content, flags=re.MULTILINE):
            findings.append(
                GuardFinding(
                    file=rel_path,
                    line=_line_at(content, match.start()),
                    severity="warning",
                    rule="placeholder-test-assertion",
                    message="检测到占位断言 `assert True`，请替换为真实行为断言。",
                )
            )
        for match in re.finditer(r"@(?:pytest\.mark\.skip|unittest\.skip)\s*(?:\(\s*\))?$", content, flags=re.MULTILINE):
            findings.append(
                GuardFinding(
                    file=rel_path,
                    line=_line_at(content, match.start()),
                    severity="warning",
                    rule="unexplained-test-skip",
                    message="检测到未附原因的 skip 装饰器，禁止静默跳过失败测试。",
                )
            )

    findings.sort(key=lambda item: (item.line, item.rule))
    return findings


def _iter_files(paths: Iterable[Path]) -> list[Path]:
    """收集目录或文件列表中的所有受支持代码文件。"""
    collected: list[Path] = []
    for target in paths:
        if target.is_file():
            if target.suffix.lower() in CODE_EXTENSIONS:
                collected.append(target)
        elif target.is_dir():
            for child in sorted(target.rglob("*")):
                if any(part in IGNORED_DIRS for part in child.parts):
                    continue
                if child.is_file() and child.suffix.lower() in CODE_EXTENSIONS:
                    collected.append(child)
    return collected


def _git_changed_files(staged_only: bool) -> list[Path]:
    """读取当前 Git 工作区或暂存区变更文件。"""
    cmd = ["git", "diff", "--name-only", "--diff-filter=ACMR"]
    if staged_only:
        cmd.append("--cached")
    out = subprocess.check_output(cmd, text=True)
    return [Path(line.strip()) for line in out.splitlines() if line.strip()]


def run_guard(paths: list[str], staged: bool = False) -> dict[str, object]:
    """执行批量代码卫生检查并返回统计结果。"""
    if staged and not paths:
        target_paths = _git_changed_files(staged_only=True)
        resolved = [p.resolve() for p in target_paths if p.exists()]
    else:
        resolved = [Path(p).resolve() for p in paths]

    files = _iter_files(resolved)
    all_findings: list[GuardFinding] = []
    for f in files:
        base_dir = next((p for p in resolved if p.is_dir() and f.is_relative_to(p)), f.parent)
        all_findings.extend(scan_file(f, base_dir=base_dir))

    errors = sum(1 for item in all_findings if item.severity == "error")
    warnings = sum(1 for item in all_findings if item.severity == "warning")
    return {
        "files_scanned": len(files),
        "errors": errors,
        "warnings": warnings,
        "findings": [asdict(item) for item in all_findings],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guyue 研发 Diff 与代码卫生确定性守卫脚本")
    parser.add_argument("paths", nargs="*", help="待扫描的文件或目录路径")
    parser.add_argument("--staged", action="store_true", help="扫描 git 暂存区变更文件")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式结果")
    parser.add_argument("--strict", action="store_true", help="发现 error 级问题时返回非零退出码")
    args = parser.parse_args(argv)

    if not args.paths and not args.staged:
        parser.error("请提供至少一个路径，或使用 --staged 扫描暂存区。")

    result = run_guard(args.paths, staged=args.staged)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"Dev Diff Guard: {result['files_scanned']} file(s) scanned | "
            f"{result['errors']} error(s) | {result['warnings']} warning(s)"
        )
        for item in result["findings"]:
            print(f"  [{item['severity'].upper()}] {item['file']}:{item['line']} ({item['rule']}) {item['message']}")

    if args.strict and result["errors"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
