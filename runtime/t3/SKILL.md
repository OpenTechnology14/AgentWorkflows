---
name: agent-standup
description: Get a live T3 AI-agent standup with simple owner steering questions, or relay the owner's answer to the installed coordinator. Use for agent standup/status/steering requests in the configured local projects; human meeting notes are outside this workflow.
---

# Agent standup

Installed project/coordinator IDs and guide paths are in `~/.t3/agent-module/installation.json`. The on-demand command is `~/.local/bin/agent-standup` (current source/prepared project), `agent-standup <project-name>`, or `agent-standup --all` for one combined view. `--list` lists installed names. Use `--request-only` when waiting would block other work; read the real native T3 thread result afterward. Never present the queue receipt as the finished standup.

When already running inside the target coordinator, read native thread activity and answer directly in that thread. Never call the standup command or queue a new request back to yourself; an hourly-close request is already delivered.

Pair at most three short owner questions with the standup, using actual pending decision IDs, concrete choices and a recommendation. Read existing decisions first. Relay an owner's answer unchanged with `agent-standup <project-name> --message '<answer>'`; this queues it. Verify acknowledgement before saying it took effect. Do not select an answer for the owner or grant backlog/merge approval from silence.

Hours stay live on demand; the installed host timer finalizes active hours. Read `~/.t3/agent-module/hourly-state.json` for delayed or uncertain dispatches and the project's installed guide for the exact workflow. If an outbox is delivery-uncertain, show that concrete issue with a simple retry/hold question. Retry only after the owner chooses it, using `python3 ~/.t3/agent-module/hourly_close.py --config ~/.t3/agent-module/hourly-config.json --state ~/.t3/agent-module/hourly-state.json --retry-uncertain <project-name>`; preserve the pending hour records. Do not install another competing timer.

Report local/CI/live evidence accurately and link to the existing task/PR. Respect the project's product/security decisions. Hosted CI is proportional to scope. An explicit owner force-merge instruction applies only to the named PR; it never means the failed check passed or permits a force-push. For stop/steer requests use available native T3 controls; a queued CLI message is not proof an active run was interrupted.
