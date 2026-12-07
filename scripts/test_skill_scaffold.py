#!/usr/bin/env python3
"""Regression tests for scripts/skill_scaffold.py."""

from __future__ import annotations

import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from scripts.skill_scaffold import init_skill, package_skill, validate_skill_dir  # noqa: E402


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="guyue-scaffold-test-") as tmp:
        tmp_path = Path(tmp)

        # 1. 正常初始化与校验通过
        created = init_skill(tmp_path, "demo-valid-skill", resources=["references", "assets"])
        require((created / "SKILL.md").is_file(), "init_skill must create SKILL.md")
        require((created / "references").is_dir() and (created / "assets").is_dir(), "resources must be created")
        report = validate_skill_dir(created)
        require(report["valid"] is True and not report["errors"], f"valid skill failed: {report}")

        # 2. 打包排除 evals/ 与 __pycache__
        (created / "evals").mkdir()
        (created / "evals" / "evals.json").write_text("{}", encoding="utf-8")
        (created / "__pycache__").mkdir()
        (created / "__pycache__" / "x.pyc").write_bytes(b"pyc")
        archive = package_skill(created, tmp_path / "dist")
        require(archive.is_file(), "package_skill must create .skill zip archive")
        with zipfile.ZipFile(archive, "r") as zf:
            names = zf.namelist()
            require(
                "demo-valid-skill/SKILL.md" in names
                and all("evals" not in n and "__pycache__" not in n for n in names),
                f"package must include SKILL.md and exclude evals/__pycache__: {names}",
            )

        # 3. 拦截非法 frontmatter 键、<> 符号与 @ 预加载
        bad_dir = tmp_path / "bad-skill"
        bad_dir.mkdir()
        (bad_dir / "SKILL.md").write_text(
            "---\nname: wrong-name\ndescription: Bad <tag>\nextra_key: 1\n---\n\nSee @skills/other/SKILL.md\n",
            encoding="utf-8",
        )
        (bad_dir / "README.md").write_text("redundant", encoding="utf-8")
        bad_report = validate_skill_dir(bad_dir, strict=True)
        require(not bad_report["valid"], "invalid skill must fail strict validation")
        joined = " | ".join(bad_report["errors"])
        require(
            "Unexpected frontmatter keys" in joined
            and "does not match directory name" in joined
            and "angle brackets" in joined
            and "Avoid '@'" in joined
            and "redundant human doc" in joined,
            f"missing expected error diagnostics: {joined}",
        )

        # 4. 验证仓库自身升级后的 skill-crafting 符合 agentskills.io 规范
        self_report = validate_skill_dir(ROOT / "skills" / "skill-crafting")
        require(self_report["valid"] is True, f"skill-crafting failed validation: {self_report}")

    print("Skill scaffold and validation regression tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
