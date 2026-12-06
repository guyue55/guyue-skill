#!/usr/bin/env python3
"""
ui_audit.py 单元测试：验证 HTML/CSS/JSX 反模式检测与干净样本零误报。
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from ui_audit import main, run_audit


def test_detects_anti_slop_and_a11y_defects() -> None:
    """应准确识别 transition-all、缺失 alt、<br><em> 拆分、eyebrow 与 size 容器查询。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bad_html = root / "bad.html"
        bad_html.write_text(
            """<!doctype html>
<html lang="zh-CN">
<head>
  <style>
    .card { transition: all 0.2s ease; container-type: size; }
    * { transition: none !important; }
  </style>
</head>
<body>
  <span class="eyebrow">INTRO</span>
  <h1 style="opacity: 0">Fast Tool<br><em>Built Right</em></h1>
  <img src="hero.png">
</body>
</html>
""",
            encoding="utf-8",
        )
        bad_tsx = root / "Card.tsx"
        bad_tsx.write_text(
            """export function Card() {
  return (
    <div className="transition-all">
      <h2>Hello<br /><em>World</em></h2>
      <img src="/a.png" />
    </div>
  );
}
""",
            encoding="utf-8",
        )

        result = run_audit([str(root)])
        rules = {item["rule"] for item in result["findings"]}
        assert result["files_scanned"] == 2
        assert result["errors"] == 4  # transition: all + transition-all + 2x img-missing-alt
        assert {
            "no-transition-all",
            "container-type-inline-size",
            "no-blanket-motion-reset",
            "no-eyebrow-kicker",
            "initial-opacity-zero",
            "headline-br-em-split",
            "img-missing-alt",
        }.issubset(rules), f"Missing expected rules: {rules}"
        assert main([str(root), "--strict"]) == 1


def test_clean_ui_passes_without_findings() -> None:
    """规范的 HTML/CSS 应通过 --strict 检查且零告警。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        clean_html = root / "clean.html"
        clean_html.write_text(
            """<!doctype html>
<html lang="zh-CN">
<head>
  <style>
    .card {
      container-type: inline-size;
      transition: transform 180ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms ease-out;
    }
    @media (prefers-reduced-motion: reduce) {
      .card { transition-duration: 0.01ms; }
    }
  </style>
</head>
<body>
  <h1>Instant local reasoning</h1>
  <img src="preview.png" alt="控制台预览图">
</body>
</html>
""",
            encoding="utf-8",
        )
        result = run_audit([str(root)])
        assert result["errors"] == 0
        assert result["warnings"] == 0
        assert main([str(root), "--strict"]) == 0


if __name__ == "__main__":
    test_detects_anti_slop_and_a11y_defects()
    test_clean_ui_passes_without_findings()
    print("UI audit regression tests passed.")
