# Open owner decisions, indexed projects

> **Status:** Generated index. **Do not edit by hand.** Derived from each project's own gate tables at the revisions below; the sources stay the authority.
> Refresh with `python3 scripts/questions_index.py --refresh --advance` (needs network and `gh`, or `--local "Project=/path"`). `scripts/verify.py` fails if this file, the data or the registry disagree.

Only the projects in the Sources table are covered; a project that is not listed is not empty, its decisions are still in its own tables. Each row is one open decision, with the Question as its source wrote it. The ID links to the source row at the pinned revision. Cells are shortened here, and a link in a cell is reduced to its label; the source row has the full text. A dash means the source table has no such column or its cell is empty. A row whose State starts with a closed word (Resolved, Answered, Done, …) is left out and counted. A gate in the two-tier shape (workflows/DECISIONS.md in the AgentWorkflows library) shows its question and its suggested answer here, one to three words, nothing else. The Two tiers column is `yes` when the question and the suggested answer are in that shape and the same document has a section headed `Reasoning for <ID>` that names the suggested option and holds the context, the prerequisites, eight lines for every option, the trade-offs table, the downstream impact, the cost of deferring and the worst case; otherwise it says which tier is not there yet. The Reasoning column links that section at the pinned revision. Gates written before the rule are listed in reporting/questions/reasoning_baseline.json, which may only shrink. The hand-written short list of what to ask next stays in [QUESTIONS.md](QUESTIONS.md).

## Sources

| Project | Repository | Revision | Files | Open decisions | Closed rows left out |
|---|---|---|---|---|---|

**0 open decisions** across 0 indexed project(s). 0 are in the two-tier shape and 0 are not yet.

## Not indexed

Nothing: every Question line in an indexed source was read as a decision or as a closed row.
