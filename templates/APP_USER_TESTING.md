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

## Initial audience review and saved persona provenance

Primary logical owner: Content Creator Marketing MCP/process. Agent Reporting reuses the
same canonical audience review/persona refs and versions for testing/intake. Discover
existing ICPs and Marketing Crosswalk; canonical profile location/persistence integration
is not yet implemented or verified by this contract. Record actual discovery/readback or
prepared-only status. Evidence snapshots retain source ownership and do not create
marketing/testing personality copies, another registry/server or an automatic adapter.

- Audience/marketing review source ID/ref/version; first-review ref and history:
- Marketing, walkthrough, feature outline, existing ICPs, market-audience evidence and
  Marketing Crosswalk: exact refs/versions, unavailable inputs and resulting limits:
- Existing ICP/persona reconciliation: canonical matches reused, justified extensions,
  duplicate checks and unresolved source gaps:
- Target segments and source evidence; hypotheses clearly separated from research/approval:
- Saved persona snapshots and actual persistence/readback, or prepared-only drafts:

For each reusable persona fill source ID/ref/version, first audience-review ref/version,
ICP links, source context and history. Record target segment, goals/jobs, experience/
context, constraints/budget, decision criteria, expectations/frictions, personality,
communication style and review style. Attribute each field to evidence or a labelled
hypothesis with its reason. Persona use does not approve a segment, proposal or claim.

One canonical source ID maps to one profile-qualified `source_ref`, and the reverse holds
across versions. Shared documents need record selectors/anchors in refs, not a different
ID pointing to the same document record. A same-identity/version snapshot appears once;
conflicting or identical duplicates reject. Multiple versions are retained history and
cannot count as different assigned personas, even under aliases or changed attributes.
HTTP(S) identity keys normalize scheme/host case, default port and empty root path only;
raw evidence is not rewritten. Padded IDs/refs and control characters reject. IDs, opaque
refs and path/query/fragment values remain case sensitive; empty query/fragment delimiters
are retained. Other URI/server aliases are not resolved: reconcile uncertain equivalence
to one canonical declared record ref before claiming diversity, without fetching sources.

## Independent coverage and attempts

Select different saved first-review persona versions with source context. Start with three
only when representative segment coverage justifies it; record a bounded rationale for
the actual count and gaps. Novice/operator/claim-reader are optional QA overlays, never
personality substitutes. Zero runs is valid when blocked or doing document-only work.
Fresh contexts share no peer conclusions or predetermined verdicts. Never manufacture a reviewer.
For claimed independent live reviews, every reviewer needs an attributed returned task
result. FAIL counts as observed coverage; BLOCKED/NOT RUN needs the actual limitation
and proves no completed UI task. Reviewer metadata alone is planned/unverified coverage.

| Reviewer ID | Saved persona ID/ref/version and optional QA overlay | Actual run / model and options | Fresh-context reference and source context | Real agent, document reviewer or fictional fixture | Limits |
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
- Retest persona/audience versions retained; explicit new versions and reasons for updates:
- Content Creator Stream/Creator/Library handoff and remaining media checks:
- Agent Reporting MCP/agent-reporting tool availability, supported report/view fields and readback:
- Actual tool/schema discovery and mapping; unsupported report fields left prepared:
- Remaining coverage, dissent, unknown cost, concrete next prompt and stop condition:

## Optional offline JSON report (versions 1 and 2)

For offline consistency checks, supply a JSON report with the following fields. This is
an evidence contract, not a runtime API or a substitute for narrative review. The source
checkout's `scripts/app_testing_contract.py` validates it without launching agents/tools.
No existing converter or automatic runtime consumption/export of this consolidated JSON
is established. The facilitator maps evidence into discovered tools' published typed input
schemas and canonical queues; unsupported fields remain prepared.
The helper is not installed by the skill. Markdown-only reports follow the same evidence
rules; the host does not need Python to use this workflow.

Version 2 adds audience-review/persona provenance to the existing report. New audience-
linked reports use it. Version 1 remains valid legacy evidence without audience linkage;
do not invent profiles, infer audience coverage or silently upgrade old runs. A version-1
report carrying the new fields is rejected so they cannot bypass version-2 validation.
The report schema versions are unrelated to any runtime or plugin version.

| Field | Shape / meaning |
|---|---|
| `schema_version`, `basis`, `live_acceptance` | `1` (legacy) or `2` (audience-linked); `supplied_fixture`, `document_review` or `live_agent_attempts`; boolean, false except where separately accepted live with `acceptance_ref` |
| `target` | `project_ref`, `build_ref`, `edition`, `environment`, `checked_at` strings |
| `sources` | `walkthrough`, `feature_outline`, `marketing_assets` strings (explicit `unavailable: reason` allowed) |
| `coverage` | `rationale`, `stop_condition` strings; nonnegative `max_runs`, `max_task_attempts` integers; `independent_reviews` boolean, true only for actual independent live agent runs with attributed returned task results for every reviewer, including honest blocked/unrun outcomes |
| `reviewers[]` | Unique `id`, `persona`, `run_ref`, `model`, `context_ref`; `model_options` object; `fresh_context` boolean; `context_sources[]`, `limitations[]` |
| Version-2 `audience_review` | `source_id`, `source_ref`, positive integer `version`; `state` prepared/saved/supplied; `readback_ref` required when saved; `input_refs` object with strings for marketing_assets/walkthrough/feature_outline/existing_icps/market_audience_evidence/marketing_crosswalk (explicit unavailable reasons allowed); `icp_reconciliation` object `{outcome, source_refs[], rationale}` with outcome reused/extended/none_found/unavailable; `personas[]` |
| Each version-2 persona | `source_id`, `source_ref`, positive integer `version`, `origin_review_ref`, positive integer `origin_review_version`, `history_refs[]`, `source_context_refs[]`, `icp_source_refs[]`; `attributes` object described below. Versions above 1 need `change_note` and prior history. Keep immutable snapshots and first-review origin; more than one version of the same canonical profile may be retained. |
| Persona `attributes` | Each of target_segment/goals_jobs/experience_context/constraints_budget/decision_criteria/expectations_frictions/personality/communication_style/review_style is `{value, basis, source_refs[], hypothesis_note}`. Value is nonempty text; basis documented/hypothesis. Documented needs source refs in the persona context; hypothesis needs a reason and is not verified research or approval. |
| Version-2 reviewer assignment | `persona_ref` is `{source_id, source_ref, version}` matching a recorded snapshot. Different reviewers use different canonical profiles, not relabelled clones or identical personality/communication/review-style triples. Shared individual traits are allowed. `context_sources[]` includes the audience review, persona ref and its source context. Optional `qa_overlay` names task emphasis. Live reviewers require saved/read-back profiles; fixture assignments remain supplied evidence. |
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
Persona/source/version validation checks declared linkage and distinct profiles, not actual
market representativeness, truthful sourcing, storage or audience/owner approval.
