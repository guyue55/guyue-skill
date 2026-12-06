#!/usr/bin/env python3
"""
dev_diff_guard.py 单元测试：验证调试残留、静默吞异常、占位断言检测与干净样本零误报。
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from dev_diff_guard import main, run_guard


def test_detects_debug_leftovers_and_silent_fallbacks() -> None:
    """应准确拦截调试标签、断点、裸 except: pass 与测试占位断言。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "app.py").write_text(
            """def run():
    print("[DEBUG-a4f2] trace")
    breakpoint()
    try:
        do_work()
    except Exception:
        pass
""",
            encoding="utf-8",
        )
        (root / "test_app.py").write_text(
            """import pytest

@pytest.mark.skip
def test_skipped():
    assert True
""",
            encoding="utf-8",
        )

        result = run_guard([str(root)])
        rules = {item["rule"] for item in result["findings"]}
        assert result["files_scanned"] == 2
        assert result["errors"] == 2  # leftover-debug-tag + leftover-debugger
        assert {
            "leftover-debug-tag",
            "leftover-debugger",
            "silent-exception-swallow",
            "unexplained-test-skip",
            "placeholder-test-assertion",
        }.issubset(rules), f"Missing rules: {rules}"
        assert main([str(root), "--strict"]) == 1


def test_clean_code_passes_guard() -> None:
    """规范代码应通过 --strict 检查且零告警。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "service.py").write_text(
            """def divide(a: int, b: int) -> float:
    if b == 0:
        raise ValueError("b must not be zero")
    return a / b
""",
            encoding="utf-8",
        )
        (root / "test_service.py").write_text(
            """from service import divide

def test_divide():
    assert divide(6, 2) == 3.0
""",
            encoding="utf-8",
        )
        result = run_guard([str(root)])
        assert result["errors"] == 0
        assert result["warnings"] == 0
        assert main([str(root), "--strict"]) == 0


if __name__ == "__main__":
    test_detects_debug_leftovers_and_silent_fallbacks()
    test_clean_code_passes_guard()
    print("Dev diff guard regression tests passed.")
