# Agent work folder template

Create `agent-work/` at the repository root with these three files, then run `python3 scripts/agent_work.py render agent-work` from this library to make its README. Rules: [agent work folder](../workflows/AGENT_WORK.md). Dates are `YYYY-MM-DD`; ids are letters, digits, dots, dashes and underscores.

`agent-work/proposals.json`

```json
{
  "schema": "agent-work/1",
  "project": "[[project name]]",
  "updated": "[[YYYY-MM-DD]]",
  "proposals": [
    {
      "id": "[[P-001]]",
      "title": "[[short title]]",
      "feature": "[[One plain sentence, at most 30 words, saying what the feature lets someone do.]]",
      "too_big": false,
      "feature_from": "request",
      "doc": "[[docs/proposals/P-001.md]]",
      "status": "proposed",
      "agent_work": null,
      "priority": "P2",
      "priority_source": "suggested",
      "priority_set_on": null,
      "rank": 1,
      "decisions": ["[[P-001-D01]]"],
      "blocked_by": [],
      "updated": "[[YYYY-MM-DD]]"
    }
  ]
}
```

Each proposal adds one small feature, and `feature` says what it does in the requester's own words, in one plain sentence; `feature_from` is `request` when the line uses the requester's words and `summary` when no record of them was found; set `too_big` to true when the request is ambitious, and the owner decides whether to approve it as it is or split it. `priority_source` stays `suggested` until the owner sets the priority in a [priority alignment](../workflows/AGENT_WORK.md#priority-alignment) review; then it is `owner`, with `priority_set_on`. `rank` orders proposals awaiting approval, from 1, and is unique among them.

An owner approval for agent work replaces `null` with `{"approved": true, "on": "YYYY-MM-DD", "owner_words": "the owner's words"}`.

`agent-work/decisions.json`

```json
{
  "schema": "agent-work/1",
  "project": "[[project name]]",
  "updated": "[[YYYY-MM-DD]]",
  "decisions": [
    {
      "id": "[[P-001-D01]]",
      "proposal": "[[P-001]]",
      "question": "[[One plain question?]]",
      "suggested": "[[one to three words]]",
      "state": "open",
      "answer": null,
      "answered_on": null,
      "reasoning": "[[docs/proposals/P-001.md#reasoning-for-p-001-d01]]",
      "blocks": []
    }
  ]
}
```

`agent-work/human-tasks.json`

```json
{
  "schema": "agent-work/1",
  "project": "[[project name]]",
  "updated": "[[YYYY-MM-DD]]",
  "tasks": [
    {
      "id": "[[OP-001]]",
      "title": "[[what the person does]]",
      "priority": "P1",
      "difficulty": "easy",
      "needs": "[[device, account or knowledge it needs]]",
      "parent": "[[P-001]]",
      "start_here": true,
      "done_evidence": "[[what shows it is done]]",
      "state": "open"
    }
  ]
}
```
