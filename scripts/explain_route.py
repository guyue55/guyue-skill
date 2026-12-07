#!/usr/bin/env python3
"""Explain Guyue Skill candidates for one user intent."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from src.local_skill_index import load_local_skill_index, router_inputs  # noqa: E402
from src.paths import discovery_cache_file  # noqa: E402
from src.skill_router import resolve_routes  # noqa: E402

# 常见宿主技能目录，用于在未刷新缓存时实时核对外部依赖是否实际安装
STANDARD_SKILL_ROOTS = (
    Path("~/.cc-switch/skills"),
    Path("~/.codex/skills"),
    Path("~/.claude/skills"),
    Path("~/.gemini/antigravity/skills"),
    Path("~/.gemini/config/skills"),
    Path("~/.cursor/skills"),
)


def _probe_external_install_paths(name: str) -> str | None:
    """在本地常见技能根目录核查目标外部技能是否存在真实 SKILL.md。"""
    for root in STANDARD_SKILL_ROOTS:
        candidate = root.expanduser() / name / "SKILL.md"
        if candidate.is_file():
            return str(candidate)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("intent", help="user intent to route")
    parser.add_argument(
        "--context-marker",
        action="append",
        default=[],
        help="verified project or environment marker; repeat as needed",
    )
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    manifest = json.loads((ROOT / "skills_manifest.json").read_text(encoding="utf-8"))
    local_capabilities, local_catalog = router_inputs(
        load_local_skill_index(discovery_cache_file())
    )
    try:
        result = resolve_routes(
            manifest,
            args.intent,
            context_markers=args.context_marker,
            local_capabilities=local_capabilities,
            local_catalog=local_catalog,
            limit=args.limit,
        )
    except ValueError as exc:
        parser.error(str(exc))

    # 实时核验 external_candidates 的本地真实安装状态，避免依赖过期缓存产生误判
    for candidate in result.get("external_candidates", []):
        installed_path = _probe_external_install_paths(str(candidate.get("name", "")))
        if installed_path:
            candidate["install_status"] = "installed"
            candidate["installed_skill_path"] = installed_path
            candidate.pop("missing_gate", None)
        else:
            candidate["install_status"] = "missing"
            candidate["missing_gate"] = "STOP_AND_PROMPT_INSTALL_OR_FALLBACK"
            candidate["boundary"] = (
                "External dependency is NOT installed locally. Stop and prompt the user "
                "for install authorization or explicit built-in fallback; never pretend it is installed."
            )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["lifecycle_state"] != "failed" else 2

    collaborations = result.get("collaboration_candidates", [])
    local_candidates = result.get("local_candidates", [])
    external_candidates = result.get("external_candidates", [])
    if (
        not result["selected"]
        and not collaborations
        and not local_candidates
        and not external_candidates
    ):
        print("No route reached the local evidence threshold.")
        return 2
    if result["selected"]:
        print("Guyue route candidates:")
        for index, route in enumerate(result["selected"], start=1):
            trigger_evidence = ", ".join(
                (
                    f"{item['trigger']}<-{item['signal']}"
                    f"({' + '.join(item['evidence'])})"
                    if item["match"] == "composed"
                    else item["trigger"]
                )
                for item in route["matched_triggers"]
            ) or "description similarity"
            context_evidence = ", ".join(route["matched_context"])
            suffix = f"; context={context_evidence}" if context_evidence else ""
            print(
                f"{index}. {route['name']} score={route['score']:.3f}; "
                f"evidence={trigger_evidence}{suffix}"
            )
    else:
        print("No direct Skill route matched; showing bounded candidates.")
    if collaborations:
        workflow = collaborations[0]
        print(
            f"Collaboration candidate: {workflow['id']} "
            f"score={workflow['score']:.3f}"
        )
        for stage in workflow["stages"]:
            print(
                f"- {stage['id']} [{stage['mode']}]: "
                f"{', '.join(stage['skills'])}"
            )
        print(f"Completion gate: {workflow['completion_gate']}")
        print(f"Boundary: {workflow['boundary']}")
    if local_candidates:
        print("Local capability candidates:")
        for candidate in local_candidates:
            print(
                f"- {candidate['name']} score={candidate['score']:.3f}; "
                f"source={candidate['source']}; relationship={candidate['relationship']}"
            )
            print(f"  Boundary: {candidate['boundary']}")
    if external_candidates:
        print("External capability candidates:")
        for candidate in external_candidates:
            status = candidate.get("install_status", "unknown")
            print(
                f"- {candidate['name']} score={candidate['score']:.3f}; "
                f"install_status={status}; source={candidate['url']}@{candidate['ref']}"
            )
            if status != "installed" and candidate.get("install_command"):
                print(f"  Install: {candidate['install_command']}")
            if candidate.get("missing_gate"):
                print(f"  Gate: {candidate['missing_gate']}")
            print(f"  Boundary: {candidate['boundary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
