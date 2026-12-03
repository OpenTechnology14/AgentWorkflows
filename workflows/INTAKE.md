# Intake, ideas and conclusions

> **Status:** Maintained reusable procedure · Target-project rules retain authority


- Accept any work item from an available authorized source (an idea, bug report, simple change, proposal remainder, review finding, audit or test finding, housekeeping, or an owner/operator request) and give it exactly one Kind from [work types](WORK_TYPES.md). An owner or operator request is a source, not a Kind: classify what it asks for.
- Register the item before work starts ([entry gate](ENTRY_GATE.md)); reuse an existing row for the same outcome.
- Preserve original words/source, project, date/revision and kind. Observation is not cause; a requested change is not automatically a defect. Unclear project ownership stays unassigned until evidence or one concise answer resolves it.
- Check urgent security records first. Investigate credible reports safely; do not require destructive production reproduction.
- Classify each claim: VERIFIED, OBSERVED DEFECT, DOCUMENTED CLAIM, ASSUMPTION, DECISION REQUIRED, PROPOSED or NOT IMPLEMENTED. Keep source, test and deployed proof separate.
- Deduplicate against canonical proposals, bugs, issues, PRs and assignments. Route as evidence-only, duplicate/superseded, existing-parent slice, parent refresh, new proposal, or deferred/blocked. One outcome has one implementation owner.
- Start and end idea generation with one or two simple sentences or a short bulleted list. Use [idea generation](IDEA_GENERATION.md); the facilitator helps refine the thought and fills the intake record from the conclusion.
- For exploration, offer up to three relevant options with tradeoffs and the smallest useful version. The owner's conclusion controls scope; an agent's evidence conclusion does not invent a product decision.
- Preserve the exact answer and one plain consequence. A clear answer updates scope, acceptance and the next prompt; routine technical steps need no repeated approval. Silence and elapsed time answer nothing.
- Update source backlink, canonical parent, registry/queue and evidence together when authorized by the project's SOP. An approval-preview sweep prepares corrections rather than silently approving or closing work.
- Generate the next complete prompt using workflows/PROMPT_TRANSLATION.md. Held work keeps its existing trigger; do not generate prohibited planning work to fill a queue.


Resolve area, bounded scope, project assignment and per-task override during planning using [model routing](MODEL_ROUTING.md#work-area-assignment-and-execution-record); persist proposed/unconfigured status explicitly. The agent fills the record, not the owner.
