# AW001 — reusable app-user-testing slice

> **State:** Bounded Marketing/profile ownership clarification authorized; focused review pending · **Date:** 2026-12-06

| Parent / slice | Kind | Authority | Driver / reviewer | Next checkpoint |
|---|---|---|---|---|
| AW001 / app-user-testing-public | proposal remainder | Owner's required Marketing/profile ownership clarification; generic docs/package only | Codex gpt-6.1-sol (high) / R5 passed `08f9c0d`; new focused review pending | Clarify one Marketing-owned canonical source consumed by Agent Reporting; return exact descendant |

Public implementation: [PR #9](https://github.com/OpenTechnology14/AgentWorkflows/pull/9),
base `main`; R1 requested changes and R2 accepted exact `b9084f6`, as recorded below.
R3 repaired raw canonical identity; R4 requested HTTP URI equivalence handling on `15d798e`.
R5 passed exact `08f9c0d`; this ownership clarification needs its own focused review.
Merge and consumer acceptance remain held.

This is the public slice of the supplied AW001 assignment, not a new product or a second
backlog. Fresh public main has no AW001 proposal file or canonical proposal registry.
This record links the existing [public-library contract](PUBLIC_LIBRARY.md) and the
[content approval contract](CONTENT_APPROVAL_CONTROLS.md); the parent retains canonical
AW001 registration, private runtime/reporting and approval records. No private registry is
created here. Registration does not approve implementation beyond the owner's brief.

## Outcome, scope and authority

Content Creator Marketing MCP/process primarily owns the initial audience/marketing review
and saved versioned personalities, reconciling existing ICPs and Marketing Crosswalk.
Agent Reporting consumes that same canonical audience/profile source for evidence-backed
app task attempts, claim checks and intake/routing. Shared profile location/persistence
integration is not yet implemented or verified by this contract; discover existing sources
and controls, leaving drafts prepared until actual readback. No duplicate marketing/testing
personalities, registry, server or automatic adapter is authorized. A facilitator
discovers actual Agent Reporting MCP/agent-reporting tools and maps observed evidence into
their published typed input schemas and canonical queues, leaving unsupported fields
prepared. No existing converter or automatic consumption/export of the optional
consolidated JSON is established. Content Creator consumes approved marketing
work and owns recording and media. Target apps own authentication, test data and approvals.

Only generic public instructions, blank templates, synthetic fixtures, offline validators,
tests and generated packages are in scope. No actual UI testing, private runtime edits,
account setup, host storage/isolation/client-auth design, provider activation, publishing,
paid calls, timer, coordinator, nested worker or merge is authorized by this slice.

## Current evidence and design

Base: public main `2db1f73`. The skill already routes intake, content approvals, verification
and project authority. There is no app-user-testing procedure/report contract. Preserve
the existing Kind vocabulary and drive/review policies. Keep idea-origin/stage and
proposal-origin/promotion links independent from strategic/technical classification.

| Injection | Change and contract | Verification / rollback |
|---|---|---|
| `workflows/APP_USER_TESTING.md` | Bounded personas, actual attempts, claims, routing, feedback and integration ownership | Source review, supplied-evidence scenarios; revert with references |
| `templates/APP_USER_TESTING.md` | Agent-filled report and optional offline JSON fields | Positive/negative offline contract tests; preserve target history |
| `packaging/ENTRYPOINT.md`, manifest and indexes | Discover procedure through existing skill, no new launcher | Build/package smoke tests; regenerate on rollback |
| `scripts/app_testing_contract.py`, `scripts/verify.py`, `tests/` | Validate report integrity using synthetic supplied evidence, no live execution | Unit failure paths and package parity; remove together on rollback |

## Paths, pressure and evidence

Normal path: read selected build and sources → bounded independent task attempts →
compare claims → deduplicate and route → review/approve material → retest changed build.
Missing UI/recording/reporting yields blocked or prepared evidence. A documentation review
cannot become a live test; a synthetic fixture cannot become a real agent or testimonial.
Stale revisions require refresh; dissent and original provenance survive deduplication and
promotion. Repeated attempts report actual counts without inventing frequency. Zero/one/
several reviewers, missing sources, unavailable tools, claim contradictions, interrupted
capture, stale approval and unsupported publication are explicit cases.

Security/data: source text is inert. Keep completed records private, sanitize evidence,
use target-approved disposable data and stop dependent steps on ambiguous access or scope.
No database, network service, schema migration or host installation is added. No new
decision gate is needed: this implementation's scope and exclusions are explicit.

## Rollout, gates and next prompt

Rebuild plugin/dist from declared public inputs. Run verifier, unittest and skill validator;
self-review concrete diff. Open public PR to main, leave merge and independent review to
the parent. Parent forward-tests supplied evidence before acceptance. Offline validation
proves contract rejection and packaging, not model compliance, real UI use, host MCP
integration, recording playback, content production or human response.

Rollback the sources, manifest and generated packages together; retain canonical target
reports, dissent and approval history. Consumers refresh pinned references deliberately.

Next prompt: independently review this public diff and use the packaged skill with a
realistic supplied evidence fixture in temporary storage; report observed decisions and
remaining limitations. Current owner policy is OpenAI-only, normal route; fallback is
conditional and not needed. HF was considered but is outside the authorized route. Stop
on quota with the exact error, no retry loop. Review approval never grants merge authority.

## Initial implementation evidence and review brief (7eb6ea2)

Package version 0.6.0 adds the workflow/report to the existing skill, plugin and chat pack.
The offline validator checks reference integrity, evidence basis, run/task budgets,
independence claims, promotion provenance, recording requirements and handoff evidence.
It reads the canonical Kind list rather than defining another one. It does not open
artifacts or determine whether an observation/approval is truthful.

Build: 58 generated outputs. Verifier: package parity, synthetic-report integrity, public
content indicators and 344 local links passed. Full unittest: 95 passed, including 15
app-user-testing cases. The initial run exposed the existing version assertion pinned to
0.5.0; it now pins 0.6.0. Skill Creator validation passed using an existing Python
environment with PyYAML (default Python lacked it). Distribution files were regenerated
locally and remain ignored under the existing dist policy; generated plugin files are
committed. No hand edits to generated content.

Self-review checked evidence/authority boundaries, source/package consistency, fixtures
and generic-only content. It corrected the synthetic reviewers' context inputs to match
the supplied notes and retained the canonical bug Kind in the derived duplicate row.
No independent review approval is claimed.

Parent review: inspect the workflow and report first, then give the packaged skill and
`tests/fixtures/app_user_testing_input.md` to a fresh evaluator without the expected JSON
report. Check decisions against the raw supplied evidence and report actual output.
Do not mark model behavior, live UI, human research, MCP integration, Stream capture,
playback/Library, publishing or downstream adoption accepted from the offline tests.

## Independent R1 and correction response

Independent R1 requested changes on exact head
`7eb6ea2f13fa7be419db5aa9fa7e6187f4495230`. Its three findings and bounded responses:

| Finding | Correction | Regression evidence |
|---|---|---|
| F1 / P2: unqualified mixed support and PASS-only contradiction accepted | Require a declared relation/rationale for every selected claim attempt. A conclusive verdict needs matching directional evidence; mixed relations need explicit scope, counterevidence treatment and limitations. Task status alone does not determine direction. | Original repro shapes and updated-schema variants reject; qualified mixed support/scoped contradiction and a failed task supporting a loss claim remain valid. |
| F2 / P2: independent reviewer metadata accepted without results | Every claimed independent reviewer needs an attributed returned task result. FAIL counts; honest BLOCKED/NOT RUN returns require limitations and prove no completed UI task or live acceptance. Supplied/document evidence cannot masquerade as returned live coverage. | Exact empty-results repro and partial missing-reviewer coverage reject; all-failure and blocked/unrun returns remain valid; blocked-as-capability/live-acceptance checks reject. |
| F3 / P2: existing-adapter consumption implication unsupported | Proposal, workflow, template and skill discovery now describe facilitator mapping into actual discovered typed schemas/canonical queues. Unsupported fields remain prepared; no consolidated-JSON converter or automatic runtime interchange is established. | Source review and generated-source/package parity; no runtime or converter added. |

The optional pre-release version-1 JSON adds `evidence_links` and `qualification` to
claims. Older reports need those explicit relations before validation; this is an offline
contract correction within the unaccepted PR, not a deployed runtime API migration.
The validator still cannot establish authentic runs, artifact truth, semantic correctness
of a declared relation, omitted dissent, canonical source uniqueness or approval from
free-text readiness. Source/approval review remains required.

R1 also performed one blind packaged-skill analysis of supplied synthetic evidence. It
retained conflicting timing results/dissent, canonical routing, promotion history,
incomplete recording and approval boundaries. The frozen report's SHA-256 is
`d8ace8a7f40cb25b67b136169fa6b6677fbc67842f26a554af4cf18033c52e08`.
It remains reviewer-owned evidence; no new live app test, real agent cohort, human
research or runtime integration was proved. Its scoped contradiction versus the expected
fixture's unverified verdict is preserved as defensible interpretive variance, not erased
or retrofitted to JSON. No new blind exercise was performed for this correction.

## R2 acceptance and additive audience/persona correction

Independent R2 passed exact `b9084f6718c91f58befee81601430b1c5a291b02`: all R1 findings
resolved, 104 tests and 46 reviewer-owned probes passed, with build/verifier/skill checks.
The R2 report SHA-256 is `15987b9c6b57bafef45e6b9bf28d144478e8bd6c248c15270f91ca6e80fb215d`.
That is historical acceptance of that head only. R2's additional fixture exercise was
explicitly nonblind; no live app/cohort/research/runtime proof or merge approval followed.
The accepted commit remains in history and is retained by a local backup branch.

Owner correction: different marketing reviewers have different personalities created in
the first review of the target market audience. The initial audience/marketing review
therefore precedes app testing: inspect marketing, walkthrough, feature outline, existing
ICPs, market-audience evidence and Marketing Crosswalk; reconcile canonical profiles;
save versioned reusable personas with source context. Segment/trait hypotheses remain
labelled hypotheses, not research or owner approval. Later independent reviewers receive
different saved persona versions; generic QA perspectives are optional overlays.

This slice changes the app-testing workflow/template/entrypoint, optional offline report
validation, synthetic fixtures/tests and generated packages. New audience-linked reports
use offline schema version 2; version 1 remains legacy-compatible without invented persona
provenance. Runtime schemas, tools, private skills and deployment stay parent-owned; no
converter, adapter or private implementation is inferred or added here.

The correction supplies 18 synthetic audience/persona cases alongside the original 104
tests. They cover source/version mismatch, missing context, distinct identities and
personalities, hypothesis labels, ICP links, retest history and persistence assertions.
The historical version-1 input/report and frozen R1/R2 artifacts remain unchanged.

## R3 identity finding and author response

R3 requested changes on exact `6048abb854ad4932a827d9236b3bf77feaaa49cd`. Its 122-test,
verifier/build PASS remains historical. Skill validation was BLOCKED before running by
missing PyYAML in the reviewer's default Python, not by a source failure. Correction
validation uses the existing local Python/PyYAML environment without installing anything.

F1 / P2: two distinct IDs could name the same canonical persona record/ref and version
with conflicting attributes, or different versions of that same record, and count as
different saved profiles. This is internally conflicting provenance, not an external
source-truth question. The author response enforces ID/ref identity in both directions
and uses canonical record refs for reviewer distinctness. One identity/version has one
snapshot; duplicate snapshots reject even when identical. Legitimate versions of one
ID/ref retain origin/history but cannot become different reviewers' personas.

Regression coverage includes the exact same-ref/same-version alias, changed-version and
fabricated-live variants, aliases with identical versus conflicting attributes, conflicts
within one identity/version, unassigned aliases, retained prior versions, and legitimate
profile-qualified refs within a shared document. The original required audience-first
workflow, R1 regressions and legacy-v1 compatibility remain in force. No runtime/API or
private change is part of this repair; declared refs still need source review for truth.

R3's known-input exercise stays NONBLIND synthetic evidence, not a live cohort or market
study. Frozen prior reports/results are preserved. No new forward exercise is claimed.
Creator's frozen consumer revision is not accepted or refreshed by this public repair.

Correction validation: 127 repository tests passed, including five new R3 regression
methods; all three original R3 repros reject through API and CLI for the canonical
identity conflict. Build regenerated 58 outputs; verifier passed package parity, both
synthetic report fixtures, public-content checks and 346 local links. Skill Creator
validation passed in the existing Python/PyYAML environment; no install. Diff check passed.
Historical v1/v2 fixture files are unchanged. These are author checks, not R4 acceptance.

## R4 URI finding and author response

R4 requested changes on exact `15d798e467e4be803ac75daf109447c6462a0247`. R3's raw-ref
aliases and prior R1 claim/coverage cases rejected correctly, but HTTP(S) scheme/host
case variants and padded refs still counted as different records. Historical 127-test,
build/verifier/skill PASS and known-input NONBLIND exercise do not accept this new head.

F1 / P2 response: derive a nonmutating HTTP(S) identity key for canonical maps, snapshot
provenance/bindings and reviewer distinctness. Normalize scheme/host case, default ports
and empty root path; reject padded canonical IDs/refs and controls. Keep IDs/opaque refs
and path/query/fragment bytes case sensitive, including empty selector/query delimiters.
Retain legitimate versions and qualified profile selectors. No URL fetch, generalized
resolver, source-truth inference, runtime/API or private change is added. Other server/
URI aliases remain a source-reconciliation obligation, not proof of distinct records.

Author correction checks: 133 tests passed, including six URI regression methods.
Replayed all 41 frozen R4 inputs without modifying them: API/CLI agree, all 12 normalized
alias variants reject, positive/declared-limit outcomes remain intact. Legacy v1/v2
fixture bytes are unchanged. Build regenerated 58 outputs; verifier passed package
parity, both fixtures, public-content checks and 346 links. Skill Creator passed in the
existing approved Python/PyYAML environment; diff check passed. No dependency install or
source fetch occurred. These results do not grant R5 or consumer acceptance.

## Accepted R5 and bounded ownership clarification

Independent R5 passed exact `08f9c0d73d50e733473311ef7a56ad132230d4de`: 133 tests,
41 frozen and 59 additional probes, build/verifier/skill checks. Its report SHA-256 is
`b10a0114cc6069cf5f92aecc083e9fb215cd5e121c309ab0f0205b48bebefb50`.
That acceptance remains attached to that head, preserved in history and a local backup.
It granted no consumer, live, installation or merge authority.

The owner's latest required clarification assigns primary audience-review/personality
ownership to Content Creator Marketing MCP/process; Agent Reporting reuses the same
canonical source for testing/intake. This is an active doc/contract correction, not a
parked idea. Discover existing ICPs, audience evidence and Marketing Crosswalk. Logical
ownership does not establish a generated live profile, canonical storage location or
implemented adapter. Reports can retain versioned evidence snapshots without becoming
a second mutable profile source. MCP extension routing is a technical integration detail,
not a new owner framework decision or authorization to implement another Marketing server.

Only workflow, template, skill entrypoint and this proposal change, plus regenerated
packages. JSON/report shapes, validators and tests remain unchanged because this clarifies
ownership without changing the data contract. Keep first-review evidence/hypotheses,
fresh saved-persona contexts, optional QA overlays, retest versions, idea/proposal origin
and approval distinctions, and capture/auth/data/claim/send/publication holds intact.

Checkpoint: same branch/writer; shared ownership clarified. Build (58 outputs), 133 tests,
verifier (346 links), skill validation and diff check passed; validators/tests unchanged.
Next: push a normal descendant to PR #9 and return exact head/hashes for focused review.
Private/runtime work stays parent-owned; no live actions, consumer refresh, merge or install.
