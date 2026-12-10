# Skill gap map: skills against a codebase

> **Status:** Maintained reusable procedure · Target-project rules retain authority

A skill gap map answers two questions for one codebase: **which skills should be loaded for which part of it**, and **where the
project has no coverage yet**. It is a data file plus a checker, not a mandate to adopt any skill.

## Rules

1. **The project wins.** Order of authority: the owner's explicit instruction, the project's own instructions and
   repo-local skills, then any skill from outside. A repo-local skill with the same name hides the outside one.
2. **Evidence or it did not happen.** Every row cites files in the project. A row without evidence is rejected.
3. **Considered is not adopted.** `not-applicable` and `deferred` are valid answers and carry a reason. Deferred rows name the
   event that reopens them. A project's recorded decision (for example CI deliberately deferred) is respected, not reopened.
4. **Read-only.** Mapping never installs a skill, changes settings or edits the project.
5. **Vetted before admitted.** A candidate from outside records its licence and source, and is scanned
   before it can leave `candidate`. Share-alike or unlicensed material is link-only.
6. **Gaps become proposals.** A `gap` row turns into a proposal or decision gate through [intake](INTAKE.md); the map does not
   authorize work.

## Statuses

| Status | Meaning |
|---|---|
| covered | The project already does what the skill teaches; cite where |
| partial | Some of it is covered; say what is missing |
| gap | Nothing covers it and it would help; becomes a proposal |
| deferred | Wanted later; names the event that reopens it |
| not-applicable | Does not fit this project; says why |

## Method

1. Scan: `scripts/skill_gap_map.py --scan REPO` lists the repo's top-level areas, repo-local skills and commands, and stack
   marker files, as a starting JSON.
2. Add the candidate skills (from a catalog or a recommendation) with `source: candidate`, licence and source.
3. For each skill, decide the status from the project's own files and cite evidence.
4. `--check MAP --repo REPO` fails on missing evidence, unclaimed source areas, deferred rows without a trigger, and
   candidates without a licence.
5. `--render MAP` prints a Markdown table for people. The JSON is the source; do not hand-edit the table.
6. Review the gaps with the owner as decision gates ([decision gates](DECISIONS.md)); record answers in the project's own records.

## Tool

Offline, standard library only. Coverage means every top-level source directory is claimed by at least one skill's
`appliesTo` or listed in `ignoreAreas` with a reason, so a new directory with no skill mapped is surfaced.
