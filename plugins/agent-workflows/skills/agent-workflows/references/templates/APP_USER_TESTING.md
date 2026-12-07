# App-user-testing report

> Agent-filled template. Completed evidence and runtime references stay private.
> Procedure: [app task testing](../workflows/APP_USER_TESTING.md).

## Scope and inputs

- Canonical parent/assignment, existing report/source IDs, actual authority and holds:
- Evidence basis: live agent attempts / document review / supplied synthetic fixture:
- Target project, build/commit, edition, environment, checked time:
- Walkthrough, feature outline and current marketing assets: exact refs/revisions or unavailable:
- Tasks/audience, selected claims, expected results, authorized test data and cleanup:
- Actual tools/access and limitations; unavailable input and affected coverage:

## Independent coverage and attempts

Suggest novice, experienced operator and critical marketing-claim reader. Adjust count
with uncovered-risk rationale, finite run/task budget and stop condition. Zero runs is
valid when blocked or doing document-only work; never manufacture a reviewer.
For claimed independent live reviews, every reviewer needs an attributed returned task
result. FAIL counts as observed coverage; BLOCKED/NOT RUN needs the actual limitation
and proves no completed UI task. Reviewer metadata alone is planned/unverified coverage.

| Reviewer ID | Persona | Actual run / model and options | Fresh-context reference and supplied sources | Real agent, document reviewer or fictional fixture | Limits |
|---|---|---|---|---|---|
| <ID> | <perspective> | <actual binding or unavailable> | <initial task/context; no peer conclusions> | <basis> | <shared context, tool gaps> |

| Attempt ID / reviewer | Task / initial state / actual UI action | Expected | Observed | Result | Evidence type and artifact refs | Limitations |
|---|---|---|---|---|---|---|
| <ID> | <task and observed control, or no UI attempt> | <outcome> | <actual result> | PASS / FAIL / BLOCKED / NOT RUN | <live UI observation, document, supplied synthetic evidence> | <scope> |

Recording requested? If yes, include Stream recording-start evidence, finalized playable
asset verification and Library handoff. Without all three: INCOMPLETE. Record playback
check and limitations. Screenshot/trace/mock evidence does not complete a recording.

## Claims and prioritized routing

| Claim ID / exact source revision | Claim | Capability / attempt IDs | Supported, contradicted or unverified within scope | Limits |
|---|---|---|---|---|
| <ID/ref> | <exact wording> | <evidence> | <verdict> | <build/edition boundary> |

Explain each selected attempt's relation to the claim, not just its task PASS/FAIL.
Conclusive mixed evidence needs explicit scope, counterevidence treatment and limitations;
retain the contrary observation even when qualified support is appropriate.

Use canonical queues; this table is a derived view. Each row resolves to one source record.
Deduplicate with linked provenance and retain dissent, including conflicting observations.

| Canonical source ID / link / revision | Finding route / existing Kind | Destination | Priority rationale | Readiness / owner decision needed | Next prompt |
|---|---|---|---|---|---|
| <source> | <route / Kind from work-types workflow> | <existing marketing, idea or project queue> | <impact, actual repeatability, claim severity, reach, dependencies, confidence, effort/cost or unknown> | <prepared/persisted; gate if any> | <bounded action> |

For each finding keep independent provenance:

```text
idea_origin: {source_id, stage, history_refs} or null
proposal_origin: {source_id, canonical_ref, history_refs} or null
classification: strategic | technical | both | unclassified
row_creator_origin: <existing origin field; do not repurpose it>
promotion: {canonical_proposal_ref, idea_backlink_ref, history_refs} or null
duplicate_of: <canonical ID> or null
dissent_refs: [<contrary evidence/source>, ...]
```

No idea answer changes proposal approval. Promotion retains history and links the canonical
project proposal. Findings from supplied fixtures are illustrative routing only.

## Feedback, media and reporting handoff

- Canonical updates proposed/applied and exact readback evidence; missing access:
- Material/change approval ref and revision; drafting versus production/publication authority:
- Retest task/claim IDs, changed build/content ref, actual result or NOT RUN:
- Content Creator Stream/Creator/Library handoff and remaining media checks:
- Agent Reporting MCP/agent-reporting tool availability, supported report/view fields and readback:
- Actual tool/schema discovery and mapping; unsupported report fields left prepared:
- Remaining coverage, dissent, unknown cost, concrete next prompt and stop condition:

## Optional offline JSON report (version 1)

For offline consistency checks, supply a JSON report with the following fields. This is
an evidence contract, not a runtime API or a substitute for narrative review. The source
checkout's `scripts/app_testing_contract.py` validates it without launching agents/tools.
No existing converter or automatic runtime consumption/export of this consolidated JSON
is established. The facilitator maps evidence into discovered tools' published typed input
schemas and canonical queues; unsupported fields remain prepared.
The helper is not installed by the skill. Markdown-only reports follow the same evidence
rules; the host does not need Python to use this workflow.

| Field | Shape / meaning |
|---|---|
| `schema_version`, `basis`, `live_acceptance` | `1`; `supplied_fixture`, `document_review` or `live_agent_attempts`; boolean, false except where separately accepted live with `acceptance_ref` |
| `target` | `project_ref`, `build_ref`, `edition`, `environment`, `checked_at` strings |
| `sources` | `walkthrough`, `feature_outline`, `marketing_assets` strings (explicit `unavailable: reason` allowed) |
| `coverage` | `rationale`, `stop_condition` strings; nonnegative `max_runs`, `max_task_attempts` integers; `independent_reviews` boolean, true only for actual independent live agent runs with attributed returned task results for every reviewer, including honest blocked/unrun outcomes |
| `reviewers[]` | Unique `id`, `persona`, `run_ref`, `model`, `context_ref`; `model_options` object; `fresh_context` boolean; `context_sources[]`, `limitations[]` |
| `attempts[]` | Unique `id`, `reviewer_id` or null when no reviewer; `task`, `initial_state`, `action`, `expected`, `observed`; `status` PASS/FAIL/BLOCKED/NOT RUN; `evidence_type` live_ui/document/supplied_fixture/none; `evidence_refs[]`, `limitations[]` |
| `claims[]` | Unique `id`, `text`, `source_ref`; `verdict` supported/contradicted/unverified; `attempt_ids[]`, `limitations[]`; `evidence_links[]` with exactly one `{attempt_id, relation, rationale}` per selected attempt; `relation` supports/contradicts/inconclusive/outside_scope; `qualification` null or `{scope, counterevidence}` |
| `routes[]` | Unique `id`; `source_id`, `source_ref`, `source_revision`, `kind`, `finding_route` content_gap/usability_defect/idea/proposal_change; `destination_ref`, `readiness`, `owner_decision_needed` boolean; `attempt_ids[]`, `provenance_refs[]`, `dissent_refs[]`; `duplicate_of` or null; `next_prompt` |
| Each route's `priority` | Strings `impact`, `repeatability`, `claim_severity`, `reach`, `dependencies`, `confidence`, `effort`, `cost`; unknown allowed with what settles it |
| Each route's `origin` | `idea` null or `{source_id, stage, history_refs[]}`; `proposal` null or `{source_id, canonical_ref, history_refs[]}`; `classification` strategic/technical/both/unclassified |
| Each route's `promotion` | null or `{canonical_proposal_ref, idea_backlink_ref, history_refs[]}`; requires both origins; preserves idea history |
| `recording` | `requested` boolean; `status` NOT REQUESTED/INCOMPLETE/COMPLETE; `stream_start_ref`, `finalized_asset_ref`, `library_ref` null or string; `playback_verified` boolean; `limitations[]` |
| `handoff` | `reporting_state` prepared/persisted/unavailable; `readback_ref` null or string; `publication_authorized` boolean; `approval_ref` null or string; `retest_status` PASS/FAIL/BLOCKED/NOT RUN; `retest_ref` null or string; `next_prompt` |

Directional links require observed results; BLOCKED/NOT RUN cannot support or contradict
a claim. Task status does not set claim direction. A conclusive verdict needs matching
directional evidence; mixed relations also require qualification and nonempty limitations.
For example, keep an immediate-reload failure linked as counterevidence when supporting
only the delayed-reload condition. State why the limited condition does not verify the
original unconditional claim. A blocked review outcome cannot establish live acceptance.

The validator checks declared evidence integrity and references, not whether a referenced artifact
exists or proves a claim. Live recording completion still requires human/agent inspection
of actual Stream, playback and Library evidence. Supplied fixture refs never prove it.
