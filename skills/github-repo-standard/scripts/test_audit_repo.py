#!/usr/bin/env python3
"""Unit tests for audit_repo.py scoring and Dockerfile classification."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile

SCRIPT = pathlib.Path(__file__).with_name("audit_repo.py")


def run_audit(path: pathlib.Path) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(path), "--json"],
        capture_output=True,
        text=True,
    )
    return proc.returncode, json.loads(proc.stdout)


def by_item(report: dict) -> dict[str, dict]:
    return {c["item"]: c for c in report["checks"]}


def test_empty_repo_scores_zero() -> None:
    with tempfile.TemporaryDirectory() as td:
        rc, rep = run_audit(pathlib.Path(td))
        assert rc == 1, rc
        assert rep["summary"]["score"] == 0, rep["summary"]
        assert rep["summary"]["miss"] == 7, rep["summary"]


def test_dockerfile_classification() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        # 1. Official DB image -> INFO (never demand USER)
        (root / "db").mkdir()
        (root / "db" / "Dockerfile").write_text("FROM pgvector/pgvector:0.8.7-pg17\n", encoding="utf-8")
        # 2. Privileged port 80 proxy -> INFO
        (root / "web").mkdir()
        (root / "web" / "Dockerfile").write_text(
            "FROM caddy:2.9.1-alpine\nEXPOSE 80\nHEALTHCHECK CMD true\n", encoding="utf-8"
        )
        # 3. Pure worker without EXPOSE -> INFO
        (root / "worker").mkdir()
        (root / "worker" / "Dockerfile").write_text(
            "FROM python:3.12-slim\nCMD [\"taskiq\", \"worker\", \"app:broker\"]\n", encoding="utf-8"
        )
        # 4. Unprivileged HTTP service missing HC & USER -> WARN
        (root / "svc").mkdir()
        (root / "svc" / "Dockerfile").write_text(
            "FROM python:3.12-slim\nEXPOSE 8080\nCMD [\"uvicorn\", \"app:app\"]\n", encoding="utf-8"
        )
        # 5. Hardened HTTP service -> PASS
        (root / "api").mkdir()
        (root / "api" / "Dockerfile").write_text(
            "FROM python:3.12-slim\nUSER appuser\nEXPOSE 8000\nHEALTHCHECK CMD true\n", encoding="utf-8"
        )

        _, rep = run_audit(root)
        items = by_item(rep)
        assert items["db/Dockerfile"]["status"] == "INFO", items["db/Dockerfile"]
        assert items["web/Dockerfile"]["status"] == "INFO", items["web/Dockerfile"]
        assert items["worker/Dockerfile"]["status"] == "INFO", items["worker/Dockerfile"]
        assert items["svc/Dockerfile"]["status"] == "WARN", items["svc/Dockerfile"]
        assert items["api/Dockerfile"]["status"] == "PASS", items["api/Dockerfile"]


def main() -> int:
    test_empty_repo_scores_zero()
    test_dockerfile_classification()
    print("AUDIT_REPO_TESTS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
