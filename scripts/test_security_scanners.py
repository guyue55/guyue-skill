#!/usr/bin/env python3
"""Regression tests for Guyue's local security scanners."""

from __future__ import annotations

import contextlib
import io
import subprocess
import tempfile
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import run_security_scan  # noqa: E402
import security_scanner  # noqa: E402
from security_patterns import find_project_fingerprint_matches, find_secret_matches  # noqa: E402


ROOT = Path(__file__).resolve().parent


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    suite = (ROOT / "test_suite.sh").read_text(encoding="utf-8")
    root_skill = (ROOT.parent / "SKILL.md").read_text(encoding="utf-8")
    security_doc = (ROOT.parent / "docs" / "security.md").read_text(encoding="utf-8")
    require(
        "ruff check --no-cache scripts src" in suite,
        "the release gate must not create a Ruff cache inside source archives",
    )
    require(
        "仅用于 Guyue 仓库自身发布检查" in root_skill,
        "the public Skill must keep the Guyue-only scanner boundary",
    )
    require(
        "not a generic\n  scanner" in security_doc,
        "the security guide must reject cross-project scanner use",
    )

    help_result = subprocess.run(
        [sys.executable, str(ROOT / "security_scanner.py"), "--help"],
        text=True,
        capture_output=True,
        check=False,
    )
    require(help_result.returncode == 0, "--help must exit successfully")
    require("usage:" in help_result.stdout, "--help must print CLI usage")
    require(
        "Running Zero-Leakage Security Scanner" not in help_result.stdout,
        "--help must not run the release scan",
    )

    unknown_result = subprocess.run(
        [sys.executable, str(ROOT / "security_scanner.py"), "--unknown-option"],
        text=True,
        capture_output=True,
        check=False,
    )
    require(unknown_result.returncode == 2, "unknown CLI options must fail closed")
    require(
        "Running Zero-Leakage Security Scanner" not in unknown_result.stdout,
        "unknown CLI options must not run the release scan",
    )

    with tempfile.TemporaryDirectory(prefix="guyue-zero-leakage-test-") as temp_dir:
        root = Path(temp_dir)
        cache_dir = root / ".ruff_cache"
        cache_dir.mkdir()
        (cache_dir / "CACHEDIR.TAG").write_text("generated cache\n", encoding="utf-8")
        secret_value = "gh" + "p_" + "b" * 24
        (root / "private.txt").write_text(secret_value + "\n", encoding="utf-8")
        scanner_output = io.StringIO()
        with contextlib.redirect_stdout(scanner_output):
            scanner_status = security_scanner._scan_repository(root)
        scanner_stdout = scanner_output.getvalue()
        require(scanner_status != 0, ".ruff_cache must fail Zero-Leakage")
        require(
            "Generated cache present" in scanner_stdout,
            "Zero-Leakage must explain the Ruff cache failure",
        )
        require(
            "Security Leak" in scanner_stdout,
            "Zero-Leakage must report the secret finding",
        )
        require(
            secret_value not in scanner_stdout,
            "Zero-Leakage must not echo detected secret material",
        )

        caller_scope = subprocess.run(
            [sys.executable, str(ROOT / "security_scanner.py")],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
        )
        require(
            "Scope: Guyue repository release payload" in caller_scope.stdout,
            "CLI must identify its repository-local release scope",
        )
        require(
            "private.txt" not in caller_scope.stdout
            and "Generated cache present" not in caller_scope.stdout,
            "CLI must not scan files or caches from the caller's repository",
        )

    with tempfile.TemporaryDirectory(prefix="guyue-security-test-") as temp_dir:
        root = Path(temp_dir)
        for index in range(204):
            (root / f"safe-{index:03d}.md").write_text(
                "ordinary documentation\n", encoding="utf-8"
            )
        (root / "safe-204.md").write_text(
            "run rm" + " -rf only in a disposable fixture\n", encoding="utf-8"
        )

        result = run_security_scan.run_scan(root)
        require(
            result["total_files"] == 205, "scanner must enumerate every eligible file"
        )
        require(
            result["scanned_files"] == 205,
            "scanner must not silently truncate after 200 files",
        )
        require(
            result["status"] == "Red", "a red flag in file 205 must block the target"
        )

        empty = root / "empty"
        empty.mkdir()
        empty_result = run_security_scan.run_scan(empty)
        require(
            empty_result["status"] == "Yellow", "an empty target must not receive Green"
        )
        require(
            empty_result["total_files"] == 0,
            "empty target file count must remain explicit",
        )

        remote_result = run_security_scan.run_scan(
            "https://github.com/example/remote-skill"
        )
        require(
            remote_result["status"] == "Yellow",
            "a URL target must require manual review rather than crashing",
        )
        require(
            remote_result["scanned_files"] == 0
            and remote_result["total_files"] == 0,
            "URL targets must keep explicit zero scan counts",
        )

    fake_github_token = "gh" + "p_" + "a" * 24
    fake_aws_key = "AKIA" + "A" * 16
    fake_private_key = "-----BEGIN " + "PRIVATE KEY-----"
    require(
        "GitHub token" in find_secret_matches(fake_github_token),
        "GitHub tokens must be detected",
    )
    require(
        "AWS access key" in find_secret_matches(fake_aws_key),
        "AWS keys must be detected",
    )
    require(
        "private key" in find_secret_matches(fake_private_key),
        "private-key headers must be detected",
    )
    marked_fixture = fake_github_token + " # security-scan: allow-example"
    require(
        "GitHub token" in find_secret_matches(marked_fixture),
        "an allow marker must not bypass production scans",
    )
    require(
        not find_secret_matches(marked_fixture, allow_example=True),
        "a test-only caller may explicitly allow a synthetic fixture",
    )
    private_project_marker = "Nexus" + "Flow"
    private_permission_identifier = "permission" + "Snapshot"
    require(
        "private governance project marker"
        in find_project_fingerprint_matches(private_project_marker),
        "private project names must be blocked from public release payloads",
    )
    require(
        "private permission-state identifier"
        in find_project_fingerprint_matches(private_permission_identifier),
        "private project identifiers must be blocked from public release payloads",
    )
    # 校验 sk- 秘钥检测与连字符英文词边界防误报
    fake_sk_key = "sk-" + "proj-" + ("Ab12" * 6)
    require(
        "provider API key" in find_secret_matches(fake_sk_key),
        "real-shaped provider API keys must still be detected",
    )
    require(
        not find_secret_matches("modernize-risk-based-confirmation-stepup"),
        "hyphenated identifiers containing 'risk-based' must not trigger sk- false positives",
    )

    print("Security scanner regression tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
