# Model routing and usage

> **Status:** Maintained reusable procedure · Target-project rules retain authority


- Choose the driver by capability fit first ([model fit](MODEL_FIT.md)), then name a stronger-or-equal reviewer ([drive/review](DRIVE_REVIEW.md)).
- Read the target's model/skill policy and actual available provider catalog. Do not hardcode a universal model tier, infer credentials from a catalog, or quote current prices from memory.
- For each assignment, record HF considered, suitability, actual availability, reason, data boundaries, finite limits, reviewer and fallback. Use workflows/HF_ROUTING.md as the shared detailed contract.
- Bounded extraction, classification and pattern-based drafts may suit HF when review/rework cost justifies them. Security, architecture, cross-project judgment and acceptance use the project's capable route.
- Never fragment a complex task to bypass routing rules. Development-assistant routing does not change the product's own model or “no AI” behavior.
- Default to one bounded HF draft attempt with tool/time/output limits and capable review. No HF/Ollama fix-until-green loops; preserve work and escalate on failure/timeout/empty output/scope growth.
- Compare whole-task effort including setup, retries, review and rework. Label estimates vs measured usage; no promised savings or free/unlimited claim without evidence.
- Refresh only selected context and regenerate only materially changed prompts. Unchanged snapshots, dormant backlog pre-generation and repeated idle wakes consume usage without progress.

## Work-area assignment and execution record

During intake/planning identify the area **and bounded scope**, then resolve the project's current assignment and task override. Areas may include prose, repetitive extraction, visual acceptance, ordinary code/tests, sensitive native/auth/data work, integration or independent review. These are scope examples, not universal model or approval tiers. The current conversation/composer model is a separate binding; changing a reporting assignment does not change it.

Extend the existing [drive/review row](../templates/ROW_SCHEMA.md#drive-and-review-fields), rather than creating a competing routing policy. The private/project assignment view records:

- Area, scope/limits, status (`assigned`, `proposed`, `unconfigured` or `unavailable`), exact provider instance/model/options and assignment revision.
- Review route and required checks, capability-fit reason, catalog checked time/revision and authentication/availability evidence. A listed model alone does not prove authentication or task qualification.
- Escalation trigger, specifically authorized substitutions (or hold), record maintainer and who may change authority. Reassess on scope, data boundary, source or availability change.
- Per-task override and its authority, effective chosen assignment, and **actual** returned provider/model/options, kept separate from the area default/proposal. Preserve earlier task execution evidence.

Read live host catalog descriptors, search when the short catalog omits a model, and validate exact option IDs/values. Choose by capability fit and project review bar; names alone establish neither. Resolve unavailable routes within already authorized substitution boundaries; otherwise hold the affected dispatch and report it. Do not globally pin all areas to the current chat model or silently spend on a paid fallback. Existing project coding defaults and sensitive-path requirements retain authority. HF is eligible only when assignment, data boundaries, availability and current owner direction permit it; never mandatory merely because it was considered.

Generated [prompts](../templates/AGENT_PROMPT.md) carry the effective assignment, source and scope limits. Before dispatch validate intended target; after response reconcile provider, model, options and actual workspace. For an authorized T3 delegated task requiring model options, use app-owned `delegate_task` with `target.options`; model names in prose cannot apply options. If returned binding differs, mark `mismatch`, preserve the receipt and hold dependent execution until corrected through an authorized route. Record requested/delivered/acknowledged/executed separately. Prefer native MCP; if unavailable use only the host's documented CLI bridge and report its actual connection evidence. A prepared prompt is not dispatch or execution. No new workers are required to maintain these records.

The model/skill matrix and a route selection grant no product approval and change no hold or release gate. Generic bridge implementation, when separately proposed, remains in that proposal; this contract does not authorize migration.
