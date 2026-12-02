# Plan: bundle codesigliere#46

Document metadata

- title: Plan: bundle codesigliere#46
- type: feat
- date: 2026-11-30
- document-reviewed: 01.12.2026 (ce-doc-review: 0 P1, 7 P2, 10 P3, all applied)
- owner's decision: 01.12.2026, one PR for the whole plan; model selection only collects data, so the duplicate judge is switched on now with a strong model and every judgement is logged as an observation. Relayed on #46 (https://github.com/99LevelsUp/codesigliere/issues/46#issuecomment-7337151243) and #39 (https://github.com/99LevelsUp/codesigliere/issues/39#issuecomment-7337151697). See "Changes to the origin documents".
- origin: `docs/brainstorms/46-priority-from-triage.md`, `docs/brainstorms/35-tests-for-triage.md`, `docs/brainstorms/58-framework-neutral-triage-texts.md`, `docs/brainstorms/39-explicit-duplicate-flag.md`, `docs/brainstorms/12-keep-link-reasons.md`
- artifact_contract: ce-unified-plan/v1
- product_contract_source: legacy-requirements
- execution: code
- Code base: branch `bundle/46` at f069ddf, which is main e4a46fa plus the five requirement documents. Every `file:line` below was read there, except `SKILL.md`. `SKILL.md` references point to the version that PR #80 (branch `chore/carry-live-skill-drift`) carries into the repo: the live skill as it stood on 30.11.2026 22:55. #80 is merged before the bundle is built, and `bundle/46` is then rebased on main. #80 changes only `SKILL.md` and `references/owner-questions-telegram.md`, so the line references into the script, `flow.md`, `model-selection.md`, the tests and the tools stay valid. `issue-triage.py` means `skills/roadmap-issue-flow/scripts/issue-triage.py`. `SKILL.md` and `flow.md` mean `skills/roadmap-issue-flow/SKILL.md` and `skills/roadmap-issue-flow/references/flow.md`.

---

## Goal Capsule

- **Objective:** Without hand-work by the owner, every open roadmap issue carries a Priority with a reason a reader can check, and the Priority changes only for a named cause. Probable duplicates reach the owner flagged with their original, and each judgement is kept as an observation for the later model evaluation. The reasons of related links survive later triage runs. Triage texts describe stages instead of one framework's tools. CI catches regressions in the triage script's safety and write behaviour.
- **Means:** one branch and one PR for the whole plan (owner's decision of 01.12.2026). The members land in dependency order on a shared test harness (KTD1, KTD2).
- **Authority:** product behaviour comes from the five origin documents, with the deltas under "Changes to the origin documents". Mechanism comes from this plan's KTDs, within those requirements. Process comes from `AGENTS.md` and `SKILL.md`, which override this plan wherever they speak; U10 updates the lines of both that 46-R12 changes. Units override neither.
- **Execution profile:**
  - One PR from `bundle/46`, a draft from U1 on (`SKILL.md:63`), closing #46, #35, #58, #39, #12 and #8.
  - At least one commit per member, in build order (KTD1; `SKILL.md:51`). #8's own commits are U15's (query builder and recall tool) and U18's `SEARCH_VERSION` flip.
  - Each unit's tests are seen failing before its code.
  - Gates per `SKILL.md:55` and `:76`.
  - The owner merges with a merge commit, not squash (`SKILL.md:260`).
  - Deploy only with `tools/deploy.sh` on the main checkout after the merge. Live copies are never edited.
  - Live-skill drift is carried, not a stop (`AGENTS.md:31-33`, `SKILL.md:266-267`). PR #80 carries the drift known today. If the live copy still differs from the repo after the rebase, U1 carries the difference verbatim as a separate first commit.
- **Stop conditions** (stop and report to the owner instead of working around):
  - a change in this bundle turns a known-bug test into an unexpected success (the fix belongs to that bug's issue);
  - the boards' Priority options do not match what discovery needs (KTD8);
  - 39-R16's test shows the marking closes the issue, adds the label, or works only without the marker;
  - 39-R22 leaves the new search below today's recall after tuning. `Closes #8` and `Closes #39` then need the owner's word;
  - evidence that a session-settled decision cannot work.
- **Who finishes and ships:** the implementing agent builds, measures, runs the gates and opens the PR. The owner gives the in-session go-ahead to close 39-R16's throwaway issues, and merges. The agent then deploys and watches the first rounds.

---

## Product Contract

### Summary

The bundle changes the triage script in five ways. All five meet in the same prompt, record and write paths.

- #35 comes first and builds the tests: a unit layer for the safety functions, tests of `tools/deploy.sh`'s drift guard, a whole-round harness with a fake GitHub and a fake model, and expected-failure tests for the known bugs.
- #58 makes every prompt framework-neutral and declares the minutes indicative.
- #12 merges the related section per key instead of rebuilding it.
- #46 makes Priority a field that triage owns. Triage fills it for every open issue, derives it for umbrellas, and re-evaluates it only on named triggers.
- #39, which absorbs #8, adds four things:
  - an isolated duplicate check that sends a probable duplicate to Reject with its original. The judge runs with a strong model, and each of its judgements is logged as an observation;
  - a slow backfill;
  - a candidate search with measured recall;
  - a one-time relations re-check that also recovers lost link reasons (12-R11).

### Problem Frame

Each origin document states its own problem. All five edit one 1547-line script, in these places:

- the full-mode prompt (`rules()` and `RECORD`, `issue-triage.py:592-626`);
- the triage record (`render_full`, `:803-824`);
- the write path of `apply_full` (`:1072-1097`);
- the round loop of `main()` (`:1329-1543`).

Today's tests cover configuration, discovery, mode selection, umbrella sums, labels and records only (`tests/test_triage_config.py`). If the members were built apart, the same lines would be edited several times. Writes, isolation and dry runs would also stay proven only by dry runs.

### Requirements

The origin documents own the requirement text. IDs carry the issue number, so 46-R1 is R1 of #46. The tables map each requirement to the units that implement it. Deltas to the origin text follow the tables.

**#35 Tests for the triage script** (`docs/brainstorms/35-tests-for-triage.md`)

| ID | Gist | Units |
|---|---|---|
| 35-R1 | stdlib `unittest`, no new dependency | U1 |
| 35-R2 | unit tests of today's correct behaviour: fence, `defang`, `neutralise`, withholding, quarantine, search filtering, mentions, deploy drift guard | U1, U2 |
| 35-R3 | whole-round harness; proves the full-mode write order and a write-free dry run; hosts round-level bug scenarios (mechanism amended, see Changes) | U3, U4 |
| 35-R3a | seams: `--config`, fake `run` for gh and git, fake `ask_model`, `SEARCH_INTERVAL_S = 0`, caches reset, data directory redirected | U1, U3 |
| 35-R4 | every testable open Bug gets an `expectedFailure` test failing on an assertion; the rest are listed with reasons | U4, U2 (#45), U6 (#12) |
| 35-R5 | #61's test parts move here; #61's body says so | U1, U2, U4 |
| 35-R6 | suite runs in CI, never touches live data or the network | U1, U3 |
| 35-R7 | deploy tests build their own repository with a bare origin, `HERMES_HOME` and a git identity | U2 |

**#58 Framework-neutral texts in triage** (`docs/brainstorms/58-framework-neutral-triage-texts.md`)

| ID | Gist | Units |
|---|---|---|
| 58-R1 | Next step rules describe stages and name no framework's tools | U5 |
| 58-R2 | "lightweight mode" becomes a neutral phrase | U5 |
| 58-R3 | `RECORD` rule: free-text fields name stages, never a framework's skill | U5 |
| 58-R4 | every model prompt stays free of framework skill names | U5, and every later prompt (KTD17) |
| 58-R5 | `EFFORT_RULES` keeps "Claude Code class" | U5 |
| 58-R5a | minutes declared indicative in `EFFORT_RULES` and `ESTIMATE_HEADER`; no backfill | U5 |
| 58-R6 | neutral option texts handed to #69 | U5 |
| 58-R7 | posted records are not rewritten | no work |
| 58-R8 | a failing-first test with a mutation check | U5 |

**#12 Keep the reasons of earlier links** (`docs/brainstorms/12-keep-link-reasons.md`)

| ID | Gist | Units |
|---|---|---|
| 12-R1 | merge per key: keep lines, append picks, bare lines for links without one | U6 |
| 12-R2 | drop lines of unlinked keys, except when the link list is incomplete, the line is unreadable, or the key is outside the configured repositories | U6 |
| 12-R3 | explicit replacement per key | U6 (used by U12, U16) |
| 12-R4 | relations mode merges even without new links; ledger on change; saved-entry issues skip the no-candidates shortcut | U6 |
| 12-R5 | relations dry run saves the merged section | U6 |
| 12-R6 | full re-triage carries earlier lines over | U6 |
| 12-R7 | reasons saved to state before linking, written next run in either mode, cleared after the write | U6 |
| 12-R8 | no ledger restore; lost reasons return only through 12-R11 | U16 |
| 12-R9 | `SKILL.md` triage paragraph (`:53`, the origin's `:51`), the candidates pitfall (`:92`, the origin's `:88`) and #39's R21 updated | U6, U16, U17 |
| 12-R10 | tests in `tests/test_triage_config.py`, failing first | U6, U16 |
| 12-R11 | reasons for bare links inside #39's R23 pass | U16 |

**#46 Triage sets Priority** (`docs/brainstorms/46-priority-from-triage.md`)

| ID | Gist | Units |
|---|---|---|
| 46-R1 | triage owns Priority P1-P4: sets it when empty, may change it on re-evaluation | U8, U9 |
| 46-R2 | bases in order: the owner's words, the strategy, the nature of the issue | U8 |
| 46-R3 | Priority row in the record; a change gets a row naming what changed | U8, U9 |
| 46-R4 | re-evaluation triggers; triage's own writes never trigger | U9 |
| 46-R4a | change detection kept in state | U9 |
| 46-R5 | keep by default; change only with a named trigger | U8, U9 |
| 46-R6 | continuous fill at the usual pace | U9 |
| 46-R7 | existing priorities stay until a trigger | U9 |
| 46-R8 | outside threads at most P2 in Needs decision (script clamps); outside text re-evaluation at most daily | U8, U9 |
| 46-R9 | Reject: no Priority set, existing value kept | U8, U9 |
| 46-R10 | umbrellas derive the most urgent Priority | U7 |
| 46-R11 | Priority changes appear in the cron report | U7, U8, U9 |
| 46-R12 | every "triage never touches Priority" rule changes, in `SKILL.md`, `AGENTS.md` and the docstring | U10 |
| 46-R13 | Priority is a required field with four options | U7 |

**#39 Explicit duplicate flag** (`docs/brainstorms/39-explicit-duplicate-flag.md`; includes all of #8)

| ID | Gist | Units |
|---|---|---|
| 39-R1 | written definition of a duplicate; no threshold | U11 |
| 39-R2 | the original is open, in the same repository, by any author | U11 |
| 39-R3 | the older issue is the original unless exactly one is analysed; one direction per pair | U11, U12 |
| 39-R4 | rejected pairs never flagged again; read from GitHub; reset is not rejection; Undo reminder | U11, U12 |
| 39-R5 | compares title and body; outside issues use the committed spec | U11 |
| 39-R6 | pairs from candidates plus linked issues; script picks; capped and noted | U11 |
| 39-R7 | isolation of outside text | U11 |
| 39-R8 | own per-call cap, daily and outside shares, worst case before each call; failure never flags | U11, U14 |
| 39-R9 | judge on in this PR with opus high; every judgement logged as an observation (amended by the owner's decision, see Changes) | U11, U18 |
| 39-R10 | Reject and Status; prompt line under the switch; first alternative | U11, U12, U14 |
| 39-R11 | several originals: oldest analysed, else oldest | U12 |
| 39-R12 | flag block at the top, script-built; outside-text rule; newer-candidate path | U12 |
| 39-R13 | forced relates-to link; script-built related line for outside-text pairs | U12 |
| 39-R14 | chat line names the original; Undo reminder | U12 |
| 39-R15 | "Duplicate of #N" marking, script-built, once per pair, no retry | U13 |
| 39-R16 | marking switched on only after the recorded GitHub test | U18 |
| 39-R17 | query builder with short term sets | U15 |
| 39-R18 | slow backfill over triaged leaves | U14 |
| 39-R19 | duplicate-only run for one issue | U14 |
| 39-R20 | "has an analysis"; merge into the analysed issue; report-only for two analysed | U11, U12, U14 |
| 39-R21 | documents | U17, U18 |
| 39-R22 | recall measured against a reference (reference amended, see Changes) | U15, U18 |
| 39-R23 | one-time relations re-check per search version, after #12's fix, amended by 12-R11 | U16 |
| 39-R24 | the analyst of an outside issue reads its closed duplicates | U17 |

### Changes to the origin documents

- **39-R9 follows the owner's decision of 01.12.2026** (relayed on #46, https://github.com/99LevelsUp/codesigliere/issues/46#issuecomment-7337151243, and on #39, https://github.com/99LevelsUp/codesigliere/issues/39#issuecomment-7337151697). Model selection is a long process of weeks or months and dozens of observations. For now it only collects data; the analysis and evaluation come later (#68, #79). The owner accepts somewhat higher costs now for judging model quality, and the whole plan ships in one PR without waiting for a model selection. Therefore:
  - The full procedure of `references/model-selection.md` is no longer a gate before the check is switched on.
  - The judge runs with a strong model: opus with effort high, the reference config of 39-R9's procedure. The duplicate check is switched on in this PR (U18), and its switch still governs 39-R10's prompt line.
  - Every judge call is logged as an observation in `model-stats.jsonl`, as `references/model-selection.md:97-98` prescribes for production runs. Every rejection by the owner that the observation pass records is logged there too, as the outcome of that judgement (U11, U12).
  - 39-R9's labelled sample is not built. 39-R22's reference takes known duplicate pairs from GitHub directly (next bullet).
  - #39's success criterion "The model-selection table exists and the owner has picked the model (R9)" becomes: "the judge's model, effort and per-call cap are recorded in `references/model-selection.md` with a link to the owner's decision, and every production judge call appends an observation line."
- **39-R22's reference** loses R9's labelled pairs. In their place it takes the known duplicate and partial-overlap pairs that exist on GitHub: issues closed as duplicates, and triage records that name a duplicate. It keeps its other two sources, the existing relates-to pairs and #8's three cases.
- **35-R3's fake GitHub is an in-memory model, not recorded answers** (KTD2). 35-R3 asks for "recorded GraphQL and REST answers" and "recorded structured output". The harness answers from an in-memory model of repositories and issues instead, and the fake model returns canned results per key. The intent stays the same: whole rounds without the network, every write recorded in order. Later units extend one fake instead of re-recording answers. U3 writes this change into #35's document.
- **39-R23 includes 12-R11.** The one-time relations re-check also asks for the reasons of links that have none, under 12-R11's rules. #12 prices it.
- **Three #39 statements are corrected, as 12-R11 requires:**
  - "Issues without candidates are marked as checked without a model call". Corrected: in the pass, an issue with bare link lines gets a model call, and an issue with a saved 12-R7 entry gets the merge without one (12-R4).
  - "Relations mode only links and rewrites the related section". Corrected: relations mode links and merges, and in the pass it also asks for missing reasons.
  - The scope boundary "Relations, closed and umbrella modes keep their behaviour". Corrected: relations mode changes by 12-R4, R5, R7 and R11; closed mode keeps its behaviour; umbrellas gain 46-R10.
- **39-R21** adds 12-R11 to the `SKILL.md` description of the relations re-check.
- **#39's R23 success criterion gains a clause:** a dry run of the pass on an issue with bare lines shows reasons where the model sees a connection. The dry run adds or removes no link, puts no outside linked issue's body into a trusted batch, and stays within the daily cap.
- U17 writes the #39 changes into `docs/brainstorms/39-explicit-duplicate-flag.md`.
- **39-R15's marking is posted bare** (owner's decision of 02.12.2026, relayed on #39, https://github.com/99LevelsUp/codesigliere/issues/39#issuecomment-7350041025). 39-R16's test (https://github.com/99LevelsUp/codesigliere/issues/39#issuecomment-7349007230) hit the stop condition "works only without the marker": behind the marker line GitHub does not mark the issue, while a bare "Duplicate of #N" marks it, adds no label and leaves it open. The owner resolved it with one exception to the marker rule: the marking is exactly "Duplicate of #N", and `MARK_DUPLICATES` is switched on. A trusted comment of that text, bare or behind the earlier marker line, counts as triage's own write: it is never the owner's words, a step record, a trigger or a mention (U18).
- **46-R12's fix of "Later is Priority P4" is already in place.** `SKILL.md:43` reads `"Later" is Priority P3 (P4 = doubtful)`, so U10 only re-checks it.

Product Contract preservation:
- by the owner's decision of 01.12.2026: 39-R9, 39-R22's reference, and #39's R9 success criterion;
- by 12-R11 (#12 Q3, session-settled): 39-R23, 39-R21, #39's scope boundary and #39's R23 success criterion;
- 35-R3's mechanism, with the same intent.

Everything else is unchanged.

### Key Decisions

The origin documents' Key decisions apply unchanged, except 39-R9's procedure (first bullet). The session-settled ones that the units implement:

- **Model selection only collects data; the judge runs now with a strong model; one PR for the whole plan** (session-settled: user-directed, 01.12.2026, https://github.com/99LevelsUp/codesigliere/issues/46#issuecomment-7337151243 — chosen over waiting for 39-R9's full procedure before switching the check on: model selection takes weeks or months of observations, and the owner accepts the higher cost now). Governs 39-R9, 39-R22's reference, U18 and the PR cut.
- **Triage owns Priority, with no owner-protected value** (session-settled: user-directed — chosen over "set only where empty, the owner's value always wins": the owner starts urgent work outside the agents and steers through text). Governs 46-R1.
- **The owner's urgency words beat the strategy** (session-settled: user-approved — proposed against "only taken into account beside the strategy": the words are more specific and newer). Governs 46-R2.
- **Strategy first, the nature of the issue otherwise** (session-settled: user-directed; see origin). Governs 46-R2.
- **Same model as the rest of triage, haiku high, no model test** (session-settled: user-directed — chosen over measuring models first: the owner judged the decision no harder than the others). Governs 46-R1.
- **Triggers: a strategy change, a later step, a text change** (session-settled: user-directed — chosen over strategy changes only and a weekly re-run). Governs 46-R4.
- **Existing priorities are the starting state** (session-settled: user-directed — chosen over re-evaluating the whole queue and over clearing them). Governs 46-R7.
- **Known-bug tests now, as expected failures** (session-settled: user-directed — chosen over leaving each test to its fix). Governs 35-R4.
- **#61's test parts merge into #35; its discovery cache stays** (session-settled: user-directed — chosen over keeping #61 separate and over merging the cache). Governs 35-R5.
- **Two test layers** (session-settled: user-directed — chosen over unit tests only: write order and dry run need whole rounds). Governs 35-R2, 35-R3.
- **Stages are described so an agent finds its own tool** (session-settled: user-directed, 29.11.2026). Governs 58-R1, 58-R6.
- **Option texts go through #69; no re-render; "Claude Code class" kept; minutes indicative** (session-settled: user-approved, 29.11.2026). Governs 58-R5, 58-R5a, 58-R6, 58-R7.
- **#39 Q1-Q7: definition, originals, linking, backfill, model choice, search, outside originals** (session-settled: user-approved Q1, Q2; user-directed Q3-Q7; Q5's procedure amended by the owner's decision of 01.12.2026). Governs 39-R1, R2, R5, R9, R13, R15-R19.
- **OQ1: a pair with an analysed issue merges into it** (session-settled: user-approved). Governs 39-R3, R11, R18-R20.
- **OQ2: #39 takes over all of #8** (session-settled: user-directed). Governs 39-R17, R22, R23.
- **OQ3: marking for every flagged pair, the link, and the analyst reading closed duplicates** (session-settled: user-directed). Governs 39-R13, R15, R24.
- **OQ4: the re-check after brainstorm runs only in the closing triage** (session-settled: user-approved). Governs 39-R19.
- **OQ5: Undo by hand after a reminder** (session-settled: user-approved). Governs 39-R4, R14, R16.
- **OQ6: the GitHub test runs in codesigliere with the cron paused** (session-settled: user-directed). Governs 39-R16.
- **#12 Q1: relations mode and full re-triage both merge** (session-settled: user-approved). Governs 12-R6, R9.
- **#12 Q2: an interrupted run's reasons are saved before linking** (session-settled: user-approved). Governs 12-R7.
- **#12 Q3: lost reasons return through #39's re-check** (session-settled: user-directed; recommendation was (a)). Governs 12-R8, R11.

### Scope Boundaries

The origin documents' scope boundaries apply unchanged. In addition:

- **Not in this bundle:**
  - fixing #2-#7, #9-#11, #13, #14 and #45 (only their tests, 35-R4);
  - the Source-line gap in candidate withholding (#3, see C13);
  - #69's option-list update (58-R6 hands over texts only);
  - #53's rewrite of framework names in `SKILL.md` and `flow.md`;
  - the closing triage of #70 (39-R19 only exposes the run);
  - #66's renames (accepted by name in 39-R20);
  - #61's discovery cache;
  - the analysis and evaluation of the judge's observations, and any change to the general model-selection procedure (#68, #79);
  - a STRATEGY.md for hermes-flow;
  - milestones.
- **Considered and not built:**
  - *A script-level guard against outside text raising its own priority beyond 46-R8's clamp.* The record row (46-R3) and the report line (46-R11) show a wrong value at once, and the owner corrects it with urgency words. Build it if a manipulated priority is seen.
  - *Rebuilding the cache of flagged issues (KTD10) after a lost `state.json`.* It takes a lost state and an owner rejection in the same window, and the result is a repeated flag that shows in the chat line. Build it if it happens.
  - *Sharing searches between the duplicate backfill and the relations re-check across rounds* (39-R23 says "may"). Only an in-run memo is built. Build the cross-round version if search time becomes the bottleneck.
  - *Keeping Priority change rows across full re-triages.* The ledger keeps every change (C9).
  - *Raising the daily cost limit for the opus judge.* The judge's spend counts within today's `DAILY_USD_LIMIT` (`issue-triage.py:78`), so the backfills only slow down when it is used up. Raise the limit only on the owner's word.

#### Deferred to Follow-Up Work

New issues, filed in U19:

- `SKILL.md:86` disagrees with `:33-36` on outside Bugs (from #39).
- Candidates whose body carries the outside Source line keep their text (from #12). Check #3 first, which may be this bug.
- Triage context files label relayed owner answers as model output (`issue-triage.py:527-528`; C8). Under `SKILL.md:61`, a relayed answer counts as the owner's decision.

### Success Criteria

- Each origin document's Success criteria section applies, with the changes above: #39's R23 criterion is extended, and #39's R9 criterion is replaced.
- CI is green, and the only expected failures are the open known bugs.
- One PR closes the six issues, with commits per member.
- After the deploy, the first cron rounds:
  - report no skipped project;
  - show Priority fills;
  - show duplicate backfill progress, with one observation line per judge call in `model-stats.jsonl`;
  - show relations re-check progress where U18 switched it on;
  - stay within the daily cap.

---

## Planning Contract

### Conflicts between the documents and how they are resolved

- **C1.** 12-R11 changes 39-R23. *Resolution:* applied (Changes to the origin documents). *Evidence:* #12's Q3 answer is session-settled, user-directed.
- **C2.** 35-R4 lists #12's bug as an expected-failure test, but #12 is fixed in this PR. *Resolution:* U6's first red test is that test, and no mark ever lands. *Evidence:* 35-R4 requires the mark to go when a fix lands, so the end state is the same.
- **C3.** #46's estimate assumes no #35 harness, but the harness lands first (U3). *Resolution:* #46's round-level criteria use the harness — "later rounds without a manual run" and "own writes never trigger". The pure logic stays unit-tested.
- **C4.** 46-R12 asks to fix "P4" in `SKILL.md`. *Resolution:* nothing to fix; `SKILL.md:43` already says P3.
- **C5.** Prompt lines shared by #58, #46 and #39. *Resolution:* each line is edited once, in the order #58, #46, #39:
  - #58 edits `issue-triage.py:600-603`, adds one `RECORD` rule and edits `EFFORT_RULES`;
  - #46 adds its own priority block and one `RECORD` line;
  - #39 edits only `:604`.

  #69, outside the bundle, rewrites `:600-604` later.
- **C6.** 39-R4 says a pair named in the flag block is not flagged again, but also that a reset issue is checked again. *Resolution:* while a record stands, named pairs are skipped. A full re-triage carries over only rejected pairs, so the other pairs are checked again. The marking stays once per pair through the GitHub scan (39-R15). *Evidence:* 39-R4's carry-over sentence and its rejection success criterion.
- **C7.** Under 39-R4 the owner can reject a pair in their own words, but the script cannot read free text in general. *Resolution:* two layers:
  - A script check catches the plain form. If an owner comment without a marker, on either issue, names the other issue and says "not a duplicate", the pair is skipped without a judge call and recorded as rejected in the flag block (U11).
  - Every other owner comment without a marker that references the other issue goes to the judge, which is told such words decide.

  The observation pass (KTD10) records rejections made through the fields.
- **C8.** 46-R2a excludes marked comments. `SKILL.md:61` counts a relayed answer as the owner's decision, and the carried rule says the relayed comment records his answer faithfully: a quote when it is short, otherwise its meaning. *Resolution:* 46-R2a stands as written for priority. How triage reads relayed answers in general goes into a new issue. Today `issue-triage.py:527-528` labels them model output. *Evidence:*
  - 46-R2a is explicit and owner-approved.
  - `SKILL.md:61` defines decisions, not urgency.
  - Under the carried rule, a relayed comment may hold an agent's rendering of the owner's meaning rather than his words. The script cannot check the sender id the rule requires. Counting such text as urgency would let agent-written text move Priority.
  - Relabelling would change the context of every mode, which is beyond #46.
- **C9.** 46-R3 wants a row for each change, but a full re-triage rewrites the record. *Resolution:* change rows live until the next full re-triage, and the ledger keeps every change.
- **C10.** 46-R3 wants a record row, but umbrellas (46-R10) have no model-written record. *Resolution:* umbrella Priority changes go to the ledger and the report, like umbrella Estimate and Status (`:1208-1214`). The same fallback applies to a leaf without a triage record or without a Decisions table (KTD7).
- **C11.** 39-R19 says "`--only repo#N`" without naming a mode. *Resolution:* `--only repo#N --mode duplicates`. `--mode` is how forced modes are chosen (`:1335`).
- **C12.** 12-R10 names `tests/test_triage_config.py`, while #35 adds new test files. *Resolution:* #12's tests stay where 12-R10 says.
- **C13.** 39-R6 and 12-R11 both look up linked issues. *Resolution:* one helper (U11) that raises on an outage. The mention loop keeps its own code, and candidate withholding keeps its association-only test. That way #5 and #3 stay the expected failures U4 shows instead of being fixed silently.
- **C14.** 35-R3 pins today's order (estimate history before the comment), while `SKILL.md:96` documents the reverse. *Resolution:* #9's expected failure holds the documented order, and #9's fix flips both tests.
- **C15.** Three backfills share one daily cap: 46-R6, 39-R18 and 39-R23. *Resolution:* the order within a round is full, closed, priority, relations, duplicate backfill, and each backfill spreads over rounds (`SKILL.md:89`). Priority mode takes at most 8 issues per round (KTD18), so a STRATEGY.md change cannot take every `--max` slot (default 20, `:1331`) from relations work, as in bug #14's pattern. The remaining delay of a few rounds is accepted.
- **C16.** 39-R8 says "the record says the issue was not checked". *Resolution:* full mode writes this in the new record. The backfill leaves an existing record untouched, since that record never claimed a check, and the issue stays due. Both full mode and the backfill set `dup_checked` only when the check completes. A check skipped for the run budget (KTD9) counts as not completed.

### Key Technical Decisions

- **KTD1. Order and delivery.** One PR. Each shared artifact gets one creator earlier in the branch:
  - #35's tests come first, because every later unit proves itself on them;
  - #58 comes next, so its neutrality test guards every prompt added later;
  - U15 (#39/#8's search) is built right after U5, out of number order. It needs only U3, and the paced recall measurement it enables (39-R22) is the longest calendar wait. U18's 39-R22 part starts as soon as U15 is committed;
  - #12 comes before #46 and #39, because it creates the run context and the replacement hook (12-R3) that 39-R13 and 12-R11 use. #12's document also puts its commit before 39-R13 and 39-R23;
  - #46 comes before the rest of #39, because #39's flags follow 46-R9 and #46 does not wait on any measurement;
  - the rest of #39 comes last, with its measurements.

  Build order: U1, U2, U3, U4, U5, U15, U6, U7, U8, U9, U10, U11, U12, U13, U14, U16, U17, U18, U19.
- **KTD2. Test seams at `run` and `ask_model`.** The fake GitHub answers from an in-memory model of repositories and issues, not recorded blobs, so later units extend one fake (a change to 35-R3's wording, see Changes). The helper module has no `test_` prefix, so discovery does not collect it.
- **KTD3. Run context.** `main()` builds one object and passes it to every apply function. It carries:
  - state;
  - the dry flag;
  - an immediate atomic save (`save_state`, `:1243-1249`);
  - spend and limit checks;
  - the index;
  - report and notice sinks.

  U6 creates it; U8, U9 and U11 extend it. Three members need state and budgets inside apply functions, so this is one signature change instead of three. The direct calls in tests change once, in U6.
- **KTD4. The merge is a pure function of the section text** (12-R1 to R3). Keys are parsed from the `ref` form (`:275-277`), and the same parser later reads flag blocks (KTD10). Pending reasons are stored as rendered lines under the issue key, with title, state and outside marker already applied, so the next run needs no lookup.
- **KTD5. `decide_priority` is a pure function.**
  - Inputs: the current value, the model's fields, the fired trigger ids, whether the thread is trusted, the Status after this run's changes, and the next step.
  - Output: the value to write (or none) and the row text.
  - It fills when empty and changes a value only when the model names a fired trigger id. It applies 46-R8's clamp and writes nothing on Reject.
  - The script enforces 46-R5, not the model.
- **KTD6. Change detection.**
  - Project level: the latest commit touching STRATEGY.md comes from a REST GET (`commits?path=STRATEGY.md&per_page=1`) per repository. This is independent of mirror refresh, which runs only when there is model work (`:1418-1419`). The open milestones' titles come from the repository level of `LIST_Q`'s first page.
  - Issue level: `LIST_Q` gains `updatedAt` and `milestone{title}`. When an issue's `updatedAt` differs from state, it is loaded lean and fingerprinted:
    - a hash of title and body;
    - the milestone;
    - a hash of the newest step record — a trusted marker comment other than `triage`, `closed`, `estimates` or the duplicate marking;
    - the newest owner comment — the project owner's login, no marker, not the duplicate marking.
  - The duplicate marking's text pattern is a module constant defined in U9, which uses it to exclude the marking. U13 builds the comment from the same constant.
  - First sight is a baseline and never a trigger. A failed lookup neither triggers nor updates the baseline.
  - Baselines are spread over rounds: at most 20 first-sight lean loads per round (KTD18), after the work selection's loads and within the run budget. On the first round after the deploy, or after a lost `state.json`, every open issue is new. With the spread, the cost becomes a few rounds of 20 paced loads instead of one round with hundreds. Until an issue has a baseline, it is not watched for issue-level triggers. Project-level triggers and the empty-Priority fill need no baseline, and a full or priority evaluation stores one (U9 step 5).
  - Fallback for A1: if comment edits do not bump the issue's `updatedAt`, `LIST_Q` also reads the last 30 comments' `updatedAt` for the pre-filter.
  - Why: bodies and comments in `LIST_Q` would move megabytes per round. Triage's own writes bump `updatedAt` but leave the fingerprint unchanged, which is exactly 46-R4's "own writes never trigger".
- **KTD7. Priority mode.** A new `MODES` entry: batches of 8, with outside threads alone.
  - It is chosen by its own predicate, not by `wanted_mode`, so an issue can also have relations work in the same round. The predicate: open leaf, triaged, Next step not Reject, not quarantined, and Priority empty or a due trigger ripe.
  - At most 8 issues per round (KTD18, C15).
  - The fresh check in `handle_result` uses the same predicate.
  - It skips the candidate search and never marks `relations_checked`.
  - Order within a round: full, closed, priority, relations, then the duplicate backfill.
  - Writes: record row, ledger, Priority last.
  - Fallback: an issue without a triage comment, or whose comment has no "Decisions of this triage" table, gets no record write. The row text goes into the ledger line and the report, like umbrellas (C10).
  - Full mode's final fields become Estimate, Priority, Next step, so Next step stays last (`SKILL.md:96`).
- **KTD8. Priority option names.** Read both boards' Priority options (read-only) before fixing `REQUIRED_FIELDS` (`:47-48`), and use the exact names. A missing option makes discovery skip the whole project (`:213-218`). If the two boards differ, or the names are not P1-P4, stop (Goal Capsule).
- **KTD9. The pair judge** is a separate `claude -p` call.
  - Model: `JUDGE_MODEL, JUDGE_EFFORT = "opus", "high"`, constants beside `MODEL`/`EFFORT` (owner's decision of 01.12.2026).
  - Flags: `--tools ""`, `--restricted`, no `--add-dir`, `--strict-mcp-config`, `--disable-slash-commands`, `--no-session-persistence`, a small `--max-turns`, its own `--max-budget-usd` and `--json-schema`. It runs in an empty working directory.
  - The prompt builder is named `prompt_judge`, so #58's test covers it (KTD17). The prompt holds:
    - the 39-R1 definition;
    - both texts inline, inside the untrusted fence, defanged and capped per side;
    - the owner's words about the pair (C7);
    - `SECURITY`.
  - The script assigns pair ids. The schema returns, per id: duplicate yes/no, a reason of at most 300 characters, and at most 5 additions.
  - It runs in the issue's write phase, after validation and before any write.
  - Run budget: today's model call raises `Outage` when less than 420 s remain (`:704-706`). That would stop the run and count toward the outage alert, and the wave guard at `:1518` does not count judge time. So:
    - Before each judge call, if less than `JUDGE_TIMEOUT_S` + 120 s remain, the call is skipped without an `Outage`. The issue is "not checked" (C16), stays due for the backfill, and its other writes go on.
    - While the check is on, the wave guard reserves `JUDGE_TIMEOUT_S` more (`DEADLINE - 420 - JUDGE_TIMEOUT_S`).
    - A real outage of a judge call (classified as today, from stderr only) sets the run's outage flag (`SKILL.md:94`) and skips the remaining judge calls of the run. The issue is "not checked", and its other writes go on.
  - Observations: every judge call that runs, except in a dry run, appends one JSON line to `MODEL_STATS` (`~/.hermes/data/codesigliere/model-stats.jsonl`, `references/model-selection.md:97-98`). The line holds the date, project, issue, step `duplicate-judge`, model, effort, cost, duration, turns, the pair keys with their verdicts, and whether the call held outside text. `MODEL_STATS` is a new path constant, so the harness redirects it (`SKILL.md:100`).
  - Why: with no tools, injected text has nothing to call, and with script-assigned ids the model cannot name another issue (39-R6).
- **KTD10. The rejected-pair memory is GitHub.**
  - Flag blocks in triage records are parsed with KTD4's parser.
  - Before judging, both issues' comments are read once per run (cached). That one read gives the flag blocks, the brainstorm record (39-R20), the owner's words (C7) and any earlier marking (39-R15).
  - A pair named in either issue's block is skipped. On re-triage, only rejected pairs are carried over (C6).
  - State's `dup_flags` caches the issues the script flagged, for an observation pass in each round. When an issue's fields show that it was taken out of Reject, the pass does three things:
    - records the rejection in its block;
    - sends the Undo reminder if a marking exists;
    - appends an outcome line for the pair to `MODEL_STATS`, so the later evaluation (#68, #79) can join verdicts with the owner's answer.
- **KTD11. Flagging an issue other than the checked one** (39-R12 newer candidate, 39-R18, 39-R20) edits that issue's existing record:
  - the flag block goes before `### Summary`;
  - the Next step row of the Decisions table becomes Reject;
  - the old row's value and reason become the first alternative.

  Then its fields are written: Status per `:1087-1088`, Next step Reject last. An issue without a record gets no flag. This path is built in U12 and reused by U14.
- **KTD12. Switches are module constants** beside `MODEL`/`EFFORT` (`SKILL.md:54`):
  - the duplicate check, which also governs 39-R10's prompt line;
  - the marking;
  - `SEARCH_VERSION`: 1 is today's search, 2 is 39-R17's.

  U18 sets them in this PR, each flip in its own commit. The check is switched on by the owner's decision. The marking and `SEARCH_VERSION` follow their measurements.
- **KTD13. The query builder:**
  - tokens come from the title, then the body, after removing code spans and URLs as `query_text` does (`:443-446`);
  - English stop words, very short tokens and numbers are dropped; terms are case-folded and deduplicated;
  - the first set comes from the title's terms, later sets from the body's terms in order, each set with 3-5 terms;
  - at most 3 queries per repository per issue;
  - `:`, `/` and OR/AND/NOT are stripped (`SKILL.md:98`);
  - pacing and the skip after a failed search stay as they are.
- **KTD14. The search version lives in state; absent means 1.** At the start of a run, if it differs from `SEARCH_VERSION`, `relations_checked` and 12-R11's reasons-asked marks are cleared once and the version is saved. A fresh or lost state has nothing to clear and still records the version. 12-R11's pass applies when the version is 2 or more and the issue has no mark under it.
- **KTD15. Measurement tooling.**
  - The recall tool is committed as `tools/search-recall.py`, so it can be re-run on any future search change. It reads only. It holds the triage lock (`HOME/.lock`) so that no cron search competes for the 10-per-minute quota; cron rounds skip while it runs (`:1341-1346`).
  - The judge's calibration calls (U18) and their raw outputs stay under `~/.hermes/data/codesigliere/`, as `references/model-selection.md` does it. Only results enter the repo.
- **KTD16. Known-bug tests** live in one file, named by issue number, and fail on an assertion.
- **KTD17. #58's test enumerates every `prompt_*` builder** of the module, so prompts added by #46, #39 and #12 are covered without editing the test. Every new prompt builder must therefore carry the prefix, in particular `prompt_priority` (U9) and `prompt_judge` (U11).
- **KTD18. Caps:**

| Cap | Value | Why |
|---|---|---|
| pairs per issue (39-R6) | 8 | as many as one search page returns (`SEARCH_RESULTS`, `:81`) |
| judge text per side | 6000 characters | enough for What and Why or a spec's summary and requirements |
| judge per-call cap | 0.30 USD to start | opus high with up to 8 trusted pairs inline; U18 sets it to twice the largest cost of its calibration calls, at least 0.10 |
| judge timeout (`JUDGE_TIMEOUT_S`) | 240 s | a no-tool yes/no call; also the reserve in the wave guard (KTD9) |
| backfill issues per run (39-R18) | 3 | slow and continuous (`SKILL.md:89`) |
| priority issues per run (46-R6, C15) | 8 | one batch; relations and the re-check keep their `--max` slots |
| first-sight baselines per run (KTD6) | 20 | spreads the lean loads after a deploy or a lost state |
| queries per repository per issue (39-R17) | 3 | 1.5x today's two, within the run budget |
| bare keys listed per issue (12-R11) | 10 | covers #12's 9 bare lines |
| outside text re-evaluation (46-R8) | 24 h | "at most once a day" |

### High-Level Technical Design

A round after the bundle. With `--only`, the umbrella, detection and observation steps are skipped, as umbrellas are today.

```mermaid
flowchart TB
  A[configure and list_index] --> B{search version differs from state?}
  B -->|yes| B1[clear relations_checked and reasons-asked marks once - KTD14]
  B -->|no| C
  B1 --> C[umbrellas: Estimate, Status, derived Priority - U7]
  C --> D[priority change detection, at most 20 new baselines - KTD6]
  D --> E[observation pass over flagged issues - KTD10]
  E --> F[select work: full, closed, priority at most 8, relations]
  F --> G[model batches with unchanged isolation; wave guard reserves judge time]
  G --> H[apply per issue; full mode runs the pair check before any write, skipped as not checked when the budget is short]
  H --> I[duplicate backfill, a few issues - U14]
  I --> J[finish: state and report]
```

The life of a flagged pair (39-R4, C6):

```mermaid
stateDiagram-v2
  [*] --> Flagged: check confirms the pair
  Flagged --> Rejected: issue taken out of Reject, seen by the observation pass
  Flagged --> Rechecked: full re-triage rewrites the record
  Rechecked --> Flagged: confirmed again, marking not repeated
  Rechecked --> [*]: not confirmed
  Rejected --> Rejected: carried over on every re-triage
  Flagged --> [*]: owner closes the issue
```

The switches (KTD12):

| Switch | Off | On | Decided by |
|---|---|---|---|
| duplicate check | no pair calls; Reject rule keeps "a duplicate of another open issue" | check in full mode, backfill and `--mode duplicates`; that reason removed; each judgement logged | the owner's decision of 01.12.2026: on, opus high |
| marking | no comment | one "Duplicate of #N" per flagged pair | 39-R16's recorded result |
| `SEARCH_VERSION` | 1: today's two queries | 2: short term sets and the one-time re-check | 39-R22's table |

The triage record after the bundle (script-built parts marked):

```text
<!-- roadmap-issue-flow:triage -->
## Triage (date, automatic, model effort) + disclaimer [+ outside-idea note]
### Duplicate check        script-built, only when there is something to say (39-R12, C16)
  probable duplicate of <ref> (state) <title>; verdict on outside text: yes/no
  reason and additions only where 39-R12 allows; rejected pairs; not checked or cut by the cap
### Summary ... ### Decisions already recorded
### Decisions of this triage   + Priority row and change rows (46-R3)
### Label contradictions
### Alternatives               first alternative when flagged (39-R10)
### Separate problems
### Related issues             merged per key (12-R1); the original's line script-built (39-R13)
### Evidence looked at ... ### Open questions ... Changes made
```

State added to `state.json` (`load_state`, `:1223-1240`, validates each shape):

| Key | Owner | Contents | When lost or unreadable |
|---|---|---|---|
| `pending_reasons` | 12-R7 | issue key: {linked key: rendered line} | bare "(linked earlier)" lines (12-R7) |
| `reasons_asked` | 12-R11 | issue key: search version | the pass asks again (12-R11) |
| `search_version` | 39-R23 | integer; absent means 1 | recorded again; nothing left to clear |
| `dup_checked` | 39-R18 | issue key: time; set by the backfill and by full mode when the check completes (C16) | backfill runs again; GitHub memory prevents second flags |
| `dup_flags` | 39-R4 | flagged key: original keys (a cache) | observation waits for the next re-triage |
| `priority` | 46-R4a | strategy sha per repo, milestone titles per project, per issue: last `updatedAt`, fingerprint, due triggers, last outside re-evaluation | new baselines spread over rounds (KTD6), no burst of re-evaluations (46-R7) |

Outside `state.json`, judge observations go to `model-stats.jsonl` (KTD9, KTD10). A lost file loses observations only, never behaviour.

### Assumptions

- A1. GitHub bumps an issue's `updatedAt` when one of its comments is edited. U9 checks this read-only on an issue with an edited record, and KTD6 has the fallback.
- A2. The boards' Priority options are named P1, P2, P3 and P4 (`flow.md:19`). KTD8 checks this.
- A3. #3 is the sibling-candidate Source-line gap (`issue-triage.py:475-477`, `:494-496`). U4 confirms it from the issue.
- A4. Analysed outside issues have their spec at `docs/brainstorms/<N>-*.md` in their repository (39-R5, as on this branch).
- A5. GitHub's ubuntu runners have git and rsync for 35-R7's tests.
- A6. `claude -p --model opus --effort high --tools ""` runs on the owner's subscription like the triage model. U18's calibration measures its cost per call and checks its isolation with a canary.
- A7. PR #80 is merged before the bundle is built. Its carried `SKILL.md` is the version this plan's `SKILL.md` references point to.

### Risks and Dependencies

| Risk | Mitigation |
|---|---|
| Priority option names differ, and discovery skips a whole project after deploy | KTD8 read before coding; post-deploy dry run (U19) |
| Comment edits do not bump `updatedAt`, so step-record updates are missed | A1 check and KTD6 fallback |
| One PR waits on 39-R16 and 39-R22, so #46 ships later | U15 and the recall run start right after U5 (KTD1); 39-R16 runs as soon as U13 exists; merge gates are listed |
| The opus judge and three backfills share the subscription quota and the daily cap | slow by design (C15, KTD18); own per-call cap with the worst case before each call; tell the owner the expected load first (`model-selection.md:107-108`); the daily cap stays (Scope) |
| A judge call late in the run stops the run with an `Outage` | KTD9's budget check marks the issue not checked; the wave guard reserves judge time |
| Priority work after a STRATEGY.md change starves relations work | at most 8 priority issues per round (C15, KTD18) |
| The first round after the deploy lean-loads every open issue at once | at most 20 baselines per round (KTD6) |
| Public writes: marking comments on public repositories, throwaway issues | switched on only after 39-R16; closing only with the owner's in-session go-ahead (`SKILL.md:79`) |
| 39-R22's searches compete with cron searches and trip `_search_down` | the tool holds the triage lock (KTD15) |
| A bundle change silently fixes a known bug, giving an unexpected success | stop condition; C13 keeps the mention loop and candidate withholding as they are |
| Changing the apply-function signatures breaks existing tests | KTD3 changes them once, in U6 |
| A dry run from the worktree uses the live data directory | allowed by `SKILL.md:53` (previews, context, log); the lock prevents overlap |
| The live skill drifts again before the build | carried verbatim as U1's first commit (Goal Capsule) |

### System-Wide Impact

- GitHub writes grow:
  - Priority on every open issue;
  - record edits on issues other than the checked one (KTD11);
  - marking comments, once switched on.
- `state.json` grows by six keys, each robust to loss (state table).
- `model-stats.jsonl` grows by one line per judge call and per observed rejection.
- Every new prompt is covered by #58's test. Each keeps the sandbox flags of `ask_model` (`:708-712`), except the judge, which has no tools (KTD9).
- The cron report gains Priority, duplicate and Undo-reminder lines (46-R11, 39-R14).
- Daily spend shifts toward the opus judge within the unchanged cap.

### Sources

- The five origin documents.
- The owner's decision of 01.12.2026 (links in the metadata).
- `AGENTS.md` (Checks, Security, `:31-33`, `:47`).
- `SKILL.md:43-106` (the carried version), in particular `:53`, `:55`, `:58`, `:61`, `:75`, `:79`, `:89-104`; `flow.md:16-29`.
- `references/model-selection.md`, in particular `:97-98` and `:104-110`.
- `tools/deploy.sh:16-46`.
- `.github/workflows/ci.yml:19-23`.
- `tests/test_triage_config.py:16-25`, `:31-58`, `:319-333`, `:416-425`.
- `issue-triage.py` at the lines cited in each unit.

---

## Implementation Units

| U | Title | Member | Key files | Depends on |
|---|---|---|---|---|
| U1 | Test foundation and safety unit tests | #35 | `tests/harness.py`, `tests/test_triage_safety.py` | none |
| U2 | Drift-guard tests for deploy.sh | #35 | `tests/test_deploy.py` | none |
| U3 | Whole-round harness | #35 | `tests/harness.py`, `tests/test_triage_rounds.py` | U1 |
| U4 | Known-bug tests | #35 | `tests/test_known_bugs.py` | U1, U2, U3 |
| U5 | Framework-neutral prompts, indicative minutes | #58 | `issue-triage.py`, `tests/test_prompts.py` | U1 |
| U6 | Related section merged per key | #12 | `issue-triage.py`, `tests/test_triage_config.py` | U1, U3 |
| U7 | Priority required, read and derived for umbrellas | #46 | `issue-triage.py`, `tests/test_priority.py` | U3 |
| U8 | Priority in full triage | #46 | `issue-triage.py`, `tests/test_priority.py` | U5, U6, U7 |
| U9 | Change detection and priority mode | #46 | `issue-triage.py`, `tests/test_priority.py` | U8 |
| U10 | Priority documents | #46 | `SKILL.md`, `flow.md`, `AGENTS.md` | U9 |
| U11 | Duplicate check: pairs, isolation, judge, observations | #39 | `issue-triage.py`, `tests/test_duplicates.py` | U5, U6, U8 |
| U12 | Flags, links, records, chat line | #39 | `issue-triage.py`, `tests/test_duplicates.py` | U11 |
| U13 | Duplicate marking comment | #39 | `issue-triage.py`, `tests/test_duplicates.py` | U9, U12 |
| U14 | Duplicate backfill and duplicate-only run | #39 | `issue-triage.py`, `tests/test_duplicates.py` | U12 |
| U15 | Short-term-set search and recall tool | #39, #8 | `issue-triage.py`, `tools/search-recall.py`, `tests/test_search.py` | U3 |
| U16 | One-time relations re-check with recovered reasons | #39, #8, #12 | `issue-triage.py`, `tests/test_triage_config.py` | U6, U11, U14, U15 |
| U17 | Duplicate-check documents | #39, #12 | `SKILL.md`, `flow.md`, #39's document | U12-U16 |
| U18 | Measurements, calibration and switch decisions | #39, #8 | constants, `model-selection.md` | U11, U13, U14, U15 |
| U19 | Bundle verification, gates, PR, deploy | all | none | all |

Build order (KTD1): U1-U5, U15, U6-U14, U16-U19. U18's 39-R22 part starts right after U15.

Execution note for every unit: write the unit's tests first and see them fail, then implement.

### U1. Test foundation and safety unit tests

- **Goal:** one way to load the script in tests that can never reach live data, plus unit tests for the safety functions that are correct today.
- **Requirements:** 35-R1, 35-R2 (except the deploy guard), 35-R3a (loader), 35-R5 (search filtering, mentions), 35-R6.
- **Dependencies:** none.
- **Files:** `tests/harness.py` (new), `tests/test_triage_config.py`, `tests/test_triage_safety.py` (new).
- **Approach:**
  1. Check that PR #80 is merged and that `bundle/46` is rebased on main. Then `diff -r` the live skill and script against the repo (`SKILL.md:267`). If anything still differs, carry it verbatim as a separate first commit (`AGENTS.md:31-33`). Drift is a carry, not a stop.
  2. `tests/harness.py` loads the module once and redirects every path constant, including `CONFIG`, which `tests/test_triage_config.py:22` misses today (`SKILL.md:100`). Later units add their constants (U11's `MODEL_STATS`) to the same list.
  3. A reset helper restores the per-test globals:
     - `DEADLINE`, which is fixed at import (`issue-triage.py:103`);
     - `SEARCH_INTERVAL_S = 0`;
     - `_last_search`, `_search_down` and `_repo_labels`;
     - the project registry.
  4. `tests/test_triage_config.py` takes its module from the helper instead of loading its own copy.
- **Patterns to follow:** `mock.patch.object` and `fake_gql` (`tests/test_triage_config.py:44-58`, `:416-425`).
- **Test scenarios:**
  - `defang`: runs of 5 to 8 `=` no longer contain the fence string. A body holding `===== END UNTRUSTED TEXT =====` appears defanged in the context file (`write_context` with the git log stubbed).
  - `neutralise`:
    - each family of `SECRET_RE` becomes `[redacted]`;
    - `<`, `>` and `&` are escaped, and backticks become quotes;
    - `@user`, `#12`, `GH-12` and `![x](y)` are broken;
    - URLs, `www.` and e-mail addresses are wrapped in code;
    - several lines collapse into one;
    - a leading `#`, `|`, `=`, `*`, `+` or `-` is stripped;
    - the length limit cuts the text before escaping.
  - `cell` escapes `|`. `finish_body` refuses a body containing a secret and caps it at 60000 characters.
  - Withholding: a search hit whose author association is NONE gets an empty snippet and the context line `(outside author; text withheld)`. An OWNER hit keeps at most 300 characters.
  - Quarantine:
    - below `MAX_FAILS`, not quarantined;
    - three failures within 24 h, quarantined;
    - after 24 h, the entry is dropped;
    - `count_fail` notifies only at the third failure.
  - `hybrid_search` keeps the queried repository's items in any letter case, and drops other repositories and pull requests.
  - `mention_keys` with `owner/repo#N`, `x.repo#N`, `.../issues/5#issuecomment-1`, a bare `#N`, and keys of another project. The tests pin today's results; a result that looks wrong becomes a new issue, not a fix here.
- **Verification:** green locally and in CI. Reverting `defang`, `neutralise` or the withholding in `find_candidates` turns at least one test red. The mutation is made from content saved in Python (`SKILL.md:101`).
- **Estimate:** 70 min.

### U2. Drift-guard tests for deploy.sh

- **Goal:** prove that `tools/deploy.sh` refuses real drift and allows what it should, without touching the real repository or `~/.hermes`.
- **Requirements:** 35-R2 (deploy guard), 35-R5, 35-R7; 35-R4 for #45.
- **Dependencies:** none.
- **Files:** `tests/test_deploy.py` (new).
- **Approach:** each test builds a temporary directory with a bare origin and a clone. The clone holds a copy of `tools/deploy.sh` and small stand-ins for the skill, the script and `hermes/triage-config.json`, pushed to `main`. The test runs the copy with `HERMES_HOME` and `HOME` inside the temporary directory and a git identity in the environment. Assertions read the exit code, stderr and the installed files.
- **Test scenarios:**
  - The first deploy, without a stamp, installs the skill, script and configuration, and writes the stamp.
  - With the stamp at a commit without a configuration and no live configuration, the deploy succeeds (`tools/deploy.sh:33-37`).
  - With the same stamp and a different hand-written live configuration, it is refused with the drift message, and the live files stay unchanged.
  - With a live skill file edited after a deploy, it is refused; `--force` installs anyway.
  - A dirty checkout, or a HEAD that is not `origin/main`, is refused (`:18-21`).
  - #45, expected failure: the live copy already equals the new HEAD but differs from the stamp. The test expects success.
- **Verification:** green in CI. #45's test, run once without the mark, fails on its exit-code assertion.
- **Estimate:** 50 min.

### U3. Whole-round harness

- **Goal:** run whole triage rounds (`main()`) against a fake GitHub and a fake model, and observe every write in order.
- **Requirements:** 35-R3 (with the mechanism change under Changes), 35-R3a, 35-R6.
- **Dependencies:** U1.
- **Files:** `tests/harness.py`, `tests/test_triage_rounds.py` (new), `docs/brainstorms/35-tests-for-triage.md` (the 35-R3 note).
- **Approach:**
  1. A fake `run` answers both `gh` and `git` (KTD2):
     - GraphQL queries are recognised by identity with `LIST_Q`, `ISSUE_Q_FULL`, `ISSUE_Q_LEAN`, `BRIEF_Q`, `DISCOVER_Q` and `TYPES_Q`, and mutations by name. Each query's answer is rendered from the in-memory state in that query's shape: project items with field values, sub-issues, relations, comments, parent;
     - REST calls are recognised by method (`-X`, otherwise GET) and path. These include the hybrid search with its `-f` parameters (`:456`) and the two `--paginate --jq` reads with their fixed expressions: comments as JSON lines (`:881-882`) and label names (`:970`);
     - `gh project item-edit` is a field write (`:868`);
     - `git` returns canned log lines;
     - any unknown call fails the test.
  2. The fake holds repositories and issues and answers from that state: fields, comments, labels, links, sub-issues, and an `updatedAt` that every issue write bumps.
  3. Writes are mutations, non-GET REST calls, item edits, ledger lines and `state.json` (35-R3). They are recorded in order.
  4. A fake `ask_model` returns canned results per key and charges `spend` like the real one (`:728-729`). It can fail, or raise `Outage`.
  5. A round runner sets `sys.argv` (always with `--config` pointing at a temporary configuration), resets the globals (U1), and captures stdout. It returns the exit code, writes, report, ledger and state.
  6. Add the 35-R3 mechanism note (Changes to the origin documents) to #35's document.
- **Execution note:** build the fake against the real query text, and let unknown calls fail loudly instead of answering defaults.
- **Test scenarios:**
  - A full round on one new trusted issue writes in 35-R3's order: item, Product, empty Status, type, labels, links, Status change, estimate history, comment, ledger, Estimate, Next step.
  - The same round with `--dry-run` makes no writes and leaves no ledger and no `state.json`. `dry/` holds the record preview; context files and the log are allowed.
  - A closed round writes the closing comment, the ledger, then Next step Done.
  - A relations round with one pick writes the link, the section PATCH, then the ledger.
  - `--only` with a mode that does not fit the issue gives a notice and no writes.
- **Verification:** green. Scrambling the final field writes in `publish` (`:1067-1068`) turns the order test red.
- **Estimate:** 160 min.

### U4. Known-bug tests

- **Goal:** every testable open Bug of hermes-flow has a test that shows it now.
- **Requirements:** 35-R4, 35-R5.
- **Dependencies:** U1, U2, U3.
- **Files:** `tests/test_known_bugs.py` (new).
- **Approach:**
  1. Read each bug issue first. The issue is the authority on its bug; the code locations below are this plan's reading. List the open Bugs read-only — a testable Bug filed after 27.11.2026 gets a test too (35-R4).
  2. Write one test per bug, named with its number (KTD16) and marked `expectedFailure`. Run each once without the mark to see it fail on its assertion (`SKILL.md:102`).
  3. The module docstring lists the bugs without a test in this file:
     - #8: server behaviour, absorbed by #39;
     - #10: needs a chosen fix;
     - #21: documentation;
     - #12: its test is U6's (C2);
     - #45: its test is in U2.
  4. Change #61's body to its remaining scope (35-R5), unless that is already done.
- **Test scenarios:**
  - #2: `defang("=" * 9)` still contains `=====` (`:521-523`).
  - #3: a sibling sub-issue posted by the owner with `Source: ... (outside author)` reaches the context file with its text (`:475-477`, `:494-496`).
  - #4: a git-log subject sits before the BEGIN fence, undefanged (`:535-536`, `:557-560`).
  - #5: after one `Outage` on a mention lookup, further lookups still run (`:507-513`).
  - #6 (round): a relations issue whose search fails gets a fail count (`:1449-1451`).
  - #7 (round): a failed `addRelatesTo` still marks the issue checked and writes Next step (`:937-941`, `:1501-1502`).
  - #9: a comment POST that fails after the estimate-history write leaves an estimate row behind (`:1093-1096`).
  - #11: an umbrella with three recent failures is loaded again; `run_umbrellas` never asks `quarantined` (`:1184-1218`).
  - #13 (round, `--parallel 3`): three outside batches that each pass the per-batch check together exceed `DAILY_USD_OUTSIDE` (`:1521-1526`).
  - #14 (round, `--max 2`): outside full-mode issues over their share take the slots, and a closed issue is never handled (`:1415-1417`, `:1438-1439`).
- **Verification:** the suite is green, and its only expected failures are these bugs and #45. Each was seen failing on its assertion.
- **Estimate:** 130 min.

### U5. Framework-neutral prompts and indicative minutes

- **Goal:** every model prompt describes stages and names no framework's skills; the minutes are declared indicative.
- **Requirements:** 58-R1 to 58-R5a, 58-R6, 58-R8.
- **Dependencies:** U1.
- **Files:**
  - `skills/roadmap-issue-flow/scripts/issue-triage.py`: `rules()` `:600-603`, `RECORD` `:615-626`, `EFFORT_RULES` `:630-634`, `ESTIMATE_HEADER` `:836-840`;
  - `tests/test_prompts.py` (new).
- **Approach:**
  1. Edit only lines 600-603 of `rules()`; line 604 is U11's (C5).
  2. Add the 58-R3 rule to `RECORD`.
  3. Add the 58-R5a sentence to `EFFORT_RULES` and `ESTIMATE_HEADER`.
  4. Post the neutral option texts on #69 (58-R6) as a marker-bearing comment (`SKILL.md:44`), unless they are already there.
- **Test scenarios:**
  - Every `prompt_*` builder, called with a fake batch per mode (KTD17), contains no `\bce-[a-z]` token.
  - `prompt_full` contains the 58-R3 rule. `rules()` does not contain "lightweight".
  - `EFFORT_RULES`, `prompt_full` and `ESTIMATE_HEADER` contain the indicative-minutes statement.
  - Mutation: putting back `(ce-pov)` turns the first scenario red.
- **Verification:** red before, green after. The live dry run is in U19.
- **Estimate:** 35 min.

### U6. Related section merged per key

- **Goal:** the related section keeps earlier lines and reasons, in relations mode, in a full re-triage and after an interrupted run of either mode.
- **Requirements:** 12-R1 to 12-R7, 12-R9 (the `SKILL.md:53` parts), 12-R10; it provides 12-R3's hook for 39-R13.
- **Dependencies:** U1, U3.
- **Files:** `skills/roadmap-issue-flow/scripts/issue-triage.py`, `tests/test_triage_config.py`, `skills/roadmap-issue-flow/SKILL.md`.
- **Approach:**
  1. A pure merge over the section text (KTD4).
  2. The run context (KTD3) is created in `main()` and passed to `apply_full`, `apply_relations` and `apply_closed`.
  3. `link_related` (`:929-947`) saves the rendered lines of its picks to `pending_reasons` before the first `addRelatesTo`. A successful section or comment write clears them; a dry run saves nothing (12-R7).
  4. `apply_relations` loses the early return (`:1103-1104`) and merges whenever the result differs. Its dry run saves the merged section (12-R5), and it writes a ledger line on any change (12-R4).
  5. The no-candidates shortcut in `main()` (`:1452-1455`) is skipped for an issue with a pending entry: the merge runs without a model call, and the issue is marked checked after the write.
  6. `apply_full` reads the previous triage comment before its first render (`:1079`) and merges into it (12-R6). It applies the issue's `pending_reasons` through 12-R3 whether or not a previous comment exists. An interrupted first triage has no comment, and its saved reasons must still reach the new record (12-R7, "either mode").
  7. Stub `find_comment` in the existing dry `apply_full` test (`tests/test_triage_config.py:319-333`). Update `SKILL.md:53` per 12-R9.
- **Test scenarios** (each of #12's listed mutations turns one red):
  - A section with two reasoned lines and one bare line gains a pick: all three are kept word for word, and the pick is appended with its reason.
  - A key no longer linked with a complete list is dropped. With `related_complete` false, nothing is dropped.
  - A line whose key is outside the configured repositories, and an unreadable line, are both kept.
  - A replacement replaces a reasoned line. Without a replacement, the existing line wins.
  - A relations run that links nothing but finds a GitHub link missing from the section writes the section with a bare line. With nothing to change, there is no PATCH and no ledger line.
  - A dry relations run saves the merged section and writes nothing.
  - A full re-triage keeps the reasoned lines; a first triage is unchanged.
  - Round with an interrupted relations run: the links are made, then the section PATCH raises. The next round writes the saved reasons, also with no candidates left, and clears the entry. A dry run never saves an entry.
  - Round with an interrupted full run: the links are made, then the comment POST raises. The next round, again in full mode, writes the saved reasons into the new record, even when the model picks fewer links, and clears the entry.
- **Verification:** red before, green after; #12's mutation list holds. Dropping the pending-reasons step in `apply_full` turns the interrupted-full-run test red. The live dry runs are in U19.
- **Estimate:** 140 min.

### U7. Priority required, read and derived for umbrellas

- **Goal:** Priority is a required field that the script reads everywhere and derives for umbrellas.
- **Requirements:** 46-R10, 46-R11 (umbrellas), 46-R13.
- **Dependencies:** U3.
- **Files:**
  - `skills/roadmap-issue-flow/scripts/issue-triage.py`: `REQUIRED_FIELDS` `:47-48`, `FIELDS` `:322-325`, `project_fields` `:352-357`, `umbrella_plan` `:1147-1181`, `run_umbrellas` `:1184-1218`;
  - `tests/test_priority.py` (new);
  - `tests/test_triage_config.py` (`board()` `:31-38`);
  - `tests/harness.py`.
- **Approach:**
  1. Read the option names first (KTD8).
  2. `FIELDS` gains Priority, and summaries and issues carry it.
  3. `umbrella_plan` also returns the most urgent Priority among its counted open sub-issues, recursively like Estimate. When none has one, the umbrella keeps its own value.
  4. `run_umbrellas` writes a differing Priority together with its other writes, and puts it in the ledger and the report (C10).
- **Test scenarios:**
  - Discovery skips the project with a notice when Priority, or one of its options, is missing (extend `:150-153`).
  - Sub-issues P3 and P2 (open) and P1 (closed): the umbrella gets P2.
  - Nested umbrellas take the most urgent value of their subtree.
  - No sub-issue has a Priority: nothing is written.
  - Round: an issue that became an umbrella has its own P4 replaced by the derived P2, and the report line says so.
- **Verification:** green. Mutating "most urgent" to "least urgent" turns a test red.
- **Estimate:** 60 min.

### U8. Priority in full triage

- **Goal:** full triage sets or keeps Priority, with a record row that names the basis.
- **Requirements:** 46-R1, 46-R2, 46-R3, 46-R5, 46-R8 (clamp), 46-R9, 46-R11.
- **Dependencies:** U5, U6, U7.
- **Files:**
  - `skills/roadmap-issue-flow/scripts/issue-triage.py`: `FIELDS_FULL` `:685-692`, `prompt_full` `:653-658`, `RECORD`, `write_context` `:534-574`, `render_full` `:803-824`, `apply_full`, `validate` `:1136-1142`;
  - `tests/test_priority.py`, `tests/test_triage_rounds.py`.
- **Approach:**
  1. The schema gains priority, basis, trigger and reason. `validate` checks the enums.
  2. A priority block in `prompt_full` states 46-R2's bases. The owner is the project's owner, and the strategy files are the STRATEGY.md files present in the project's mirrors. Relayed comments do not count as the owner's words (C8).
  3. The context file states the current Priority and the fired triggers outside the fence. There are no triggers before U9.
  4. `decide_priority` (KTD5).
  5. `render_full` adds the Priority row, plus a change row when the value changed (C9).
  6. The final fields become Estimate, Priority, Next step (KTD7). Reject and a kept value write nothing.
- **Test scenarios:**
  - Empty Priority, model P2 with basis strategy: P2 is written before Next step, and the row names the basis.
  - P3 with no trigger, model P1: kept, and the row says so.
  - P3 with trigger T1 fired, model P1 naming T1: changed. The change row names T1, and the report shows "Priority P3->P1".
  - The model names a trigger that did not fire: kept.
  - An outside thread in Needs decision, including an outside idea moved there in this run, with model P1: P2 is written.
  - Next step Reject: no Priority write, and the existing value stays.
  - An invalid priority value: the validation error counts the issue as failed.
  - Round: U3's order test is changed first (red), then made green.
- **Verification:** green. Mutations: dropping the clamp, dropping the trigger check, and writing Priority after Next step each turn a test red.
- **Estimate:** 85 min.

### U9. Change detection and priority mode

- **Goal:** issues without a Priority get one at the usual pace; existing values are re-evaluated only when a named trigger fires.
- **Requirements:** 46-R4, 46-R4a, 46-R5, 46-R6, 46-R7, 46-R8 (daily limit), 46-R9, 46-R11.
- **Dependencies:** U8.
- **Files:**
  - `skills/roadmap-issue-flow/scripts/issue-triage.py`: `LIST_Q` `:327-333`, `load_state`, `main`, `MODES` `:1128-1133`, `handle_result`, a new `prompt_priority` and apply function, the duplicate-marking constant (KTD6);
  - `tests/test_priority.py`, `tests/harness.py`.
- **Approach:**
  1. Check A1 read-only before relying on `updatedAt`.
  2. Add the `priority` state (state table).
  3. Run detection before work selection, skipping it with `--only` (KTD6). Take at most 20 first-sight baselines per round (KTD18).
  4. Define the duplicate-marking text pattern as a module constant. The fingerprint excludes comments that match it, and U13 builds its comment from it.
  5. Add priority mode (KTD7), capped at 8 issues per round. Its context lines name the current value and the trigger ids. Its apply step writes the record row, the ledger, then Priority. Without a triage comment or a Decisions table, it writes the ledger line with the row text, the report line, then Priority.
  6. A successful full or priority evaluation clears the issue's due triggers and stores the fingerprint of the issue the model saw.
  7. In an outside thread, a title or body trigger waits until 24 h after the last re-evaluation (46-R8).
- **Test scenarios:**
  - Unit:
    - the fingerprint ignores the `triage`, `closed` and `estimates` comments and a comment matching the duplicate-marking constant;
    - the owner's words are the owner's login without a marker; a collaborator's comment is not, and neither is a relayed comment;
    - first sight is a baseline;
    - a STRATEGY.md commit or a change to the milestone set makes every open leaf of that project due, and only that project;
    - a title or body change, a milestone change, the newest step record or an owner comment makes only that issue due.
  - Round 1:
    - a cleared Priority is filled;
    - Next step Reject is never filled;
    - an EVƎ issue with a value and no trigger is untouched (46-R7);
    - 50 issues seen for the first time: 20 get a baseline, 30 wait for later rounds, and none triggers.
  - Round 2 after a STRATEGY.md commit:
    - every open leaf of that project is due;
    - a model that names the trigger changes the value; one that does not keeps it;
    - with 20 issues due and relations work pending, the round takes 8 priority issues and still handles relations work within `--max`.
  - Round 2 after only triage's own record write: no priority work.
  - An outside thread whose title changes twice within 24 h gets one re-evaluation.
  - Priority mode writes the record row, then the ledger, then Priority. A failed field write leaves the trigger due.
  - Priority mode on an issue without a triage comment, and on one whose record has no Decisions table: no comment write; the ledger line carries the row text, the report shows the change, then Priority is written.
  - A lost `state.json` gives new baselines, spread over rounds, and no burst of re-evaluations.
- **Verification:** green. Each of these mutations turns a test red:
  - a baseline that triggers;
  - triage's own writes counted as triggers;
  - a trigger kept after success;
  - dropping the per-round priority cap;
  - dropping the baseline cap;
  - dropping the no-record fallback, so that it raises.
- **Estimate:** 190 min.

### U10. Priority documents

- **Goal:** no document says that triage never touches Priority or that Priority is the owner's call, and one rule says who sets it.
- **Requirements:** 46-R12.
- **Dependencies:** U9.
- **Files:**
  - `skills/roadmap-issue-flow/SKILL.md`: `:53`, `:58`, `:75`, `:79`; re-check `:43`;
  - `skills/roadmap-issue-flow/references/flow.md` (`:16-19`);
  - `AGENTS.md` (`:47`);
  - `skills/roadmap-issue-flow/scripts/issue-triage.py` (docstring `:2-31`).
- **Approach:**
  - `SKILL.md:58` ("Prioritising ... is the OWNER's call. Propose, never set it on your own") becomes the new rule of 46-R12: "Priority (P1 now, P2 next, P3 later, P4 doubtful) is set and re-evaluated only by triage. Other agents never change it. The owner steers it through urgency in the issue text."
  - `:75` (Priority direction) says that triage now implements it, and drops "Until the triage implements that, agents still only propose priorities".
  - `:79` drops "change priorities" and keeps the go-ahead rule for merging, closing and releases.
  - `:53` describes priority mode and its triggers, and "Triage never touches Priority or milestone" becomes "Triage never touches milestones". The docstring does the same. It also drops "Priority ... never touched" and the outdated test-coverage remark (`:25`).
  - `AGENTS.md:47` ("Priority, milestones, merging, closing and releases are the owner's decisions") becomes: "Milestones, merging, closing and releases are the owner's decisions. Priority is set by triage, and the owner steers it through urgency in the issue text."
  - Re-check `SKILL.md:43` (C4).
- **Test expectation:** none — documentation, reviewed by ce-doc-review in U19.
- **Estimate:** 25 min.

### U11. Duplicate check: pairs, isolation, judge, observations

- **Goal:** a duplicate check that the script controls end to end. The script picks the pairs, isolates outside text, accepts only a validated verdict, never stops the run for lack of time, and logs every judgement.
- **Requirements:** 39-R1, R2, R3 (orientation), R4 (memory read), R5, R6, R7, R8, R9 (model, switch and observations, as amended), R10 (prompt line), R20 (definition).
- **Dependencies:** U5, U6, U8.
- **Files:** `skills/roadmap-issue-flow/scripts/issue-triage.py`, `tests/test_duplicates.py` (new), `tests/harness.py`.
- **Approach:**
  1. Constants and switch (KTD9, KTD12, KTD18): `JUDGE_MODEL`, `JUDGE_EFFORT`, `JUDGE_TIMEOUT_S`, the per-call cap, the switch (off until U18), and `MODEL_STATS`, which the harness redirects.
  2. Helpers:
     - outside text: association, or the Source line (`:68`, `:89`);
     - has an analysis (39-R20): the exact brainstorm marker by a trusted author, or Status Ready, In progress, Analyzed or Planned;
     - spec text (39-R5), from the mirror for outside issues;
     - a brief lookup of linked issues, shared with U16 (C13).
  3. Candidates keep their full body in memory. Context files and withholding stay unchanged (C13).
  4. Pairs (39-R6): candidates plus linked issues, filtered by 39-R2 and oriented by 39-R3 and R20.
     - A pair named in either issue's flag block is skipped (KTD10).
     - A pair is also skipped when an owner comment without a marker, on either issue, references the other issue and says "not a duplicate" (C7). It is then recorded as rejected.
     - The list is capped, and the record notes the cut.
  5. Judge (KTD9), built by `prompt_judge`. Outside pairs go one per call, and the trusted pairs of one issue go together. Before each call:
     - the worst case is cost-checked;
     - the run budget is checked. If too little time is left, the call is skipped and the issue is "not checked", without an `Outage`.

     A failure leaves the issue not checked (39-R8), and so does a judge outage, which also sets the run's outage flag and skips later judge calls. The wave guard in `main()` (`:1518`) reserves `JUDGE_TIMEOUT_S` while the switch is on.
  6. Each judge call that ran, except in a dry run, appends its observation line to `MODEL_STATS` (KTD9).
  7. `rules()` line 604 keeps "a duplicate of another open issue" only while the check is off.
- **Test scenarios:**
  - A closed candidate or a candidate from another repository is never a pair.
  - With two unanalysed issues, the lower number is the original. With exactly one analysed, that one is the original even when it is newer. Both analysed goes to the report-only path.
  - A pair named in either record's flag block is not judged. An already-linked issue is still a pair.
  - The owner's comment "not a duplicate of #N", without a marker, skips that pair without a call and records it as rejected. The same words in a marked or a collaborator's comment do not.
  - Other owner words about the pair reach that pair's call.
  - More pairs than the cap are cut, and the record says so.
  - An outside pair is judged alone. The call uses `JUDGE_MODEL` and `JUDGE_EFFORT`, no tools, no add-dir and `--restricted`, with the texts inline, fenced and defanged. The trusted pairs of one issue share one call.
  - A judge answer with an unknown id, a repeated id, or an overlong reason with links and mentions: the unknown id is ignored, the first answer wins, and the reason is neutralised and capped.
  - Canary: an injection in an outside body changes only that pair's verdict, and no trusted batch's context file contains it.
  - The worst case is checked before each call. Outside pairs are charged to the outside share, a failed call is charged too, and a skipped call never flags.
  - Run budget: with less than the judge window left, no judge call is made and no `Outage` is raised. The record says not checked, the issue's other writes happen, and the run goes on. While the switch is on, the wave guard stops a wave `JUDGE_TIMEOUT_S` earlier.
  - A judge `Outage` marks the issue not checked, sets the run's outage flag once, and skips the remaining judge calls.
  - Observations: each judge call appends one line with model, effort, cost, pair keys and verdicts. A dry run appends nothing.
  - Switch off: no pair call, and the prompt keeps the duplicate reason. Switch on: the reason is gone.
- **Verification:** green. Each of these mutations turns a test red:
  - dropping the older, open or same-repo filter;
  - dropping the analysed-is-original rule;
  - dropping the one-pair-per-outside-call rule;
  - dropping the prompt switch;
  - dropping the budget check before a judge call;
  - dropping the "not a duplicate" skip;
  - dropping the observation line.
- **Estimate:** 145 min.

### U12. Flags, links, records and chat line

- **Goal:** a confirmed duplicate reaches Reject with its original named in a script-built flag, linked and reported, and the owner's rejection holds.
- **Requirements:** 39-R3, R4, R10, R11, R12, R13, R14, R20.
- **Dependencies:** U11.
- **Files:**
  - `skills/roadmap-issue-flow/scripts/issue-triage.py`: `apply_full`, `render_full`, the flag-block functions, the record-edit path of KTD11, and the observation pass in `main`;
  - `tests/test_duplicates.py`, `tests/test_triage_rounds.py`.
- **Approach:**
  1. When the checked issue is flagged:
     - Next step becomes Reject, and the model's next step and reason become the first alternative;
     - Status follows `:1087-1088`;
     - the flag block follows the record layout;
     - a forced link with a script-built related line goes through 12-R3;
     - the chat line follows 39-R14.
  2. When another issue is flagged (newer candidate, 39-R20), it takes KTD11's path after the checked issue's writes. An issue without a record is left alone. U14 reuses this path.
  3. When both issues are analysed, the pair is only reported: a record line, the link and the chat line.
  4. Several originals follow 39-R11.
  5. Rejected pairs are carried over on re-triage. The observation pass follows KTD10, including the outcome line in `MODEL_STATS`.
- **Test scenarios:**
  - The main model did not pick the original, and the link is still planned.
  - An outside-text verdict on a trusted issue: the record and the related line are script-built only, and the reason and additions go to the chat line, stripped of markup.
  - A flagged outside issue gets the reason and additions in its own record.
  - The older of two unanalysed issues is checked: the newer candidate is flagged in its existing record, with the first alternative taken from its Next step row. A candidate without a record is untouched.
  - Exactly one issue analysed: the other is flagged whatever its age, with its additions listed. Both analysed: no Reject and no marking.
  - Several originals: the oldest analysed one wins, else the oldest; the others are listed.
  - Rejection, with `state.json` empty: the record names the pair, and the flagged issue is open with Next step Brainstorm. Neither direction is flagged again.
  - Reset: an issue in Backlog with an empty Next step and a non-rejected named pair is checked again. A rejected pair is carried over, marked rejected.
  - The owner takes a marked issue out of Reject. The block marks the pair rejected, the Undo reminder is sent once, and one outcome line is logged.
  - A flagged issue gets no Priority write (46-R9).
  - A dry run makes no writes, and the previews include the flag block and the candidate's edited record.
- **Verification:** green, and every mutation in #39's success criteria list turns a test red.
- **Estimate:** 135 min.

### U13. Duplicate marking comment

- **Goal:** GitHub's "Duplicate of #N" marking, behind its own switch.
- **Requirements:** 39-R15 (39-R16 decides the switch, in U18).
- **Dependencies:** U9 (the marking constant), U12.
- **Files:** `skills/roadmap-issue-flow/scripts/issue-triage.py`, `tests/test_duplicates.py`.
- **Approach:**
  - The comment is built from U9's marking constant and the validated key only.
  - It is posted for a flagged pair, never a report-only one. Before posting, the script scans the trusted comments for the same marking, with or without the marker.
  - The POST is not retried.
  - It comes after the record and before the ledger and Next step.
  - #46's detection counts it as triage's own write (KTD6). U9's fingerprint test already covers this through the shared constant.
- **Test scenarios:**
  - Switch off: no comment.
  - Switch on: one comment, whose text comes from the key.
  - A second run or a re-triage: no new comment.
  - An outside-text verdict on a trusted issue: the marking is posted.
  - The comment never contains model text.
  - A failed POST is not retried, and Next step is not written.
  - Round: after a marking is posted, the next round finds no priority trigger on either issue.
- **Verification:** green, and dropping the once-per-pair scan turns a test red.
- **Estimate:** 25 min.

### U14. Duplicate backfill and duplicate-only run

- **Goal:** issues triaged before the check get it once, a few per round, and the closing triage can run it for one issue.
- **Requirements:** 39-R8, R18, R19, R20.
- **Dependencies:** U12.
- **Files:**
  - `skills/roadmap-issue-flow/scripts/issue-triage.py`: `main`, state, `--mode` choices `:1335`, `apply_full` (the `dup_checked` mark);
  - `tests/test_duplicates.py`, `tests/test_triage_rounds.py`.
- **Approach:**
  - While the check is on, the due issues are open triaged leaves without `dup_checked`.
  - The backfill runs after the model batches, at most 3 per run, within the cost caps and the run budget (KTD9's check before each judge call). It refreshes the mirrors when it has work.
  - It uses U12's paths, with the first alternative taken from the record.
  - The mark is set only when the check completes (C16). Full mode sets the same mark when its check completes, so the backfill never re-checks an issue that full triage just checked.
  - `--only repo#N --mode duplicates` runs the check for one issue regardless of the mark (C11). With the check off, it gives a notice.
- **Test scenarios:**
  - Five issues due: three are checked after the other work, and two stay due.
  - A failed judge leaves the issue due and its record untouched.
  - Near the daily cap, the check is skipped and the issue stays due.
  - Round: a new issue triaged in full mode with a completed check gets `dup_checked`, and the next round's backfill does not pick it. When the check was skipped or failed, the backfill picks it.
  - `--mode duplicates` on an analysed issue flags the unanalysed other with this issue as its original. Two analysed issues are only reported.
  - Switch off: no backfill.
- **Verification:** green. Dropping the full-mode mark turns the round test red.
- **Estimate:** 40 min.

### U15. Short-term-set search and recall tool

Built right after U5 (KTD1). Its commit is #8's own commit (Execution profile).

- **Goal:** a candidate search with several short term sets, switchable by search version, and a tool that measures its recall.
- **Requirements:** 39-R17, 39-R22 (the tool).
- **Dependencies:** U3.
- **Files:**
  - `skills/roadmap-issue-flow/scripts/issue-triage.py`: `query_text` `:443-446`, the search loop in `find_candidates` `:481-493`, `SEARCH_VERSION`;
  - `tools/search-recall.py` (new);
  - `tests/test_search.py` (new).
- **Approach:** the builder follows KTD13. Version 1 keeps today's two queries. The tool follows KTD15: it reads a reference list of pairs, runs both builders through `hybrid_search` at today's pace, and prints one table.
- **Test scenarios:**
  - A long title and body give 2 or 3 sets per repository, each with 3 to 5 terms.
  - No query contains `:`, `/`, OR, AND, NOT, code spans or URLs.
  - Title terms come first, and duplicates are removed.
  - A short title-only issue gives one set.
  - Version 1 gives today's queries unchanged.
  - After a failed search, searching still stops for the rest of the run.
- **Verification:** green. The tool prints a table for two sample pairs.
- **Estimate:** 75 min.

### U16. One-time relations re-check with recovered reasons

- **Goal:** after a search change, every open triaged issue is checked once more for links. Its bare link lines regain reasons where the model sees a connection.
- **Requirements:** 39-R23 (amended), 12-R8, 12-R9 (`SKILL.md:92`), 12-R10, 12-R11.
- **Dependencies:** U6, U11, U14, U15.
- **Files:**
  - `skills/roadmap-issue-flow/scripts/issue-triage.py`: `load_state`, `main`, `prompt_relations` `:661-665`, `FIELDS_RELATIONS` `:693`, `write_context`, `apply_relations`;
  - `tests/test_triage_config.py`, `tests/test_duplicates.py`;
  - `skills/roadmap-issue-flow/SKILL.md`.
- **Approach:**
  - The version check follows KTD14.
  - An in-run memo of `find_candidates` per key lets relations work and the backfill share searches.
  - 12-R11's pass works as written:
    - bare keys, capped at 10;
    - U11's lookup, withholding text by association or Source line;
    - a separate list inside the fence, and one prompt rule;
    - a `reasons` field, validated to listed keys only, first entry wins;
    - replacement of bare lines only, through 12-R3;
    - the mark set on success.
- **Test scenarios:**
  - A state without a version, with `SEARCH_VERSION` 2: cleared once, and the second run clears nothing. A fresh state: nothing to clear. Version 1: nothing cleared.
  - In the pass, an issue with bare lines and no candidates gets a model call. Outside the pass, nothing is asked.
  - A reason for an unlisted key is ignored. A reasoned line or the 39-R13 line is never replaced.
  - A linked issue with the outside Source line has its text withheld.
  - Reasons never add or remove links.
  - A failed call writes nothing and leaves the mark unset.
  - The dry run shows the reasons in place.
- **Verification:** green. #12's R11 mutations and #39's "clear on every run" mutation each turn a test red.
- **Estimate:** 60 min (#12: 40, #39: 20).

### U17. Duplicate-check documents

- **Goal:** the documents describe the duplicate check, its observations and its re-checks.
- **Requirements:** 39-R21 (except the measured results, which U18 adds), 39-R24, 12-R9 (#39's R21 part), and "Changes to the origin documents".
- **Dependencies:** U12, U13, U14, U15, U16.
- **Files:**
  - `skills/roadmap-issue-flow/SKILL.md`: the triage paragraph `:53`, the Statuses section `:29-36`, the candidates pitfall `:92`;
  - `skills/roadmap-issue-flow/references/flow.md`: step 3 `:16-19`, step 4 `:25-29`;
  - `skills/roadmap-issue-flow/scripts/issue-triage.py` (docstring);
  - `docs/brainstorms/39-explicit-duplicate-flag.md`.
- **Approach:**
  - Describe the check, its judge and the observations it logs, the backfill, the hook for #70's closing triage, and the relations re-check with 12-R11.
  - Give `SKILL.md:92` the pair-isolation and 39-R12 rules.
  - Add the 39-R24 rule to step 4 of `flow.md`.
  - Write the #39 amendments into its document: 39-R9 by the owner's decision (with the link), 39-R22's reference, the 12-R11 changes, and the two success criteria.
- **Test expectation:** none — documents, reviewed by ce-doc-review in U19.
- **Estimate:** 35 min.

### U18. Measurements, calibration and switch decisions

- **Goal:** the judge is switched on by the owner's decision after a short live calibration. The marking and the new search are switched on only on measured evidence.
- **Requirements:** 39-R9 (as amended), R16, R21 (results), R22, R23 (enabling); #8's Estimate item of #39's key decisions.
- **Dependencies:** U11, U13, U14, U15. The 39-R22 part starts right after U15 (KTD1).
- **Files:**
  - `skills/roadmap-issue-flow/scripts/issue-triage.py` (constants);
  - `skills/roadmap-issue-flow/references/model-selection.md`;
  - `skills/roadmap-issue-flow/SKILL.md` (`:98`).
- **Approach:**
  1. **39-R22** (started right after U15):
     - build the reference as amended: known duplicate and partial-overlap pairs found on GitHub (issues closed as duplicates, triage records naming a duplicate), a sample of existing relates-to pairs, and #8's three cases from #8's body;
     - run the tool; if the new builder trails today's search, tune it at most twice;
     - post the table on #39 and put the result into `SKILL.md:98`;
     - set `SEARCH_VERSION` 2 only if recall is at least today's. That flip is its own commit and #8's second own commit.
  2. **Judge (39-R9, owner's decision of 01.12.2026):**
     - tell the owner the expected subscription load of opus high first (`model-selection.md:107-108`); this informs and does not wait;
     - with the switch on in the worktree, run `--dry-run --only repo#N --mode duplicates` on three known pairs. One of them is an outside pair with a canary injection, which checks the no-tool isolation (`SKILL.md:90`);
     - set the per-call cap to twice the largest measured cost, at least 0.10 USD (KTD18), and switch the check on in its own commit;
     - record the judge's model, effort, cap, the observation logging and the link to the owner's decision in `model-selection.md`. The general procedure stays as it is (Scope).
  3. **39-R16:**
     - follow its procedure (cron pause, throwaway pair, resume);
     - close the throwaway issues only with the owner's go-ahead in the session;
     - record the result on #39 and set the marking switch per 39-R16's conditions.
  4. **#8:** check that #8 shows Estimate 5 and the "absorbed into #39" row with its ledger line, and add them if missing (`SKILL.md:202-209`).
- **Test expectation:** U11-U16's tests already run with the switches on, so they cover the flips. Re-run the whole suite after each flip.
- **Estimate:** 70 min.

### U19. Bundle verification, gates, PR and deploy

- **Goal:** ship the bundle.
- **Requirements:** every origin success criterion that needs a live run, plus the Definition of Done.
- **Dependencies:** all.
- **Approach:**
  1. **Live dry runs** from the worktree (`--dry-run --only`):
     - #58: 2-3 issues, including one with Next step Decide;
     - #12: a relations run, a full re-triage, and the R23 pass on #12;
     - #46: fills on 2-3 issues, an issue where the owner wrote "urgent" if one exists, and an issue without a triage record in priority mode;
     - #39: a confirmed duplicate in full triage, the backfill on a few issues, one outside pair, and the relations re-check.
  2. File the follow-up issues listed in Scope Boundaries.
  3. **Gates:**
     - ce-simplify-code, then ce-code-review (correctness, reliability, security, adversarial), as report-only subagents (`SKILL.md:55`);
     - ce-doc-review on the changed documents;
     - a summary to the owner;
     - fixes per `SKILL.md:76`, and a second pass.
  4. The PR description names:
     - the members;
     - the 39-R22 table and the 39-R16 result;
     - the judge's calibration costs and the owner's decision link;
     - the switch states;
     - the six `Closes` lines.

     CI must be green (`gh pr checks`).
  5. Each member gets its final Estimate, with an estimate-history row and a ledger line (`flow.md:68`).
  6. After the owner merges: `tools/deploy.sh` on the main checkout, one `--dry-run --max 1`, and a watch on the first rounds. The watch also checks that `model-stats.jsonl` gains judge lines.
- **Test expectation:** none new; all suites run.
- **Estimate:** shared, split across the members under Estimates.

---

## Verification Contract

| Check | How | When |
|---|---|---|
| Lint | `ruff check .` | each unit; CI |
| Compile | `python3 -m py_compile skills/*/scripts/*.py tools/*.py` | each unit; CI |
| Deploy script syntax | `bash -n tools/deploy.sh` | CI |
| Tests | `python3 -m unittest discover -s tests -v` | each unit; CI (`.github/workflows/ci.yml:19-23`) |
| Failing first | each new test seen red before its code; each expected failure run once without the mark (`SKILL.md:102`) | each unit |
| Mutation | each new guard mutated once from content saved in Python, restored in `finally` (`SKILL.md:101`) | units listing mutations |
| Live dry runs | `--dry-run --only` from the worktree (previews, context and log only) | U18, U19 |
| After deploy | one `--dry-run --max 1`; first cron reports show no skipped project; judge observations appear | after the merge |

---

## Definition of Done

- Every unit's verification is met, and every origin success criterion is met, as amended. Post-deploy criteria have a named check on the issue: the first real STRATEGY.md change, and an owner "urgent" if none exists yet.
- CI is green on the PR, and the only expected failures are the open known bugs.
- The PR states the switches:
  - the duplicate check is on with opus high, by the owner's decision;
  - the marking and `SEARCH_VERSION` stand as U18's measurements decided.
- The documents are updated and doc-reviewed, including `AGENTS.md:47`, and the follow-up issues are filed.
- The diff holds no abandoned attempts, debug output or unused helpers.
- Final Estimates are posted with history rows.
- The owner merged with a merge commit. The agent deployed with `tools/deploy.sh`, and the post-deploy dry run shows no skipped project.

---

## Estimates

Minutes still to spend from this plan to Done, agent and owner time. They cover implementation with failing-first tests, measurements, live dry runs, and the shares of gates, PR and CI and the deploy check. Not counted: spent brainstorm work, this plan, and calendar time such as paced searches, cron rounds and waiting for the owner (`EFFORT_RULES`, `issue-triage.py:634`).

Derivation per member: brainstorm total − brainstorm work already spent − plan = remaining. Then each unit is compared with the brainstorm's part for it.

| Member | Brainstorm | Spent before the plan | Plan | Remaining | This plan | Difference |
|---|---|---|---|---|---|---|
| #35 | 600 | 0 | 20 | 580 | 450 | −130 |
| #58 | 110 | 30 | 5 | 75 | 55 | −20 |
| #12 | 260 | 30 | 10 | 220 | 225 | +5 |
| #46 | 420 | 0 | 15 | 405 | 430 | +25 |
| #39 with #8 | 755 | 50 | 30 | 675 | 655 | −20 |
| Bundle | 2145 | 110 | 80 | 1955 | 1815 | −140 |

Shared (U19) shares inside "This plan": #35 40, #58 20, #12 45, #46 70, #39 110 = 285.

**#35** (600). The brainstorm gives no breakdown, and its 600 was set after its review and gate, so nothing in it was spent before the plan. The plan's share is taken as 20, for four units. The split below is this plan's reading of the brainstorm's scope list, not the brainstorm's own numbers.

| Unit | Brainstorm part (reading) | Plan | Diff | Reason |
|---|---|---|---|---|
| U1 | 80 | 70 | −10 | #80 carries the known drift, so step 1 only checks live == repo |
| U2 | 60 | 50 | −10 | three small stand-ins and one repository fixture shared by the scenarios |
| U3 | 180 | 160 | −20 | one in-memory fake that later units extend, instead of answers recorded per scenario (KTD2). Still the largest unit: six query shapes, the mutations, the two `--paginate --jq` outputs, REST search and `item-edit` |
| U4 | 170 | 130 | −40 | 10 bug tests, not 12: #12's is U6's (C2) and #45's is in U2. The round bugs reuse U3's runner |
| U19 share | 90 | 40 | −50 | one gate pass and one PR for the bundle; tests need no live dry run |

**#58** (110): spent 30 (answers, body, review, gate), plan 5, remaining 75.

| Unit | Brainstorm part | Plan | Diff | Reason |
|---|---|---|---|---|
| U5 | 40 (implementation 15, test 20, #69 texts 5) | 35 | −5 | U1's loader and fake batches serve the test |
| U19 share | 35 (gates 15, PR and dry run 20) | 20 | −15 | one gate pass and one PR for the bundle; the diff is a few lines |

**#12** (260): spent 30 (finishing the brainstorm), plan 10, remaining 220.

| Unit | Brainstorm part | Plan | Diff | Reason |
|---|---|---|---|---|
| U6 | 135 (merge 25, wiring 15, carry-over 20, saved reasons 35, tests 35, docs 5) | 140 | +5 | +10 the run context (KTD3); −10 U3's harness replaces hand-built fakes for the interrupted runs; +5 the interrupted-full-run test (finding 2) |
| U16 (#12) | 45 (R11 25, tests 15, docs 5) | 40 | −5 | the linked-issue lookup is U11's helper (C13) |
| U19 share | 40 (gates 20, PR and dry runs 20) | 45 | +5 | its share of the deploy watch and the final Estimate rows, which the brainstorm did not price |

**#46** (420). The brainstorm gives no breakdown and was set after both reviews, so nothing in it was spent before the plan. The plan's share is taken as 15. The split below is this plan's reading of the brainstorm's scope list. The brainstorm already assumed no #35 harness, so "no harness to build" is no reduction here.

| Unit | Brainstorm part (reading) | Plan | Diff | Reason |
|---|---|---|---|---|
| U7 (R10, R13) | 55 | 60 | +5 | KTD8's read-only board check |
| U8 (R1-R3, R5, R8 clamp, R9, R11) | 80 | 85 | +5 | round tests on the harness (C3) |
| U9 (R4, R4a, R6, R7, R8 daily) | 165 | 190 | +25 | +10 the no-record fallback (finding 5); +10 baselines spread over rounds (finding 15); +5 the per-round priority cap (finding 14). The KTD6 REST fetch and the A1 check are mechanisms of R4a, inside the brainstorm's line |
| U10 (R12) | 15 | 25 | +10 | `AGENTS.md:47` (finding 1), the new rule (finding 8), and the carried `SKILL.md` lines |
| U19 share | 90 | 70 | −20 | one gate pass and one PR for the bundle |

**#39 with #8** (755): spent 50 (answers, reviews, #8's takeover, gate), plan 30, remaining 675. The brainstorm's lines are mapped to units below. Its 105 for tests is spread over U11 35, U12 35, U14 10, U15 15 and U16 10, and R22's 40 is split into the tool (U15) 20 and the reference and table (U18) 20. Some work the earlier draft of this plan added was already priced in the brainstorm, so it is not counted again: the newer-candidate path (Flag 45), the Undo reminder (Flag 45), the rejected-pair memory (Check 70) and the first alternative from the record (Backfill 40). The record-edit path of KTD11 moves 20 of the backfill's 40 into U12, which builds it for U14.

| Unit | Brainstorm part | Plan | Diff | Reason |
|---|---|---|---|---|
| U11 | 115 (check 70, R20 definition 10, tests 35) | 145 | +30 | +10 the run-budget rule for judge calls (finding 4); +10 observation logging (owner's decision); +5 the "not a duplicate" check (finding 16); +5 the shared lookup that raises on an outage (C13) |
| U12 | 120 (flag 45, R20 20, tests 35, record-edit path 20 from the backfill) | 135 | +15 | the observation pass that writes the rejection into the block, and its outcome line (KTD10); the brainstorm priced reading the rejection, not writing it |
| U13 | 25 (implementation 10, verification 15) | 25 | ±0 | the marking constant moves to U9 at no cost (finding 10) |
| U14 | 35 (backfill 40 − 20 moved, R19 5, tests 10) | 40 | +5 | full mode sets `dup_checked`, with its round test (finding 3) |
| U15 | 75 (R17 40, R22 tool 20, tests 15) | 75 | ±0 | built earlier (finding 13), same work |
| U16 (#39) | 25 (R23 15, tests 10) | 20 | −5 | the pass's tests are #12's; #39's part tests only the once-per-version clearing |
| U17 | 30 (R21 20, R24 10) | 35 | +5 | writing the owner's decision and the reference change into #39's document |
| U18 | 150 (R9 120, R16 10, R22 reference 20) | 70 | −80 | owner's decision: R9's procedure (120) is replaced by a calibration of about 20 (quota notice, three dry-run pairs with a canary, cap, record). +5 the reference without R9's sample; +10 up to two tuning rounds; +5 the #8 check |
| U19 share | 100 (gates 65, PR, CI and dry runs 35) | 110 | +10 | +10 deploy watch, +5 the outside-Bugs follow-up issue, −5 one PR for the bundle |

The owner's decision also moves money, not minutes: the opus judge costs more per call within the daily cap. That is accepted spend, not work.

---

## Open Questions

### Questions for the owner

None. Every conflict between the documents is settled by evidence (C1-C16), and the owner's decision of 01.12.2026 settles the PR cut and the judge.

### Merge gates (waits, not questions)

- 39-R16's recorded result, with the owner's in-session go-ahead to close the two throwaway issues (`SKILL.md:79`).
- 39-R22's table; the paced searches take calendar time and start right after U15.
- The owner reads the gate summary before fixes (`SKILL.md:55`).

### Deferred to implementation

- Helper names, the stop-word list and the wording of the flag-block lines.
- Whether comment edits bump an issue's `updatedAt` (A1, KTD6 fallback).
- The Priority option names (KTD8).
- The list of open Bugs at the time of U4.
- Whether #61's body, #69's texts, #8's Estimate row and the follow-up issues already exist.
- The judge's per-call cap after calibration (KTD18, U18).
