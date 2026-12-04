# Choosing the model for an automated issue decision

Use when a flow step (estimate, classification, routing, decomposition...) is to
run automatically and the owner wants the cheapest model that is good enough.
The owner decides from the measured table; do not assume a bigger model is needed
(routing turned out easy enough for Haiku low; estimating needed Haiku high).

## Procedure
1. Sample ~30 open issues across both repos and all relevant states (Backlog,
   Analyzed, flagged, bugs, umbrellas with sub-issues, sub-issues). Fix the
   random seed and save `sample.json`.
2. Build one prompt per batch of 10 with the exact rules the production step
   will use and a `--json-schema` for the answer. Pre-fetch each issue (body,
   comments, sub-issues, `git log --grep='#N'`) into context files exactly as
   the production script does, and point the model to those files.
3. Run headless Claude Code per config in the production sandbox (context files
   + `--restricted --tools Read,Grep,Glob --allowedTools Read,Grep,Glob`, see
   SKILL.md Automation pitfalls) so the test measures what will run and no
   model gets a shell: `claude -p "$P" --model M --effort E --output-format json
   --json-schema "$SCHEMA" ... --strict-mcp-config --disable-slash-commands
   --no-session-persistence`, repo mirrors via `--add-dir` (not the owner's
   working copies).
   Configs: haiku and sonnet x low/medium/high, each twice (stability), plus
   opus high once as reference. Run 4 in parallel with
   `xargs -P 4 -L 1 ./run.sh < jobs.txt` as a background terminal job.
   Read the prompt into a variable AFTER `cd` to the script dir, or relative
   prompt paths break.
4. Smoke-test one job first and check `subtype == success` and the
   structured_output count before launching the rest.
5. Score from the JSON: `total_cost_usd`, `duration_ms`, `num_turns`; agreement
   with opus; agreement with ground truth derivable from the owner's existing
   structure (umbrellas -> split, bugs -> Debug, a choice between named
   options -> Brainstorm);
   run1 vs run2 stability; for numbers the median log-ratio to opus and share
   within x1.5. Note cases only good configs catch (e.g. issue already done).
6. Present one table + recommendation (cost per 30 issues, quality columns,
   caveat that costs are API list prices while the owner pays a subscription).
   Prefer folding a new decision into an existing run when the same model
   already reads the issue: near-zero extra cost.
7. Verify nothing changed on GitHub during the test before comparing labels;
   another session may have changed labels concurrently.

## Open-ended steps (brainstorm, planning, ideation)
The output is a document, not a choice, so agreement with opus does not apply.
- Measure on the NEXT real issue of the step (the work has to be done anyway),
  one issue, every candidate config once: the owner asked for opus
  high/xhigh/max and sonnet medium/high/xhigh/max (`claude --effort` accepts
  low, medium, high, xhigh, max; "ultra" = max).
- Run the step the way the future agent will: same read-only sandbox, a context
  file for the issue (body, comments with agent records labelled as model
  output, related issues, recent commits, and the GitHub facts a brainstorm may
  claim: project field values, milestones with due dates, issue type, labels,
  the open related issues' fields; the sandbox has no network, so tell the
  model to mark any claim about data outside the context as unverified), the repo mirror and the framework's
  skill directory via `--add-dir`, an example record of the step as the format,
  no dialogue (analyse alone, return ALL owner questions at once), and a
  `--json-schema` with the record, the questions (options + recommendation),
  the estimate and whether the owner is needed.
- Score: cost, time, turns; the same report-only ce-doc-review reviewer on every
  record (count and severity of findings, especially wrong claims about the
  code); the owner's blind rating (records shown under letters, configs revealed
  after). Blind it in code: shuffle with a fixed seed, write `blind/A.md`...,
  keep the mapping in a separate file, and run one reviewer per letter in
  parallel (`delegate_task`), each told to read only its own file and the
  context, never the outputs directory. The winning record becomes the issue's
  real step record; if it still has owner questions, the step parks the issue
  with them (SKILL.md, Human-in-the-loop, Park and resume).
- First result for brainstorm (one issue, so a direction, not a rule): wrong
  claims about the code fell with EFFORT more than with the model (medium 4,
  high 1-2, xhigh/max 0 for both sonnet and opus); opus max scored best;
  sonnet xhigh was the cheapest config without wrong claims. Every record had
  findings, so the doc review stays a gate whatever the config.

## Short owner-facing texts (questions, notifications)
For wording a message from facts already gathered, give the model the facts
inline and no tools (`claude -p "$P" --model M --effort E --tools ""
--max-turns 3 --output-format json`), one run per haiku/sonnet x
low/medium/high (cents in total, seconds each). State the audience rules in
the prompt (language, tykání, phone length, no Markdown tables, no invented
facts) so every config gets the same brief; rerun any config that ran before
a prompt fix. Let the owner judge on the real channel: send every variant
under a shuffled letter (mapping saved separately) and reveal the configs
after his pick.
Result for composing owner questions: all three sonnet efforts good, all three
haiku efforts rejected; sonnet low and medium cost the same (the cost is
mostly the ~4.5k input tokens of context; medium did not think more on a
simple text), so the owner took sonnet medium. When efforts tie on price,
show the token split (`usage`) and offer the higher one.

## Statistics: choosing model and effort from the issue (owner's rule)
The model and effort of every step are to be chosen from the issue, tested over
time, by TWO separate formulas:
1. Rating formula: issue -> one rating value (the Estimate is the first input).
2. Selection formula: rating -> model + effort per step.
Read errors accordingly: two issues with the same rating that need different
configs = a rating error; a chosen config that fails (failed step, many review
findings, wrong claims) or is overkill (a cheaper one was as good) = a selection
error. Record every measured or production run as one JSON line in
`~/.hermes/data/<tool-repo>/model-stats.jsonl`: date, project, issue, step,
triage estimate (and later the rating inputs and value), model, effort, cost,
duration, turns, returned estimate, question count, and the review result
(wrong claims, P1/P2/P3, question quality, usefulness, reviewer). Comparison
runs are what tell the two error kinds apart, so keep doing them on new
estimate ranges.
- The Estimate alone does not predict difficulty: a small issue whose work
  traces code flow across states drew more wrong code claims than a large
  text-only one. Rate depth (texts/config; one function's logic; flow across
  parts and states) and risk (untrusted text, GitHub/persistent writes,
  irreversible or public actions) too, each by its own narrow rater (the
  bundle orchestrator of `plan-and-build.md` used one rater call for both).
- Owner's decision of 01.12.2026
  (https://github.com/99LevelsUp/codesigliere/issues/46#issuecomment-7337151243):
  model selection only collects data for now (weeks or months, dozens of
  observations; the evaluation comes later, #68, #79). It covered two
  things: the duplicate judge's model (opus high, its higher cost accepted
  for judging model quality; replaced by sonnet high on 03.12.2026, see The
  duplicate judge) and bundle #46 shipping as one PR without waiting for a
  model selection. How demanding steps (ideation, brainstorm, plan, review,
  implementation) choose their models and efforts is pending in #101
  (owner's decision of 03.12.2026, not implemented yet). Log rating inputs
  and outcomes (review P1s, owner corrections, retries) with every run.
- Never count an environment failure (missing tool, auth, quota) as a model
  failure in the stats or as a reason to escalate the model.
- Quota: `claude -p` runs on the owner's claude.ai subscription, shared with the
  triage cron and his own Claude Code sessions. Several opus xhigh/max runs in
  parallel exhaust the 5-hour limit (the run then "succeeds" with `is_error` and
  a result like "You've hit your 5-hour limit"). Tell the owner the expected
  load first, run heavy configs one at a time, stop the loop when a result
  contains "hit your", and rerun only the failed configs after the reset.
  Check `is_error` and `structured_output`, not just `subtype == success`.

## The duplicate judge (#39)

- Model and effort: sonnet high (`JUDGE_MODEL`, `JUDGE_EFFORT`), by the owner's decision of 03.12.2026
  (relayed on #39, #46 and #101), taken from bake-off 1 of 03.12.2026 (raw data and report
  `bakeoff-1.md` under `~/.hermes/data/codesigliere/judge/`): haiku, sonnet and opus high on 53
  labelled pairs, twice each. Sonnet and opus gave the same verdicts (no false positive, recall 0.90,
  the only miss a debatable overlap pair) at 0.0068 against 0.0143 USD per pair; haiku returned
  malformed answers in 4 of 58 calls. It replaces opus high of 01.12.2026
  (https://github.com/99LevelsUp/codesigliere/issues/46#issuecomment-7337151243).
- Observations: every judge call outside a dry run appends one line to the model statistics (model,
  effort, cost, pair keys, verdicts). They feed the later evaluation (#68, #79); the general procedure
  above stays as it is.
- Calibration (02.12.2026, opus high, calls outside triage, raw outputs under `~/.hermes/data/codesigliere/judge/`):
  three trusted pairs in one call 0.055 USD; an outside pair alone with an injection canary 0.016 USD
  (verdict unchanged, the injected instructions ignored); eight real pairs 0.059 USD; eight synthetic
  pairs at the 6000-character cap 0.35 USD uncached (stopped by the 0.30 cap) and 0.061 USD cached.
  Open issues are at most 3542 characters today.
- Per-call cap: `JUDGE_CALL_USD` 0.70 USD for a call of trusted pairs, twice the opus calibration's largest cost;
  `JUDGE_OUTSIDE_CALL_USD` 0.30 USD for a pair with outside text, judged alone (owner's decision of 02.12.2026, #39:
  the calibration's outside pair cost 0.016 USD, and three such calls fit the outside share of 1.0 USD). Both caps
  stay with sonnet: its largest call in bake-off 1 cost 0.024 USD, its outside call 0.009 USD on average.
