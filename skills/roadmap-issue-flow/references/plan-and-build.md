# Planning and building a complete bundle

Depth for SKILL.md "Using ce-* tools" step 8. Starts when every open member of
a bundle is Ready (analysed) and its requirements docs sit in
`docs/brainstorms/` on the bundle branch.

## Plan
1. Headless `claude -p` (opus max) in the read-only sandbox, cwd a work dir
   under `~/.hermes/data/<tool-repo>/plan-<n>/`, `--add-dir` the bundle
   checkout and the ce-plan skill dir. Prompt: member list with doc paths,
   the owner's process rules (one branch, one PR closing every member incl.
   absorbed ones, tests fail first, gates, deploy only after merge), no
   dialogue, verify every file:line claim, order units with dependencies,
   re-estimate each member honestly. Schema: `plan`, per-issue `estimates`,
   `questions_count`. Budget cap ~15 USD; a 1800-min bundle took ~30 min.
2. Write plan.md to disk BEFORE dispatching the reviewer (kernel resets lose
   variables); give the reviewer a content check (first heading).
3. ce-doc-review report-only. Ask the reviewer for requirement coverage (every
   R-ID of every member doc mapped to a unit), code claims, unit order, and an
   estimate derivation per member (doc total - work done - plan = remaining).
4. Review questions that are process/scope choices go to the owner; apply the
   rest with opus high (review report + his decision as files in the work dir).
5. Commit `docs/plans/bundle-<n>.md` on the bundle branch, add an estimate
   row (step Plan) + ledger line + Estimate field per member, a `plan`
   comment on the founding issue, and move members to In progress (Planned)
   once the owner agrees.
6. Live-skill drift found by the review: carry it into the repo the same
   day, verbatim as its own commit, in a PR (AGENTS.md; SKILL.md Source).
   When that PR is not the bundle's own, rebase the bundle branch on main
   after it is merged, so the plan's skill line references stay valid.

## Build (owner: through an orchestrator with subagents)
This is the orchestrator used for bundle #46. How demanding steps choose
their models and efforts in general is pending in #101 (owner's decision of
03.12.2026, not implemented yet).
A script reads the plan's `### U<n>. Title` sections and their
`**Dependencies:**` lines and runs one implementation subagent per unit in a
dedicated worktree of the bundle branch (`git worktree add
~/Projects/<repo>-bundle<n> bundle/<n>`), one at a time (shared branch).
- Preflight before any spend: every check tool of AGENTS.md runs (ruff,
  python3, git); `~/.local/bin` on PATH. Missing tool (exit 127) = stop, never
  a model failure. Install ruff with `pip install --user
  --break-system-packages ruff` when absent.
- Rate all units once in one rater call (sonnet high, read-only) that
  returns depth 1-3, risk 1-3 and a reason per unit; internal only. Pick:
  depth 1 & risk 1 -> sonnet high; depth 3 & risk 3 -> opus max; else opus
  high.
- The subagent runs without a GitHub login (since 03.12.2026): `GH_TOKEN`
  and `GITHUB_TOKEN` unset and `GH_CONFIG_DIR` an empty temp dir, so
  neither `gh` nor a script it starts through `python3` acts with the
  owner's token.
- Subagent: `claude -p` with Read/Edit/Write/Bash/Grep/Glob, `--allowedTools`
  limited to python3, ruff, git add/commit/status/diff/log/show and tools/
  scripts; `--disallowedTools` gh, git push/reset/rebase/amend, curl, wget,
  hermes, claude, rm -rf. Prompt: only this unit, tests red first then green,
  all AGENTS.md checks, commits with unit + R-IDs + `Refs #N`, never touch
  `~/.hermes`, stop with a question instead of guessing a product decision.
  Schema: status, commits, red_run, deviations, question_for_owner.
- The script verifies, never trusting the report: new commits since the
  unit's start, clean tree, every check green. Failure -> one retry with the
  next model up, told to continue from the tree as it is; the retry
  escalates whatever the cause (a quota or auth failure is not told apart
  from a model failure here, see model-selection.md on environment
  failures). Second failure or a question -> stop and tell the owner.
- Pass each unit the reported deviations of the units it depends on: earlier
  agents propose follow-ups for later units (harness gaps etc.).
- Stop before units that need GitHub, measurements or the owner (PR, deploy,
  live measurements); push the branch yourself after verified units.
- Keep `state.json` (ratings, per-unit status, commits, cost) for resume, and
  log every attempt to `model-stats.jsonl` with depth, risk, model, attempt,
  outcome.
- Kill a running agent by its session id, not `pkill -f <pattern>`: the
  pattern also matches the shell running pkill.
