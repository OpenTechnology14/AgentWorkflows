# Security and privacy

## Report a vulnerability

Report suspected vulnerabilities **privately** through this repository's [private vulnerability reporting form](https://github.com/OpenTechnology14/AgentWorkflows/security/advisories/new). Please do not open a public issue, and do not post credentials or operational data anywhere public. Say what you found, where, and how to reproduce it with synthetic data. This is a small, volunteer-maintained project: reports are read and answered on a best-effort basis.

## What this repository is, and is not

The compiler uses an explicit source list and checks path containment. It makes no network requests, installs no runtime and dispatches no agent work. A package is instructions, not authorization.

## Keep your data out of it

Secrets, runtime configuration and live project reporting belong outside this public repository and its packages, in your own [private workspace](docs/PRIVATE_WORKSPACE.md). Use synthetic fixtures for issues and examples.

Automated scans are limited indicators, not proof that arbitrary new content is safe to publish.


## Automated dependency updates

Verified 2026-12-02: Dependabot alerts and security update PRs are enabled in this repository (`enabled: true`, `paused: false` from GitHub's automated-security-fixes API). Scheduled version updates are configured on the default branch in [`.github/dependabot.yml`](.github/dependabot.yml). Re-check repository settings/API for current security-update status; YAML alone does not enable security alerts.

Dependabot checks GitHub Actions weekly, using the schedule in that configuration.

Dependency PRs are not configured to auto-merge. Apply the repository's normal validation before merging an upgrade. Inspect Dependabot update-job logs for resolver, manifest, registry or unsupported-update failures; configured coverage does not prove every job succeeds or every advisory has a fix. Security PR creation depends on an applicable fix being available.

To pause scheduled version PRs, revert or adjust the config; security updates are controlled independently in GitHub repository settings. Enabling this automation does not close existing security findings or prove deployed artifacts are patched.
