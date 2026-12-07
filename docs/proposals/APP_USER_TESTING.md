# AW001 — reusable app-user-testing slice

> **State:** Public implementation ready for independent review · **Date:** 2026-12-06

| Parent / slice | Kind | Authority | Driver / reviewer | Next checkpoint |
|---|---|---|---|---|
| AW001 / app-user-testing-public | proposal remainder | Owner's bounded implementation brief; public instructions/packages only | Codex gpt-6.1-sol (high) / parent independent Codex review, not started | Reviewable public PR and supplied-fixture forward test |

Public implementation: [PR #9](https://github.com/OpenTechnology14/AgentWorkflows/pull/9),
base `main`; self-reviewed, independent review/forward-test pending, merge held.

This is the public slice of the supplied AW001 assignment, not a new product or a second
backlog. Fresh public main has no AW001 proposal file or canonical proposal registry.
This record links the existing [public-library contract](PUBLIC_LIBRARY.md) and the
[content approval contract](CONTENT_APPROVAL_CONTROLS.md); the parent retains canonical
AW001 registration, private runtime/reporting and approval records. No private registry is
created here. Registration does not approve implementation beyond the owner's brief.

## Outcome, scope and authority

Give an assistant a reusable procedure and report template for evidence-backed app task
attempts, marketing claim checks and prioritized routing into existing queues. A local
Agent Reporting MCP and its agent-reporting skill may consume this contract through their
existing adapter. Content Creator consumes approved marketing work and owns recording and
media. Target apps own authentication, test data and approvals.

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
| `templates/APP_USER_TESTING.md` | Agent-filled report and structured interchange fields | Positive/negative offline contract tests; preserve target history |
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

## Implementation evidence and review brief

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

Checkpoint: branch `codex/app-user-testing-workflow`; step 3/3; last action: opened and
linked public PR #9 after offline validation and self-review; blockers: independent parent
review/forward-test before acceptance; next: return exact head/check state and keep merge held.
