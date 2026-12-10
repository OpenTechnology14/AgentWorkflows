#!/usr/bin/env python3
"""Validate and render a Human Tasks table. Offline, standard library only.

    python3 scripts/human_tasks.py --check FILE    # labels, unique IDs, canonical parents
    python3 scripts/human_tasks.py --render FILE   # sorted view with a Start-here line

Procedure: workflows/HUMAN_TASKS.md. The table is a view over rows the project already tracks, not a second backlog.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PRIORITY = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
DIFFICULTY = {"trivial": 0, "easy": 1, "medium": 2, "hard": 3}
NEEDS = {"decision", "review", "machine", "editor", "account"}
HEADER = ["id", "priority", "difficulty", "needs", "task", "canonical parent", "done"]
SEPARATOR = re.compile(r"^\|[\s:|-]+\|\s*$")


def parse(text: str) -> list[dict]:
    """Rows of the first table whose header is the Human Tasks header."""
    rows, in_table = [], False
    for line in text.splitlines():
        if not line.startswith("|"):
            in_table = False if in_table else in_table
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if [c.lower() for c in cells] == HEADER:
            in_table = True
            continue
        if in_table and not SEPARATOR.match(line) and len(cells) == len(HEADER):
            rows.append(dict(zip(HEADER, cells)))
    return rows


def problems(rows: list[dict]) -> list[str]:
    out, seen = [], set()
    if not rows:
        return ["no Human Tasks table found (expected the header: " + " | ".join(HEADER) + ")"]
    for r in rows:
        who = r["id"] or "?"
        if not r["id"]:
            out.append("a row has no ID")
        elif r["id"] in seen:
            out.append(f"{who}: duplicate ID")
        seen.add(r["id"])
        if r["priority"] not in PRIORITY:
            out.append(f"{who}: priority must be one of {', '.join(PRIORITY)}")
        if r["difficulty"] not in DIFFICULTY:
            out.append(f"{who}: difficulty must be one of {', '.join(DIFFICULTY)}")
        if r["needs"] not in NEEDS:
            out.append(f"{who}: needs must be one of {', '.join(sorted(NEEDS))}")
        if not r["task"]:
            out.append(f"{who}: task is empty")
        if not r["canonical parent"]:
            out.append(f"{who}: no canonical parent (a human task is a view over a tracked row, not a new backlog)")
    return out


def key(r: dict):
    labeled = r["priority"] in PRIORITY and r["difficulty"] in DIFFICULTY
    return (not labeled, PRIORITY.get(r["priority"], 9), DIFFICULTY.get(r["difficulty"], 9), r["id"])


def render(rows: list[dict], limit: int = 5) -> str:
    done = [r for r in rows if r["done"]]
    open_rows = sorted((r for r in rows if not r["done"]), key=key)
    start = next((r for r in open_rows if r["priority"] in ("P0", "P1") and r["difficulty"] in ("trivial", "easy")), None)
    lines = [f"{len(done)} of {len(rows)} done."]
    lines.append(f"Start here: {start['id']} - {start['task']}" if start else "Start here: nothing quick and urgent is open.")
    for r in open_rows[:limit]:
        tag = "" if key(r)[0] is False else " [unlabeled]"
        lines.append(f"- {r['id']} [{r['priority'] or '?'} / {r['difficulty'] or '?'} / {r['needs'] or '?'}] {r['task']} (parent {r['canonical parent'] or '?'}){tag}")
    if len(open_rows) > limit:
        lines.append(f"... and {len(open_rows) - limit} more open.")
    lines += [f"- ~~{r['id']}~~ {r['task']} (evidence {r['done']})" for r in done]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", metavar="FILE")
    g.add_argument("--render", metavar="FILE")
    a = ap.parse_args(argv)
    path = Path(a.check or a.render)
    rows = parse(path.read_text(encoding="utf-8"))
    if a.check:
        found = problems(rows)
        for p in found:
            print("FAIL:", p)
        print(f"{'FAIL' if found else 'PASS'}: {len(rows)} human task(s), {len(found)} problem(s)")
        return 1 if found else 0
    print(render(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
