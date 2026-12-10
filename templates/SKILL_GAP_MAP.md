# Skill gap map

> **Status:** Agent-filled template · Procedure: [skill gap map](../workflows/SKILL_GAP_MAP.md) · The JSON is the source; render the table, do not hand-edit it

Start with `python3 scripts/skill_gap_map.py --scan REPO`, then add one entry per skill. Required for every entry: `id`, `source`
(`project`, `builtin`, `plugin` or `candidate`), `status` (`covered`, `partial`, `gap`, `deferred`, `not-applicable`), `appliesTo`,
`why` and `evidence` (files in the project). Also required where they apply: `coveredBy` for covered or partial, `revisit` for
deferred, and `licence` plus `origin` for a candidate. Top-level areas that no skill claims must be listed in `ignoreAreas` with a reason.

```json
{
  "schema": 1,
  "project": "ExampleGame",
  "ignoreAreas": {"Saved": "generated output"},
  "skills": [
    {"id": "test-first", "source": "candidate", "status": "covered", "appliesTo": ["Source/**"],
     "coveredBy": ["Docs/VERIFICATION.md"], "why": "New logic already requires an automated test",
     "evidence": ["Docs/VERIFICATION.md"], "licence": "MIT", "origin": "https://example.invalid/skills"},
    {"id": "debugging", "source": "candidate", "status": "gap", "appliesTo": ["Source/**"],
     "why": "No written debugging procedure", "evidence": ["Docs/VERIFICATION.md"],
     "licence": "MIT", "origin": "https://example.invalid/skills"}
  ]
}
```

Check it with `python3 scripts/skill_gap_map.py --check MAP --repo REPO`. A `gap` becomes a proposal or decision gate through intake; the map
authorizes nothing.
