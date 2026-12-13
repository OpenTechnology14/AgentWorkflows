# Agent work folder, one-feature proposals and priority alignment

> **Status:** Owner-directed draft · **Date:** 2026-12-13

**Feature:** Every project keeps its proposals, open questions and hands-on tasks in the same three small files, so one overview can show them all.

The owner asked to rebuild how projects record agent work so each project holds its own records in one shape, and the overview reads them directly instead of from copies. With that, the owner asked for two rules: every proposal adds one small feature described in the simplest words anyone could understand, and a regular priority alignment review where the owner approves and orders proposals.

## Contract

| ID | File |
|---|---|
| `AW-POLICY-AGENT-WORK-01` | [`workflows/AGENT_WORK.md`](../../workflows/AGENT_WORK.md) |
| the template | [`templates/AGENT_WORK.md`](../../templates/AGENT_WORK.md) |
| the feature line in proposals | [`workflows/PROPOSALS.md`](../../workflows/PROPOSALS.md), [`templates/PROPOSAL.md`](../../templates/PROPOSAL.md) |
| the checker and renderer | [`scripts/agent_work.py`](../../scripts/agent_work.py) |
| a worked example | [`examples/agent-work/`](../../examples/agent-work/README.md) |
| tests | [`tests/test_agent_work.py`](../../tests/test_agent_work.py) |

## What changes

- **One folder per project.** `agent-work/` holds `proposals.json`, `decisions.json` and `human-tasks.json`, plus a generated `README.md`. The proposal documents keep the prose; the files keep the state.
- **One feature per proposal, in the requester's words.** Each row has a `feature` line: one sentence, at most 30 words, written from the request that asked for it, with no code, paths, ids or markup. An ambitious request is said plainly and marked `too_big`; the owner can approve it as it is or ask for a split. Existing proposals are brought in line too, from the requester's own words where a record exists; `feature_from` says whether a line is their wording (`request`) or a plain summary (`summary`).
- **Two-part proposals.** Each proposal document opens with **For the owner** (the feature line in the owner's words, how ambitious it is, and whether the wording is theirs) and puts everything else under **Code notes for agents**.
- **Priority alignment.** Each row has a priority, whether that priority is the agent's suggestion or the owner's choice, and a rank among proposals awaiting approval. The agent prepares a ranked list with plain feature lines and one-line reasons; only the owner's words approve, reorder or set a priority. Agents then take ready work by priority, then rank.
- **Approval stays the owner's.** Approval for agent work is recorded with the date and the owner's own words, and a suggested priority never makes a proposal ready.

## Not in this change

- Moving any project's existing proposals into the folder. Each project does that in its own repository, under its own rules, and each move writes each row's feature line from the requester's own words where a record exists.
- The overview builder that reads the folders. It lives with the overview, not in this library.
- The rhythm of the priority alignment review. The owner picks it; the policy only says it is regular and when the list has changed enough to matter.

## Verification

```bash
python3 scripts/agent_work.py check examples/agent-work
python3 scripts/agent_work.py render examples/agent-work --check
python3 scripts/build.py
python3 scripts/verify.py
python3 -m unittest discover -s tests -v
```
