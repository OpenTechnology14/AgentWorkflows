# Installed agent coordination startup

At task/session start, if `~/.t3/agent-module/installation.json` exists, match the actual working repository to its source/target entries (including Git worktrees via the shared Git common directory). For ExampleShelter, use its directory ancestry. If no project matches, these module instructions do not apply.

For a matched project, read the actual checkout's root agent instructions plus its coordination guide before planning, assigning agents or editing. If the guide is absent on this branch, read that project's `guideAbsolute` from the installation manifest and disclose the unmerged-doc gap. Do not modify another checkout to hide it. The installed guide supplements workflow discovery; this checkout's product/security rules and current owner instructions still control its work.

Use the manifest's existing coordinator. Establish whether you are coordinator, worker or reviewer; workers get a complete bounded brief and return progress/questions there. Do not create a competing coordinator or timer. Preserve canonical task/PR records, unfinished edits, approvals and paused decisions. The module does not authorize new backlog work.

A standup is available whenever the owner asks. Pair up to three simple steering questions; keep unanswered IDs pending across hourly finalization. Use the installed agent-standup skill or command when needed; when already in the target coordinator, answer directly rather than dispatching back to yourself. State unavailable runtime/delivery evidence honestly. Do not infer approval from silence or the clock.

For owner facilitation, idea capture, pending questions, decision translation or usage-aware agent briefs, read `~/.t3/agent-module/reporting/README.md` when present. This shared owner view supplements the matched project's own guide and canonical records; it does not replace project authority or permit external sends. If unavailable, use that guide's standalone “Owner facilitation” section and disclose that the shared index was not updated. Preserve separate ideas/questions/decisions, and record Hugging Face suitability for each assignment without assuming availability or savings.
