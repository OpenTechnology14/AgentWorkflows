#!/usr/bin/env python3
"""Map skills against one codebase. Offline, read-only, standard library only.

    python3 scripts/skill_gap_map.py --scan REPO               # starting JSON from the repo's own files
    python3 scripts/skill_gap_map.py --check MAP [--repo REPO] # shape always; evidence and coverage with --repo
    python3 scripts/skill_gap_map.py --render MAP              # Markdown table; the JSON is the source

Procedure: workflows/SKILL_GAP_MAP.md. Nothing here installs a skill or edits the project.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

STATUS = {"covered", "partial", "gap", "deferred", "not-applicable"}
SOURCE = {"project", "builtin", "plugin", "candidate"}
MARKERS = ["package.json", "pyproject.toml", "requirements.txt", "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "Gemfile",
           "composer.json", "Package.swift", "CMakeLists.txt", ".github/dependabot.yml", ".pre-commit-config.yaml"]
SKIP = {"node_modules", "target", "dist", "build", "vendor", "__pycache__"}


def areas(repo: Path) -> list[str]:
    return sorted(p.name for p in repo.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name not in SKIP)


def scan(repo: Path) -> dict:
    skills = sorted(p.parent.name for p in repo.glob(".claude/skills/*/SKILL.md"))
    commands = sorted(p.stem for p in repo.glob(".claude/commands/*.md"))
    return {
        "schema": 1, "project": repo.resolve().name, "ignoreAreas": {},
        "found": {"areas": areas(repo), "repoSkills": skills, "repoCommands": commands,
                  "markers": [m for m in MARKERS if (repo / m).exists()] + sorted(p.name for p in repo.glob("*.uproject")),
                  "ciWorkflows": sorted(p.name for p in repo.glob(".github/workflows/*.y*ml"))},
        "skills": [{"id": s, "source": "project", "status": "covered", "appliesTo": [], "why": "", "evidence": [f".claude/skills/{s}/SKILL.md"]} for s in skills],
    }


def shape(m: dict) -> list[str]:
    out, seen = [], set()
    if m.get("schema") != 1:
        out.append("schema must be 1")
    for s in m.get("skills", []):
        i = s.get("id") or "?"
        if i in seen:
            out.append(f"{i}: duplicate id")
        seen.add(i)
        if s.get("source") not in SOURCE:
            out.append(f"{i}: source must be one of {sorted(SOURCE)}")
        if s.get("status") not in STATUS:
            out.append(f"{i}: status must be one of {sorted(STATUS)}")
        if not s.get("why"):
            out.append(f"{i}: why is required")
        if not s.get("evidence"):
            out.append(f"{i}: evidence is required (cite files in the project)")
        if s.get("status") == "deferred" and not s.get("revisit"):
            out.append(f"{i}: a deferred skill names the event that reopens it (revisit)")
        if s.get("status") in ("covered", "partial") and not s.get("coveredBy") and s.get("source") != "project":
            out.append(f"{i}: covered/partial needs coveredBy (where the project already does this)")
        if s.get("source") == "candidate" and not (s.get("licence") and s.get("origin")):
            out.append(f"{i}: a candidate records licence and origin before it can be considered")
    if not m.get("skills"):
        out.append("no skills listed")
    return out


def claimed(skill: dict) -> set[str]:
    out = set()
    for g in skill.get("appliesTo", []):
        first = g.replace("\\", "/").lstrip("./").split("/")[0]
        out.add("*" if first in ("**", "*") else first)
    return out


def against_repo(m: dict, repo: Path) -> list[str]:
    out = []
    root = repo.resolve()
    for s in m.get("skills", []):
        for e in list(s.get("evidence", [])) + list(s.get("coveredBy", [])):
            if "/" in e or "." in e:
                p = (repo / e).resolve()
                if not p.is_relative_to(root):
                    out.append(f"{s.get('id')}: evidence path escapes the repo: {e}")
                elif not p.exists():
                    out.append(f"{s.get('id')}: evidence not found: {e}")
    claims = set().union(*(claimed(s) for s in m.get("skills", [])), set())
    if "*" not in claims:
        for a in areas(repo):
            if a not in claims and a not in m.get("ignoreAreas", {}):
                out.append(f"area '{a}' is claimed by no skill (add it to a skill's appliesTo or to ignoreAreas with a reason)")
    return out


def render(m: dict) -> str:
    order = ["gap", "partial", "deferred", "covered", "not-applicable"]
    rows = sorted(m["skills"], key=lambda s: (order.index(s["status"]) if s["status"] in order else 9, s["id"]))
    lines = [f"# Skill gap map: {m.get('project', '?')}", "", "Generated from the JSON; do not hand-edit.", "",
             "| Skill | Source | Status | Why | Revisit |", "|---|---|---|---|---|"]
    lines += [f"| {s['id']} | {s['source']} | {s['status']} | {s['why']} | {s.get('revisit', '')} |" for s in rows]
    counts = {k: sum(1 for s in m["skills"] if s["status"] == k) for k in order}
    lines += ["", "Counts: " + ", ".join(f"{k} {v}" for k, v in counts.items())]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--scan", metavar="REPO")
    g.add_argument("--check", metavar="MAP")
    g.add_argument("--render", metavar="MAP")
    ap.add_argument("--repo", metavar="REPO")
    a = ap.parse_args(argv)
    if a.scan:
        print(json.dumps(scan(Path(a.scan)), indent=2))
        return 0
    m = json.loads(Path(a.check or a.render).read_text(encoding="utf-8"))
    if a.render:
        print(render(m))
        return 0
    found = shape(m) + (against_repo(m, Path(a.repo)) if a.repo else [])
    for p in found:
        print("FAIL:", p)
    print(f"{'FAIL' if found else 'PASS'}: {len(m.get('skills', []))} skill(s), {len(found)} problem(s)" + ("" if a.repo else " (shape only; pass --repo to check evidence and coverage)"))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
