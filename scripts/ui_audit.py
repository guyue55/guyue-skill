#!/usr/bin/env python3
"""
古月 UI/前端静态卫生与 Anti-Slop 确定性审计脚本。
用于在不依赖浏览器的情况下，零幻觉地扫描 HTML/CSS/JS/TSX/Vue 文件中的已知前端反模式与可访问性风险。
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable

# 支持扫描的前端文件扩展名
SUPPORTED_EXTENSIONS = {".html", ".htm", ".css", ".scss", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte"}
# 扫描目录时默认跳过的构建与依赖目录
IGNORED_DIRS = {".git", "node_modules", "dist", "build", ".next", "__pycache__", ".venv", "venv"}


@dataclass
class AuditFinding:
    """单条静态审计发现。"""

    file: str
    line: int
    severity: str  # "error" | "warning"
    rule: str
    message: str


class _HtmlStructureParser(HTMLParser):
    """解析 HTML 标签以检测缺失 alt 的图片、标题内 <br><em> 拆分及内联 opacity: 0。"""

    def __init__(self, rel_path: str) -> None:
        super().__init__(convert_charrefs=True)
        self.rel_path = rel_path
        self.findings: list[AuditFinding] = []
        self._heading_stack: list[str] = []
        self._saw_br_in_heading = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_lower = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        line, _ = self.getpos()

        # 检查 <img> 是否缺失 alt 属性（允许空 alt="" 用于纯装饰图，但不允许完全省略 alt）
        if tag_lower == "img" and "alt" not in attr_map:
            self.findings.append(
                AuditFinding(
                    file=self.rel_path,
                    line=line,
                    severity="error",
                    rule="img-missing-alt",
                    message="<img> 标签缺少 alt 属性（装饰图请显式使用 alt=\"\"）。",
                )
            )

        # 检查标题内是否出现 <br><em> 拆分
        if tag_lower in {"h1", "h2", "h3"}:
            self._heading_stack.append(tag_lower)
            self._saw_br_in_heading = False
            style_val = attr_map.get("style", "")
            if re.search(r"opacity\s*:\s*0(?:\D|$)", style_val):
                self.findings.append(
                    AuditFinding(
                        file=self.rel_path,
                        line=line,
                        severity="warning",
                        rule="initial-opacity-zero",
                        message="主标题存在内联 opacity: 0，若脚本未执行或延迟会导致首屏不可见。",
                    )
                )
        elif self._heading_stack:
            if tag_lower == "br":
                self._saw_br_in_heading = True
            elif tag_lower == "em" and self._saw_br_in_heading:
                self.findings.append(
                    AuditFinding(
                        file=self.rel_path,
                        line=line,
                        severity="warning",
                        rule="headline-br-em-split",
                        message="检测到标题内 <br><em> 模板化断行拆分，建议保持标题自然完整。",
                    )
                )

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if self._heading_stack and self._heading_stack[-1] == tag_lower:
            self._heading_stack.pop()
            self._saw_br_in_heading = False


def _line_number_at(content: str, index: int) -> int:
    """根据字符偏移计算 1-based 行号。"""
    return content.count("\n", 0, index) + 1


def _audit_text_patterns(rel_path: str, content: str, ext: str) -> list[AuditFinding]:
    """扫描 CSS/HTML/JSX/Vue 文本中的常见反模式规则。"""
    findings: list[AuditFinding] = []

    # 1. 禁止 transition: all 与 Tailwind transition-all
    for match in re.finditer(r"(?:transition\s*:\s*all\b|transition-all\b)", content):
        findings.append(
            AuditFinding(
                file=rel_path,
                line=_line_number_at(content, match.start()),
                severity="error",
                rule="no-transition-all",
                message="禁止使用 transition: all 或 transition-all，请显式指定 transform/opacity 等过渡属性。",
            )
        )

    # 2. 禁止 container-type: size（防止 200% 字体缩放时高度锁死截断文本）
    for match in re.finditer(r"container-type\s*:\s*size\b", content):
        findings.append(
            AuditFinding(
                file=rel_path,
                line=_line_number_at(content, match.start()),
                severity="warning",
                rule="container-type-inline-size",
                message="检测到 container-type: size，默认应使用 inline-size 以避免缩放时文本被截断。",
            )
        )

    # 3. 禁止粗暴通配符禁用过渡与动画，以免误伤焦点环反馈
    for match in re.finditer(
        r"\*\s*\{[^}]*(?:animation|transition)\s*:\s*none\s*!important",
        content,
        flags=re.DOTALL,
    ):
        findings.append(
            AuditFinding(
                file=rel_path,
                line=_line_number_at(content, match.start()),
                severity="warning",
                rule="no-blanket-motion-reset",
                message="避免使用 * { animation/transition: none !important }，以免误伤焦点状态过渡。",
            )
        )

    # 4. 检测模板化眉标类名（.eyebrow / .kicker）
    for match in re.finditer(
        r"""(?:class(?:Name)?\s*=\s*["'][^"']*\b(?:eyebrow|kicker)\b|\.(?:eyebrow|kicker)\s*\{)""",
        content,
    ):
        findings.append(
            AuditFinding(
                file=rel_path,
                line=_line_number_at(content, match.start()),
                severity="warning",
                rule="no-eyebrow-kicker",
                message="检测到 eyebrow/kicker 眉标类名，章节建议直接以 h1/h2 开篇。",
            )
        )

    # 5. JSX/TSX/Vue 中的 <img ...> 缺失 alt 与 <h1>-<h3> 内 <br><em> 检查
    if ext in {".jsx", ".tsx", ".vue", ".svelte"}:
        for match in re.finditer(r"<img\b(?![^>]*\balt\s*=)[^>]*>", content, flags=re.IGNORECASE):
            findings.append(
                AuditFinding(
                    file=rel_path,
                    line=_line_number_at(content, match.start()),
                    severity="error",
                    rule="img-missing-alt",
                    message="<img> 标签缺少 alt 属性（装饰图请显式使用 alt=\"\"）。",
                )
            )
        for match in re.finditer(
            r"<h[1-3][^>]*>[\s\S]*?<br\s*/?>\s*<em\b",
            content,
            flags=re.IGNORECASE,
        ):
            findings.append(
                AuditFinding(
                    file=rel_path,
                    line=_line_number_at(content, match.start()),
                    severity="warning",
                    rule="headline-br-em-split",
                    message="检测到标题内 <br><em> 模板化断行拆分，建议保持标题自然完整。",
                )
            )

    return findings


def audit_file(file_path: Path, base_dir: Path | None = None) -> list[AuditFinding]:
    """对单个前端文件执行静态审计。"""
    rel_path = str(file_path.relative_to(base_dir)) if base_dir else str(file_path)
    content = file_path.read_text(encoding="utf-8", errors="ignore")
    ext = file_path.suffix.lower()

    findings = _audit_text_patterns(rel_path, content, ext)
    if ext in {".html", ".htm"}:
        parser = _HtmlStructureParser(rel_path)
        parser.feed(content)
        parser.close()
        findings.extend(parser.findings)

    findings.sort(key=lambda item: (item.line, item.rule))
    return findings


def iter_target_files(targets: Iterable[Path]) -> list[Path]:
    """展开目标文件或目录，过滤非前端后缀与构建缓存目录。"""
    collected: list[Path] = []
    for target in targets:
        if target.is_file():
            if target.suffix.lower() in SUPPORTED_EXTENSIONS:
                collected.append(target)
        elif target.is_dir():
            for child in sorted(target.rglob("*")):
                if any(part in IGNORED_DIRS for part in child.parts):
                    continue
                if child.is_file() and child.suffix.lower() in SUPPORTED_EXTENSIONS:
                    collected.append(child)
    return collected


def run_audit(paths: list[str]) -> dict[str, object]:
    """执行批量静态审计并返回结构化结果。"""
    resolved = [Path(p).resolve() for p in paths]
    files = iter_target_files(resolved)
    all_findings: list[AuditFinding] = []
    for file_path in files:
        base_dir = next((p for p in resolved if p.is_dir() and file_path.is_relative_to(p)), file_path.parent)
        all_findings.extend(audit_file(file_path, base_dir=base_dir))

    error_count = sum(1 for item in all_findings if item.severity == "error")
    warning_count = sum(1 for item in all_findings if item.severity == "warning")
    return {
        "files_scanned": len(files),
        "errors": error_count,
        "warnings": warning_count,
        "findings": [asdict(item) for item in all_findings],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guyue UI/前端静态卫生与 Anti-Slop 审计脚本")
    parser.add_argument("paths", nargs="+", help="待检查的文件或目录路径")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式结果")
    parser.add_argument("--strict", action="store_true", help="发现 error 级问题时返回非零退出码")
    args = parser.parse_args(argv)

    result = run_audit(args.paths)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"UI Static Audit: {result['files_scanned']} file(s) scanned | "
            f"{result['errors']} error(s) | {result['warnings']} warning(s)"
        )
        for item in result["findings"]:
            print(f"  [{item['severity'].upper()}] {item['file']}:{item['line']} ({item['rule']}) {item['message']}")

    if args.strict and result["errors"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
