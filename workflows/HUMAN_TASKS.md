# Human tasks: priority and difficulty

> **Status:** Maintained reusable procedure · Target-project rules retain authority

A **human task** is an action only a person can do: restore a billing allowance, run a build on a machine the agent cannot
reach, apply a migration to a live database, decide an open question, review a branch. It is not a Kind ([work types](WORK_TYPES.md))
and not a second backlog. It is a **view** over rows the project already tracks, sorted so the person can start.

## Rules

1. **One source.** Each human task is a row in the project's existing queue (for example an operator handoff) with a
   canonical parent proposal or work item. The Human Tasks list is generated or hand-sorted from those rows; never keep a
   separate copy of the same task.
2. **Priority is not approval.** A high priority does not approve pending work and does not change agent priority.
3. **Every task has the four labels below.** A row missing one is shown last, marked `unlabeled`, until someone labels it.
4. **Done means evidence.** A task is closed by a link to the result (a log, a PR, a recorded decision), not by a tick alone.

## Labels

| Priority | Meaning |
|---|---|
| P0 | Blocks the current goal or other people's work today |
| P1 | Needed for the next milestone |
| P2 | Useful soon; nothing waits on it yet |
| P3 | Someday; keep visible, do not nag |

| Difficulty | Meaning (estimate, revise after the first few completed tasks) |
|---|---|
| trivial | One click or one command; about five minutes |
| easy | Under an hour; steps are written down |
| medium | About half a day, or needs a decision plus follow-up |
| hard | A day or more, or needs a specialist tool or skill |

| Needs | Meaning |
|---|---|
| decision | Choose an option; the agent has written the question and a suggestion |
| review | Read a diff, branch or document and say yes or no |
| machine | A computer, device or account only the person has |
| editor | Hands-on work in a tool the agent cannot drive (for example a game editor) |
| account | A login, billing or permission change |

Never invent a figure. If the effort is unknown, write `unknown` and what would settle it.

## Order

Sort by priority, then by difficulty from easiest to hardest, then by age. Easy first within a priority is deliberate: the
first row is the one a person can finish right now. The first open row with priority P0 or P1 and difficulty trivial or easy is
the **Start here** line at the top of the list.

## Shape of the owner summary

Lead with the one action to take now. Show at most five tasks, then a count of the rest. Restate the state each time
("3 of 7 done; next: ...") and end with one concrete next action. Keep progress visible: finished tasks stay on screen, struck
through, for the session.

## Tool

`scripts/human_tasks.py --check FILE` validates labels, unique IDs and canonical parents. `--render FILE` prints the sorted view
with the Start-here line. Both are offline and use only the standard library.
