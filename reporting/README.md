# Agent reporting — work with me

> **Status:** Agent-maintained intake and prompt translation · **Reviewed:** 2026-10-27
> **Home:** [Agent Workflows](../README.md) · **Owner:** your project coordinator

**Start with your own work map** ([WORK_MAP.md](WORK_MAP.md)). Proposals, bugs, backlogs and open PRs enter the same process; order them as you choose.

**Your job: ideas, insights and decisions. The facilitator’s job: all AI prompting and work translation.** A bug report, a small change, a new idea, a proposal or a review finding can enter the same process. The facilitator investigates, summarizes a simple conclusion, generates the next prompt and continues within existing authority. You do not fill templates or copy prompts between agents.

Read the [translation process](../workflows/PROMPT_TRANSLATION.md), [generated item prompts](GENERATED_PROMPTS.md), and [Security / UI bug view](BUGS.md). Prompt generation happens during active agent work, not through a new background service.

| Say this | What happens |
|---|---|
| `Continue proposal wrap-up.` | Use the starting point, refresh the selected source/PR, and show what remains to close its proposal. |
| `Idea for ExampleFeed: …` | Save your words in [Ideas](IDEAS.md). No implementation implied. |
| `Help me explore this idea.` | Offer up to three useful directions and the smallest useful version. Label suggestions as suggestions. |
| `Questions for me.` | Show up to three pending choices, with a recommendation and one short consequence each. Keep the rest in [Questions](QUESTIONS.md). |
| `ExampleFeed / <question ID>: A, but keep …` | Preserve the full answer, resolve the ID, and update the owning task and [Decisions](DECISIONS.md). |
| `The save button does nothing.` / `Make this simpler.` | Capture a bug report or small change, investigate and generate its next AI prompt automatically during handling. |
| `Show the generated prompt.` | Inspect the prompt the facilitator already wrote; this is optional, never required to continue. |
| `Use HF where it makes sense.` | Assess suitable slices and total effort, including review and retries. Follow [HF routing](../workflows/HF_ROUTING.md). |
| `Standup.` | Show material progress, pending questions and next steps through the existing coordinator. |

Use names and short answers. `1A, 2B` works only against the latest numbered question set; ambiguous answers stay pending. `Later` defers a question without choosing its recommendation. `Change my answer to …` supersedes the earlier decision while preserving its history.

## The four records

- **Ideas/intake:** ideas, reported bugs, simple changes and incoming work. Preserve kind, source and existing canonical links; a reported bug is not a confirmed cause.
- **Questions:** a running index of choices that need you. Existing IDs and canonical records are retained. The generated [index of open decisions](QUESTIONS_INDEX.md) is read from the gate tables of the projects listed in its Sources table (one project is added per slice); `scripts/verify.py` fails when it goes stale.
- **Decisions:** one plain sentence about what you chose and what it changes, linked to the authoritative task.
- **Generated prompts:** the current-stage AI assignment for each handled item, regenerated from conclusions, answers and results. It travels to T3 or any ordinary coding agent without requiring this conversation's history.

These files are a shared owner-facing view. Proposals, issues, project decision registers and PRs still own approval, implementation and release evidence. Never turn a brainstorm into permission to build. Equally, an explicit request to do the work is already authorization within its stated scope; do not ask for the same permission again.

## How each session works

1. Read the selected project's instructions, coordinator, existing task and decisions. Refresh only the records needed for this request.
2. Classify each part of your message: idea, question answer, work request or correction. A message may contain several.
3. Resolve routine technical choices from evidence. Ask only choices that affect the outcome, priority or a real boundary. Show no more than three across the whole portfolio.
4. Record the answer and its limits. Produce a short readback: `You chose X. That means Y. Next: Z.` Seek clarification only when the meaning remains ambiguous or conflicts with an existing decision.
5. Generate and persist the next item prompt without asking the owner to request translation, check HF suitability, and continue the authorized work. Reuse the existing coordinator and assignment. Mark delivery as prepared, queued, acknowledged or applied only when evidence supports it.

The [facilitator prompt](FACILITATOR_PROMPT.md) defines the record templates and full handoff. The project connection map explains discovery across the installed projects.

## Keep it lightweight

No new timer, dashboard, provider calls or automatic dispatch is installed by these docs. One facilitator edits the shared view at a time; workers return proposed updates to their coordinator. Re-read before saving, preserve unrelated edits, and stop on concurrent changes. Standups link to evidence instead of copying transcripts. Record facts as checked, stale or unknown, with a checked time. Do not repeatedly wake idle agents or reload entire repositories to produce an unchanged report.

Local entry: `~/.t3/agent-module/reporting/README.md` points to this folder on the installed workstation. Agents elsewhere use their repository's standalone facilitation section. Repository release remains separate from local availability.

Real ideas, questions, decisions, prompts and work-map rows live in your private workspace ([setup](../docs/PRIVATE_WORKSPACE.md)); this folder holds only the process and blank templates.
