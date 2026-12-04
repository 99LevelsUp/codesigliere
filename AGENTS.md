# AGENTS.md

## Purpose

Hermes Agent tooling for running GitHub roadmaps: the `roadmap-issue-flow` skill (the owner's
process from idea to release), the automated issue triage and everything that keeps them running.
It is meant for any project of the owner (99LevelsUp), not only the EVƎ repositories.

The repository is a Hermes skill tap: every skill lives in `skills/<name>/` with its `SKILL.md`,
`references/` and `scripts/`.

## Language

**Everything in this repository is in English, without exception**: code, comments, strings,
documentation, commit messages, PR descriptions, issue titles and bodies. Only the conversation
with the owner is in his language (Czech).

## Source of truth and the live copies

This repository is the source of truth. Hermes runs live copies:

| In the repo | Live copy |
|---|---|
| `skills/roadmap-issue-flow/` | `~/.hermes/skills/software-development/roadmap-issue-flow/` |
| `skills/roadmap-issue-flow/scripts/issue-triage.py` | `~/.hermes/scripts/issue-triage.py` (cron scripts must be real files under `~/.hermes/scripts`; the scheduler rejects symlinks that point outside) |
| `skills/roadmap-issue-flow/scripts/flow_contract.py` | `~/.hermes/scripts/flow_contract.py`: the shared park contract module the triage script loads from its own directory (a real file for the same reason as the script) |
| `hermes/cron/issue-triage.json` | the cron job in `~/.hermes/cron/jobs.json` |
| `hermes/triage-config.json` | `~/.hermes/data/issue-triage/config.json`: the projects and repositories triage serves |

- Never change a live copy by hand. Change the repo, go through the flow (issue, branch, PR,
  gates), merge, then run `tools/deploy.sh` on the main checkout.
- The live skill is locked (`hermes curator lock roadmap-issue-flow`; owner's decision of
  03.12.2026, #108): no agent changes it, neither in a session nor in Hermes's background skill
  review; only `tools/deploy.sh` writes it, and only the owner can unlock it. A lesson Hermes learns
  about this agent system becomes an issue in this repo; a lesson about another topic (e.g. reading
  e-mail) stays in Hermes's own skills and never comes here. `tools/deploy.sh` still refuses to
  overwrite a live copy that differs from the last deployed commit: treat such drift as a fault.
- Lessons go into the skill, a test or a check in this repo, not into agent memory.

## Process

Work on this repository follows the skill it contains: `skills/roadmap-issue-flow/SKILL.md` and
`references/flow.md`. In short:

- Roadmap: GitHub project "Codesigliere roadmap" (user project #4 of 99LevelsUp; "Hermes flow" is
  only its Product option), the same fields as the EVƎ roadmap (Status, Priority, Product,
  Estimate, Next step, Milestone) plus the issue fields Bundle and Question.
- One problem = one issue (`## What`, `## Why`, `Source:`), kind of work by issue type only
  (Bug / Feature / Task); the project Status shows the phase (whether it passed the gate before
  Analyzed), and the issue field `Question` (the flag) whether it waits for the owner.
- Each item or bundle: own branch and worktree, tests that fail without the fix, a PR with
  `Closes #N`, gates ce-simplify-code then ce-code-review (ce-doc-review for documents), green CI.
- Milestones, merging, closing and releases are the owner's decisions (the one exception, the
  questioner's close after his "close as not planned" over Telegram: skill, Hard rules). Priority
  is set by triage, and the owner steers it through urgency in the issue text; when he explicitly asks an agent in a
  session to set an issue's Priority, the agent sets it and records his instruction in the issue's
  triage record, and triage keeps it (skill, Hard rules, Priority).

## Checks

- `ruff check .` (configuration in `ruff.toml`)
- `python3 -m py_compile skills/*/scripts/*.py tools/*.py`
- `python3 -m unittest discover -s tests` (standard library only; the suite grows with issue "Tests
  and CI for the triage script"). New or changed code of the triage script comes with tests; parts
  without tests are still verified with `--dry-run --only <issues>` before deploying.

CI (`.github/workflows/ci.yml`) runs the same checks on every push and pull request.

## Security

- The triage script acts with the owner's GitHub token on public repositories. Read the
  "Untrusted input in every step" and "Automation pitfalls" sections of the skill before changing
  anything that reads issue text or writes to GitHub.
- Never commit tokens, `.env` values, `~/.hermes` state, ledgers or logs. Project and field IDs are
  not secrets.
