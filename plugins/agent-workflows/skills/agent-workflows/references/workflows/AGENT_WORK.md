# Agent work folder: one shape for every project

> **Status:** Maintained reusable policy (`AW-POLICY-AGENT-WORK-01`, draft) · Target-project rules retain authority

**Rule.** Each project keeps the state of its agent work in one folder, `agent-work/`, in its own repository. Every project uses the same three files, so one overview can read all projects the same way and nothing has to be copied into a central repository. Start from the [agent work template](../templates/AGENT_WORK.md).

| File | One row per | Holds |
|---|---|---|
| `agent-work/proposals.json` | Proposal, which is one small feature | Its id, title, plain feature line, document, status, priority and rank, whether the owner approved it for agent work, its decisions and what blocks it |
| `agent-work/decisions.json` | Decision gate | Tier 1 of the gate only: the question and the suggested answer, its state, the owner's answer, and a link to the reasoning section |
| `agent-work/human-tasks.json` | Task only a person can do | What it is, priority, difficulty, what it needs, its parent proposal or decision, whether to start here, and the evidence that it is done |
| `agent-work/README.md` | Nothing; it is generated | A readable view of the three files |

## One proposal, one small feature

Every proposal adds one small piece of functionality. Its `feature` line says what that feature does, in the simplest words anyone could understand.

- **One sentence.** At most 30 words, ending in a full stop. Say what someone can now do or see, not how it is built.
- **Plain words.** No code, file paths, ids, product jargon or markup. If a person who has never seen the project would have to ask what a word means, use another word.
- **Same line everywhere.** The `feature` line is what the overview, the approval list and agents' prompts show. The proposal document can open with the same sentence; it never says something different.
- **Too big means split.** When a proposal needs more than one sentence to say what it adds, or adds two things a person could use separately, it is too big. Mark it `"too_big": true`, and split it into proposals that each add one feature before anyone approves it. A proposal marked too big is never ready for agents.

Good: "Shows a spinner on the checkout button while the payment is going through."
Too technical: "Adds a pending state to the checkout mutation hook."
Too big: "Rebuilds checkout with saved carts, coupons and a new payment page."

The design, scope and reasoning still live in the proposal document; the rule is about the line people read first.

## Priority alignment

A regular, short review where the owner sees every proposal that waits for approval, in one ranked list, and approves, reorders or defers it. The result sets the order that agents work in and that the overview shows.

**When.** At a rhythm the owner picks, such as once a week, and whenever the list changes enough that the top three would differ. It is never run on the owner's behalf: an agent prepares the list; only the owner's words change approval or priority.

**What the agent prepares.**

1. Collect proposals that are not yet approved for agent work and not done, deferred or dropped (`agent_work.py summary` lists them as `awaiting_approval`).
2. Check each one's `feature` line against the rule above, and mark any that are too big. A too-big proposal appears in the list with that note and a suggestion to split it, not a suggestion to approve it.
3. Suggest a priority and a rank for each, and record them with `"priority_source": "suggested"`. Rank 1 is the one to approve first. Base the suggestion on what the owner has said matters, what each unblocks, and what is cheapest to prove; say the reason in one line in the list, not in the row.
4. Show the owner one list: rank, the plain feature line, the suggested priority, the reason, and anything it needs first (an open decision or a human task). Keep it to the top ten, with a count of the rest.

**What the owner does.** For each row, one of:

- **Approve** for agent work. Record `agent_work` with the date and the owner's own words, and set the priority the owner accepted with `"priority_source": "owner"` and `priority_set_on`.
- **Reorder** or change its priority. Record the new rank or priority as the owner's, with the date.
- **Defer** or **drop**. Change its status.
- **Skip.** Nothing changes; the suggestion stays marked as suggested.

**After.** Ranks are renumbered so they stay unique among proposals awaiting approval, the README is rendered, and the overview picks the new order up on its next build. Agents take ready work by priority, then rank. A suggested priority never makes a proposal ready; only the owner's approval does.

## What goes where

- The three files are the record of **state**. The proposal documents keep the prose: scope, design and the tier 2 reasoning of each gate (see [decision gates](DECISIONS.md)). A row links its document; it never copies it.
- A project that already keeps a registry or a queue table either generates `agent-work/` from it, or retires it in favor of `agent-work/`. It never keeps two records that are both edited by hand.
- Private projects keep the folder in their private repository. A public repository holds only what is safe to publish there.
- A central reporting repository reads these folders. It does not keep its own copy of project rows.

## Statuses

- **Proposal status:** proposed, approved, in_progress, done, deferred, dropped.
- **Approved for agent work** is separate from status. It is recorded only from the owner's own words, with the date and those words, in `agent_work`. Generating or refreshing a proposal never sets it.
- **Priority** is P0 to P3, with `priority_source` saying whether it is the agent's suggestion or the owner's choice. **Rank** orders proposals awaiting approval, from 1.
- **Decision state:** open, answered, blocked, dropped. An answered gate carries the owner's answer and the date.
- **Human task state:** open, done, dropped.

A proposal is **ready for agents** when it is approved for agent work, its status is approved or in_progress, it is not marked too big, none of its decisions is open or blocked, and nothing named in `blocked_by` is still open.

## Checks

Run the checker from a pinned copy of this library (see [direct project reference](PROJECT_REFERENCE.md)):

```bash
python3 scripts/agent_work.py check agent-work
python3 scripts/agent_work.py render agent-work --check
python3 scripts/agent_work.py summary agent-work
```

`check` fails on a missing file, a duplicate or invalid id, a status outside the lists above, a missing or unplain feature line, a rank that is not unique among proposals awaiting approval, an owner priority without its date, a decision named by a proposal but not present, a question that is not one sentence ending in a question mark, a suggested answer longer than three words, an approval without its date and the owner's words, or an answered gate without its answer and date. It cannot judge whether words are plain enough for anyone; the agent preparing the list and the reviewer still read each line. `render` writes the README; `render --check` fails when it is stale. `summary` prints the counts and lists an overview needs.

## Answering and updating

- The owner answers a decision by its row: state `answered`, the answer in their words, and the date. The reasoning section in the document is updated in the same change when the answer changes the plan.
- When work merges, update the proposal's status in the same pull request.
- A human task is closed by its own evidence, never by an agent's statement that it is done.
