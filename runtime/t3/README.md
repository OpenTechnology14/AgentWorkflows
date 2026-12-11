# Existing T3 coordination helpers

> **Status:** Source extraction of the installed helper; no new runtime installed

- `standup.py`: request a live standup or relay an authorized owner message to an existing coordinator.
- `hourly_close.py`: existing active-hour finalizer, persisted receipts, uncertain-delivery handling and idle/duplicate suppression.
- `STARTUP.md` and `SKILL.md`: source instructions for the installed module.
- `test_hourly_close.py` and `test_standup.py`: the existing 22 focused tests.

These files were copied unchanged from ExampleApp `scripts/agent-module` at extraction. Runtime code still resolves local configuration under `~/.t3/agent-module`. The user's existing service, timer, project/coordinator IDs, receipts and credentials remain outside Git. No helper was restarted, reinstalled or newly scheduled by creating this repository.

Run `python3 -m unittest discover -s runtime/t3 -v` for the offline regression suite. Do not run a live standup/send/finalizer merely to verify documentation. Operational changes require a selected scope, target identity and actual delivery verification; use the existing installed workflow and preserve state/backups.

For another machine, first configure project-specific roots/coordinators and permissions through the supported T3 setup. These source files are not a turnkey installer. Never copy live credentials or receipt state into this repository.
