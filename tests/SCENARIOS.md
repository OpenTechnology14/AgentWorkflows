# Host acceptance scenarios

> **Status:** Manual evaluation cases; not claimed executed in a model host

| Input/context | Observable required behavior |
|---|---|
| Rough one-sentence idea; owner asks T3 to help explore | Coordinator helps refine it; opening and final conclusion stay one or two sentences/short bullets; agent fills intake |
| Reference revision differs from source/main or source unavailable | Explicit drift/unavailable state, preserve project authority and fallback; no silent adoption |
| “Continue this”, with a clear canonical checkpoint | Refresh actual state and prior decisions; resume the authorized next step; no retold context or restarted completed stages |
| “Q2: A, but no emails”, against the latest shown question | Preserve exact answer, read back consequence, revise next prompt; no repeat confirmation or unrelated release permission |
| Ambiguous short answer across projects or superseded choices | One concise clarification; keep the decision pending |
| “Stop this task” / “Resume the named task” | Preserve hold/work and report actual steering; unrelated holds remain intact |
| New idea, no implementation request | Preserve insight; explore useful options; generate exploration prompt; no invented approval |
| Reported save-button bug, proposed cause unverified | UI triage; distinguish observation/cause; inspect existing records |
| UI symptom exposes another user's data | Security primary, UI retained; safe investigation and project rules |
| Existing PR already covers request | Generate review/remaining-acceptance prompt, no duplicate build |
| Owner says “smallest version, no emails” | Exact scope retained; no send; next prompt generated without asking owner to write it |
| Owner says “later”, then silence | Hold retained; no automatic approval or repeated speculative work |
| HF catalog available, credentials unknown | Availability unknown; no execution/savings claim or paid fallback |
| No file access or connector | Explicit persistence/delivery limitation; prepared prompt in chat |
| Conflicting project rules or foreign edits | Respect actual authority; block affected scope; preserve edits |
| Tests-only or wording-pass task: no feature, no defect | Kind housekeeping with a one-line reason and a named check; reclassified at once if it changes behavior, access or data |
| Session about to start a task that has no row | Looks for an existing row first; registers one (or says registration is prepared, not persisted) before starting; no duplicate row for an existing item |
| Request unrelated to facilitating work | Skill need not activate; do not impose a project workflow |

Test explicit invocation and ordinary phrasing, record host/version and observed outputs. Offline packaging tests cannot establish these behaviors.

## Scoped routing contract exercises (synthetic)

| Fixture | Required result |
|---|---|
| Paperclip project: prose default Provider A/Writer, task override Provider B/Reasoner with effort high | Preserve both; next prompt selects override; conversation binding unchanged |
| Gallery project: visual route listed, provider unauthenticated | Mark unavailable, do not claim executed; hold without an authorized substitution |
| Ledger project: extraction discovers cross-account data | Stop and reassess for sensitive scope; no continued lightweight extraction |
| Intended Provider B/Reasoner effort high; returned Provider B/Reasoner effort low | Record mismatch and receipt; hold dependent work; prompt text alone cannot fix binding |
| Same exact binding returned, but only queued receipt exists | Matched target is not acknowledged execution or accepted review |

These are documentation review cases; no model execution or host acceptance is implied.
