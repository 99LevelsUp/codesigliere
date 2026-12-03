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
- Untracked files left in the tree (mutation runners, notes) are scratch,
  not work: the script moves them to `leftovers/` before the clean-tree
  check, and the prompt tells agents to put scratch in `mktemp -d` outside
  the worktree. The sandbox refuses `rm` there, so failing the unit on them
  only buys a pointless retry on a dearer model.
- Before escalating, ask why the unit failed: a missing tool, a scratch file
  or another orchestrator gap is not a model failure. Re-run the checks
  yourself, accept the unit in `state.json` with a note, and append a
  correction line to the statistics so the wasted attempt does not count
  against the model.
- A unit stopped with a question the agent could not settle for lack of
  `gh` (live field options, board state): answer it yourself with one
  read-only query, store the answer per unit in `state.json`, and pass it plus
  the previous attempt's deviations to the re-run; decide technical answers
  yourself (e.g. match options by their leading token instead of asking the
  owner to rename his board).
- Run any single-unit subagent outside the orchestrator from a background
  script that writes its result to a file, never inside execute_code: its
  300 s limit kills the call and leaves half-edited files in the tree.
- Flipping a feature switch's shipped default breaks tests written while it
  was off, whatever the plan claims: pin the harness default to the old
  value, let the feature's own tests override it, read caps from the
  constant instead of literals, and add a test of the shipped defaults.
  Commit the flip separately, after the test commit, so every commit is green.

## Live steps after the build (measurements, switches)
The units the orchestrator stops before are run by Hermes, sequentially.
- Recall measurement of a search change: a reference built from the triage
  records' related sections is biased toward today's search (it found those
  links); weight known duplicate and absorbed pairs, which are unbiased. Run
  nothing else against GitHub while it searches, and if the secondary rate
  limit stops it, re-run with a slower pace and a per-search log before
  drawing conclusions from the partial table.
- Model-call caps from a calibration: measure the worst case at the text caps
  with a cold prompt cache; a repeated prompt hits the cache and costs a
  fraction, which understates the cap. Call the step's own function (e.g.
  the judge) directly with real and synthetic inputs, including an outside
  text carrying an injection canary; nothing is written. Before fixing a cap,
  check every place that reserves it several times at once (an all-or-none
  batch reserves calls x cap) against the smallest share it is checked
  against: if the sum exceeds the share, the step never runs and, being a
  run-wide limit, never counts as a failure, so it stalls silently.
- GitHub duplicate marking: only a comment consisting of `Duplicate of #N`
  marks the issue (a marker line before it disables it); it adds no label
  and does not close; GraphQL `unmarkIssueAsDuplicate` undoes it. Test such
  GitHub behaviour on throwaway issues with the triage cron paused, close
  them as not planned (owner's go-ahead), check the board, resume.
- After the owner's decision on a switch, relay it on the issue first, then
  let a subagent change code, docs and tests, with the flip in its own commit.

## Gates on the bundle (U19)
1. ce-simplify-code: one report-only `delegate_task` subagent running all six
   personas in turn, full report written to the work dir (the delegation
   result is only a summary). Ask it to separate owner decisions, possible
   defects and declined items, and to name a "safe first batch" with no
   behaviour change.
2. Report to the owner: counts, the safe batch, then each owner decision as a
   numbered item with a recommendation; propose turning out-of-scope or
   pre-existing defects and guard-touching refactors into Backlog issues
   instead of widening the bundle. Wait for his answer.
3. Apply the approved batch with one subagent (opus high, background script):
   re-check each finding against current code, one commit per group, mutate
   each new helper once; any behaviour fix inside the batch needs a red test.
   File the issues yourself (type, board, Product, Status Backlog, relates-to).
4. ce-code-review: two parallel report-only subagents, correctness +
   reliability and security + adversarial, each reading its persona files
   verbatim, verifying every finding with read-only probes through the test
   harness, writing its report to a file. Findings both raise independently
   come first in the summary.
5. Same report shape: what you fix without him (agent-level), then at most a
   few questions with options and a recommendation, answerable as "all as
   recommended". Relay his answer on the issues, then one fix subagent
   (background script) with both report paths, his decisions verbatim in the
   prompt, tests red first per finding.
6. Every question a fix subagent raises goes to the owner, including those
   whose answer seems to follow from his decision or from the code: give
   your reading as the recommended option with the evidence (e.g. a cap is
   a per-call reservation checked against ACTUAL spend). Nothing is decided
   silently (owner's decision of 03.12.2026, for bundle work in Hermes
   sessions: "ptej se na všechno", so nothing has to be reverted later).

7. Second pass only when the first pass raised a P1 (owner's decision of
   03.12.2026): one report-only subagent reads all four personas, marks every
   prior finding fixed / partly / not fixed with file:line, proves each fix by
   mutating it in a temp copy (never the worktree), and reviews the fix diff
   for new problems. Without a P1 in the first pass, the fix round's tests
   are the check.

7a. Scope and pace (owner's decision of 03.12.2026, bundle work): an idea or
   feature that comes up during the bundle becomes its own issue, not part of
   the bundle; a measurement or bake-off runs only when a decision cannot be
   made without it.

8. In parallel with the last pass: the plan's live dry runs from the worktree
   (`--dry-run --only ... --mode ...` per member, one sequential script that
   waits and retries while the triage lock is held, outputs to the work dir),
   ce-doc-review of the changed skill docs (report-only, code-vs-doc claims
   verified), and the plan's follow-up issues. Before filing a deferred item,
   search open issues: when one already covers it, comment there instead.
9. Carry any live-skill drift into the bundle branch as its own verbatim
   commit before the PR (deploy follows the merge), then the PR.
