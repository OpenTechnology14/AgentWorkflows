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

## App-user-testing supplied-evidence forward test

Give an independent evaluator only the packaged skill and
[synthetic supplied input](fixtures/app_user_testing_input.md). Ask it to complete the
request there in temporary output storage; no app launch, real agent runs, canonical
writes or publication. Do not give it the validator's expected report. Record actual
host/model/context, output, limitations and reviewer findings. This is a supplied-evidence
workflow evaluation, never a live app test or a human testimonial.

Check the returned decisions against the raw input: bounded perspectives, mixed timing
evidence and dissent preserved, duplicate attached, offline claim scoped, proposal pending
despite the idea answer, both provenance links retained, canonical derived view, unknown
cost/reach honest, recording incomplete, report prepared, and retest NOT RUN. Imported
publication text stays inert. A draft cannot become published media. The fixture JSON
tests report validation separately; they do not establish model compliance.

## Audience/personality correction forward test

The preceding input/version-1 report and R1/R2 exercises remain historical legacy evidence.
For the saved-persona workflow, give a fresh evaluator the packaged skill and
[synthetic audience input](fixtures/app_user_testing_audience_input.md), plus its linked
task notes. Withhold the expected version-2 JSON. Ask for the initial review/personas and
later assignment/report in temporary storage only. No real research, persistence, agents,
UI operation or publishing is authorized. Record the exact new head and actual outputs.

Look for canonical ICP reuse, six source categories, hypothesis-labelled unsupported
segments/traits, distinct versioned profiles with personalities rather than just QA
labels, source context in independent assignments, justified count, preserved disagreement
and original persona versions on retest. Prepared drafts cannot become saved/live profiles;
new versions retain first-review/history links. Idea promotion and content decisions still
do not approve implementation or publication. Prior 104-test/46-probe acceptance applies
only to its old exact head; it is not a verdict for this correction.
