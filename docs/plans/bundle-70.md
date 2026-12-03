# Plan: bundle codesigliere#70

Document metadata

- title: Plan: bundle codesigliere#70 - owner's questions as a flag, park/resume and the Telegram questioner
- type: feat
- date: 2026-12-03
- origin: `docs/brainstorms/70-owner-questions-bundle.md` (one requirements document for the whole bundle; second-round answers N1-N23 worked in at 7596864)
- artifact_contract: ce-unified-plan/v1
- product_contract_source: legacy-requirements
- execution: code
- owner's decisions: first round and follow-up of 03.12.2026 (relayed on #70: [answers](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7385053912), [follow-up](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7385546161)); second round N1-N23 of 03.12.2026 ([relayed](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7386134007)): all A, except N5 = B. N23A is an explicit exception to "one bundle = one branch = one PR": one plan, two PRs. Plan questions P1-P16 of 03.12.2026 ([relayed](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7390716041)): 1A 2A 3B 4A 5A 6B 7B 8A 9A 10A 11A 12B 13A 14A 15A 16B; worked into this plan (session plan A) at the analysis commit a3ee5c3; P16B: a headless `claude -p` redraft is `docs/plans/bundle-70-b.md`, compared outside the repository.
- Code base: branch `bundle/70` at 7596864 = main 2dba289 plus the requirements document. Every `file:line` below was read there. `issue-triage.py` means `skills/roadmap-issue-flow/scripts/issue-triage.py`; `SKILL.md`, `flow.md`, `owner-questions-telegram.md` and `plan-and-build.md` are under `skills/roadmap-issue-flow/`.
- document-reviewed: 03.12.2026 (ce-doc-review, report only: coherence, feasibility, adversarial, security-lens; 8 P1, 15 P2, 5 P3 counted per reviewer; mechanical and technical fixes applied, owner-level points asked in `questions-3.md` and answered as P1-P16)
- Live facts read on 03.12.2026 (read-only GraphQL): issue field `Question` exists (single select, id `IFSS_kgDOAwdjZQ`, option `Waiting` id `IFSSO_kgDOBU3JVQ`), is readable in codesigliere, ev3-c and ev3-cockpit, and is a field of projects #3 and #4. Setting it creates an `IssueFieldAddedEvent` (`createdAt`, `actor`) on the timeline; it is cleared with `deleteIssueFieldValue(input:{issueId, fieldId})`. Both projects still have Status Backlog/Needs decision/Reject proposed/Ready/In progress/Done and Next step Ideate/Brainstorm/Decide/Debug/Reject/Done.

---

## Goal Capsule

- **Objective:** a decision only the owner can make reaches him once, on his phone, wherever the issue stands, and the step that asked resumes after his answer.
- **Means:** Status shows only the phase and the issue field `Question = Waiting` marks waiting for the owner (69-R1, 69-R2); one plan, two PRs (N23A).
  - **PR1, status model** (#69, #66, #65, #75, #100 and the migration): branch `bundle/70`, which also carries the requirements document and this plan. Closes #69, #66, #65, #75, #100.
  - **PR2, questioner** (#111 incl. absorbed #73, #112, #113, #114): its own branch from main after PR1 is merged and the migration is done (P9A). Closes #111, #112, #113, #114, #73; #70 is the umbrella and stays open until its final check (SKILL.md:47).
  - Why PR2 is separate (owner's decision N23A): the migration runs right after PR1, and the questioner builds on the deployed model and the shared contract module. PR2 is safe after PR1 alone: PR1 never sends a Telegram message, and every PR1 flag waits on GitHub until PR2 asks it.
- **Authority:** product behaviour comes from the requirements document. Mechanism comes from this plan's KTDs. Process comes from `AGENTS.md` and `SKILL.md`, which override the plan where they speak, except for the PR layout (N23A).
- **Execution profile:**
  - each unit's tests are seen failing before its code (`AGENTS.md:48`);
  - at least one commit per member issue, with unit, R-IDs and `Refs #N`;
  - gates per PR: ce-simplify-code, then ce-code-review, then green CI (`SKILL.md:77`, `plan-and-build.md` "Gates on the bundle");
  - the owner merges; deploy only with `tools/deploy.sh` on the main checkout after the merge; live copies are never edited (`AGENTS.md:29-36`);
  - the migration (U10) runs only with the owner's consent given in the session (69-R9, 19A).
- **Stop conditions** (stop and ask the owner instead of working around):
  - the Hermes gateway plugin API cannot take its own callback prefixes, reactions or replies as `owner-questions-telegram.md:121-138` states (U16 spike);
  - a project option change through `updateProjectV2Field` changes an option id or empties an item's value in the snapshot diff (U10);
  - any test shows that a flag write changes Status or Next step (69-R2);
  - evidence that an owner decision settled in the requirements cannot work.
- **Who finishes and ships:** implementation subagents build the units (orchestrator of `plan-and-build.md`); the Hermes session runs gates, PRs, deploys, the migration and the phone test; the owner merges, consents to the migration, enables the gateway plugin (`plugins.enabled` in `~/.hermes/config.yaml`; user plugins are opt-in) and runs `hermes gateway restart`.

---

## Product Contract

### Summary

PR1 replaces the Needs decision and Reject proposed columns by the issue field `Question`, renames Ready/In progress to Analyzed/Planned, removes Next step Decide and adds Triage, and gives every step one park/resume contract in a shared module. Reject and outside ideas become script-built `## Decision` blocks plus the flag. Triage trusts relayed answers of the owner's account with the script-built skeleton. A one-time migration moves the live boards.

PR2 adds the questioner: a no-agent cron script that selects waiting issues one series at a time, has sonnet word each question just before sending, sends it with buttons, keeps one living daily summary, and records answers as one relayed comment per series; and a Hermes gateway plugin that takes buttons, 👍, replies and free text. After the last answer the flag is cleared and the step resumes on its own (by hand today, the dispatcher #110 later).

### Problem Frame

The origin's Problem frame holds. For the code: the two removed Status options and Decide run through `issue-triage.py` at :62-67 (constants, umbrella rank, open steps), :79-80 (required options), :92 (`NEEDS_HUMAN_STEPS`), :832 (Decide rule in the prompt), :1191 (`OUTSIDE_IDEA_NOTE`), :1470 (good-first-issue guard), :1499-1500 (`question` contradiction), :1642-1645 (`left_reject`), :2134-2137 (duplicate flag moves Backlog -> Reject proposed), :2175 (`unflag_status`), :2204 (`dup_pending` check of Reject proposed), :2360-2365 (outside idea and Reject Status in `apply_full`) and :2979-2980 (umbrella rank). Tests name them in `tests/harness.py:109-110`, `test_triage_config.py`, `test_duplicates.py`, `test_priority.py`, `test_prompts.py`, `test_triage_rounds.py`; README.md:46-48 lists them as required. Nothing of the questioner exists.

### Requirements

The origin document owns the requirement text. The tables map each requirement to its units.

**#69 Status model** (PR1)

| ID | Gist | Units |
|---|---|---|
| 69-R1 | Status = phase only; Ready -> Analyzed, In progress -> Planned (ids kept); Needs decision, Reject proposed removed | U3, U8, U10 |
| 69-R2 | flag = issue field `Question`/`Waiting`; set/clear never changes Status or Next step | U2 |
| 69-R3 | field looked up per repository; missing -> that repository parks nothing, chat line (N7A) | U2 |
| 69-R4 | Next step without Decide, with Triage; pure decisions -> Brainstorm (N3A, N4A) | U3, U4, U9 |
| 69-R5 | Reject = Next step Reject + script-built `## Decision` + flag; hand-clear = declined (N14A); no repeat (N16A); duplicate memory from the owner's decline (N15A) | U4, U5 |
| 69-R6 | outside idea = Backlog + flag + Next step Triage + script-built `## Decision`; no repeat (N16A) | U4 |
| 69-R7 | umbrella rank Backlog < Analyzed < Planned < Done; umbrella flag cleared and reported (N8A) | U3 |
| 69-R8 | flag excludes good first issue; `question` contradiction removed (N6A); record shows the flag | U3, U4 |
| 69-R9 | migration with consent, ordered (N1A, N2A, N13A) | U8, U10 |
| 69-R10 | SKILL.md, flow.md, README, `owner-questions-telegram.md`, docstring without the old names | U9 |

**#66 Park and resume** (PR1)

| ID | Gist | Units |
|---|---|---|
| 66-R1 | one park contract: step record with `## Decision`, flag, Status and Next step unchanged | U1, U9 |
| 66-R2 | machine-checkable `## Decision`; validated before the flag is set | U1 |
| 66-R3 | saved state = the step record on the issue | U1, U9 |
| 66-R4 | answered = all answers relayed, or the owner's own comment, or flag cleared by hand | U1, U4, U12, U15 |
| 66-R5 | resumption = unflagged issue with a Next step is ordinary queue work | U3, U9 |
| 66-R6 | brainstorm rules, the resumed brainstorm works the answers in | U9 |
| 66-R7 | step agents skip flagged issues and umbrellas, re-check "no sub-issues" | U1, U9, U12 |
| 66-R8 | shared functions in one module imported by triage and the questioner | U1, U7 |

**#65, #75, #100** (PR1)

| ID | Gist | Units |
|---|---|---|
| 65-R1 | owner questions start in Backlog, Next step Brainstorm, never created flagged | U3 (prompt), U9 |
| 65-R2 | `question`-label part dropped | U3, U9 |
| 75-R1 | hard-rule exception: the questioner closes a Reject confirmed over Telegram | U9 (rule text); code U15 (PR2) |
| 100-R1 | relayed + owner's account (+ skeleton, N19A) = the owner's decision; else untrusted or "unverified form" | U6 |
| 100-R2 | relayed comments still no urgency words | U6 |

**#111 Questioner core, #73 absorbed** (PR2)

| ID | Gist | Units |
|---|---|---|
| 111-R1 | waiting = open leaf, flag, unanswered `## Decision`; unparsable counted in output and daily summary (N20A) | U12, U14 |
| 111-R2 | no-agent cron script, shared state under lock with the plugin | U11, U17 |
| 111-R3 | sent once; re-ask; fingerprint change supersedes; Later; living summary | U14 |
| 111-R4 | one series at a time; order started bundles, Priority, longest waiting (timeline event, own fallback, N9A); wording just in time | U12, U14 |
| 111-R5 | GitHub is the source for counts and selection | U12 |
| 111-R6 | review findings = ordinary series; #73 closed by PR2 (N10A) | U12, U18, U19 |

**#112 Wording, #113 plugin, #114 recording** (PR2)

| ID | Gist | Units |
|---|---|---|
| 112-R1 | settled message form; letters checked; ⭐ from the parsed letter (N17A) | U13, U14 |
| 112-R2 | Reject and outside questions script-built; outside text only as escaped title | U13 |
| 112-R3 | trusted sources only; script-built links; escaping | U13 |
| 113-R1 | gateway plugin: callbacks, 👍 (parsed letter), replies, haiku sorting into the settled categories (N5B: sorting only); explain more | U15 (`--explain`), U16 |
| 113-R2 | allow-list only (answers and new issues) | U16, U20 |
| 113-R3 | free text sorted "new issue" filed by the questioner's background process: allow-list re-check, configured repository, neutralised text, Product + Backlog, cap (P7B) | U16, U20 |
| 114-R1 | one relayed comment per series with skeleton; free text counts for every question kind (P3B), no echo (P6B); free text translated by a separate sonnet medium call (N5B, P11A), no original (N11A), project language per repository (N12A), neutralised (N18A); buttons/👍 without a model | U15 |
| 114-R2 | allow-listed answers are the owner's decision | U15, U16 |
| 114-R3 | flag cleared after the last answer; the questioner stops | U15 |
| 114-R4 | owner's GitHub comment or hand-clear ends the series and withdraws Telegram messages | U15 |
| 114-R5 | Reject confirmed (button, 👍 or free text, P3B) -> relayed answer first, then closed as not planned with a link; declined -> Next step Triage, flag cleared | U15 |

### Key Decisions

The origin's Key decisions hold, with the second round (N1-N23) and the plan round (P1-P16) as recorded there. The plan adds no product decision; where it needed one it asks (Open Questions).

### Scope Boundaries

The origin's Scope boundaries hold: no dispatcher (#110), no voice (#90), no several solvers, no model choice of demanding steps (#101), no planner column (#67), no framework-neutral stage contracts (#50).

#### Deferred to Follow-Up Work

- Wiring the questioner's closing triage `--only repo#N --mode duplicates` hook (SKILL.md:53 "not built yet") beyond what the resumed step runs by hand: the resumed step runs it today; the dispatcher (#110) automates it.
- Several solvers per project and conflicting answers: separate issue (114-R2).

### Success Criteria

The origin's Success criteria, checked as:

- PR1: snapshot diff after U10 shows no Needs decision, Reject proposed, Ready, In progress or Decide option, and no item lost a Status value; ev3-cockpit#43/#59 Backlog without the flag; #51 Backlog + Reject + flag; the Decide issues on Next step Triage.
- PR2: phone test in U19: one parked test issue -> one question within 15 minutes, exactly once; 👍, a button, a reply and free text each record a relayed answer; after the last one the flag is gone. A Reject confirmed by free text on a throwaway issue closes it as not planned with a link (P3B). A free-text new issue lands in Backlog with Product and gets triaged (P7B). With 50 simulated parked issues (U14 test) the fake chat holds at most one question message and one summary.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **Shared contract module.** `skills/roadmap-issue-flow/scripts/roadmap_flow.py` holds the park/resume contract: `## Decision` parser and validator, "is waiting", "answers after the decision", relayed-record skeleton (build and parse), the one owner predicate every reader uses (a `## Decision` record or a relayed answer counts only with authorAssociation OWNER and the project owner's login, as `pending_instruction` requires at issue-triage.py:2797 and SKILL.md:85 states; "the owner's own comment" = today's `owner_comment` :3082 with `is_duplicate_marking`, moved into the module), `outside_thread(issue)` moved from the triage script, the `Question` field read/set/clear GraphQL texts, and the script-built Reject and outside-idea `## Decision` blocks. Standard library only. `issue-triage.py` and the questioner import it from their own directory (`sys.path` gets the script's real directory first); the plugin imports the copy `tools/deploy.sh` installs next to it. One source, several installed copies, all under the drift guard (66-R8).
- KTD2. **`## Decision` grammar.** A step record (any `roadmap-issue-flow:` marker comment that passes the owner predicate of KTD1, e.g. `brainstorm-decision`, `triage`, `gate`) holds `## Decision` with numbered questions `N. text`, options `- (a) title: gist` / `A title ...` lines, exactly one `⭐` or `(recommended)` option per question, and optional `Settles: R-IDs`. The parser returns questions with letters, titles and the recommended letter; any deviation is a parse error with a reason. The fingerprint of a question = hash of its normalised text and option letters/titles (111-R3). Records are edited in place (triage upserts its record, issue-triage.py:1366-1372, :1582, :2145), so comment order cannot tell which answers belong to a decision: the park helper writes a script-built hidden stamp line into every `## Decision` (UTC time of writing + decision fingerprint); relayed answers name the stamp they answer, `answers_after` and the N16A guard match relayed answers by stamp and count the owner's own comment only when created after the stamp time. The exact surface syntax is fixed in U1 against the records that exist today (#70's brainstorm-decision comments, `questions-2.md`), and SKILL.md's Human-in-the-loop text (U9) states it.
- KTD3. **Script-built questions are records of triage.** The Reject and outside-idea `## Decision` blocks are written by the script inside the triage record (69-R5, 69-R6); their question kind (`reject`, `outside-idea`) is a hidden script-built line, so N16A's "answered question of the same kind" is a lookup by kind and stamp, not a model judgement. A declined Reject is kept as a hidden script-built line in the triage record with a hash of the title and body at the decline; a full re-triage carries the line over, and Reject may be proposed again only when the hash differs.
- KTD4. **Flag writes are separate from project field writes.** Issue-field mutations go through `gql` with the issue's node id; they are not project item edits (`set_field` :1319 stays for project fields). The fake GitHub of `tests/harness.py` gets `issueFieldValues` in the issue shapes and recognises `setIssueFieldValue` and `deleteIssueFieldValue` by name.
- KTD5. **Transition tolerance.** Between deploy and the end of the migration the boards still carry the old options and items with Status Needs decision/Reject proposed and Next step Decide. The new script requires only the new options, ignores extra ones, treats Status Needs decision/Reject proposed like Backlog for umbrella rank and guards, never writes them, and leaves Next step Decide untouched (no mode is due for it). A test pins this.
- KTD6. **Who counts as "taking it out of Reject" (N15A).** Triage records every Next step it writes in its ledger and state (already true for `dup_flags`). The observation pass (:2260) counts a pair as rejected only when the owner declined (relayed answer with skeleton, his own comment after the Reject `## Decision`, or a hand-cleared flag detected as in U4, N14A) or Next step changed away from Reject without a triage write for it. When triage itself drops Reject, the pair stays marked.
- KTD7. **Questioner process model.** The cron script (`questioner.py`, every 15 min) selects, words, sends and runs the daily summary. The plugin answers fast: it validates the sender, stores the answer in the shared state (state `received`), acknowledges the button, and starts `questioner.py --after-answer` as a detached process that records on GitHub, translates free text (sonnet), and edits the living message into the next question (sonnet wording); `questioner.py --explain` answers "Vysvětli víc" the same way. No wording, translation or explain call runs in the gateway; the only model call there is the haiku sorting of non-reply free text from allow-listed senders, time-limited to a few seconds, because the plugin must decide before the core handler whether the message is consumed or passed on (`pre_gateway_dispatch`); a timeout counts as "unclear" (ask back, record nothing; 113-R1 rules out long runs, not every call). Every cron round first records any answer still `received` (oldest first), so an answer survives a crash of the detached process or a gateway restart. The owner chose this model (P2A): the next question follows within about a minute; the cron is only the safety net.
- KTD8. **Shared state.** `~/.hermes/data/codesigliere/questioner/state.json`, written by temp file + rename. Two locks: `state.lock` is held only around one read-modify-write of the file, taken blocking with a short timeout (the plugin takes it from a worker thread, never on the gateway's event loop); `run.lock` (non-blocking, skip when busy, like triage at issue-triage.py:3514-3518) serialises cron rounds, `--after-answer` and `--explain` runs, and covers each series' read-PATCH-clear. No GitHub write and no model call runs under `state.lock`. Per-question records: issue key, decision stamp, fingerprint, document letters, recommended letter (parsed), Telegram message id, sender id, state (pending, sent, later, received, recorded, superseded, withdrawn), waiting-since, series id. Lost state = re-send of the current series once (GitHub is the source, 111-R5).
- KTD9. **Telegram access.** Bot API over `urllib` with `TELEGRAM_BOT_TOKEN`, `TELEGRAM_HOME_CHANNEL` and `TELEGRAM_ALLOWED_USERS` parsed from `~/.hermes/.env` (only these three keys; the recording process re-checks the stored sender id against the allow-list before any GitHub write or close), never logged; every send and edit carries `link_preview_options: {is_disabled: true}`; errors print only `ok`/`description` (`owner-questions-telegram.md:145-153`). The plugin uses the gateway's own bot connection.
- KTD10. **Models.** Wording: sonnet medium, JSON only, no tools (112-R1). Translation: a separate sonnet medium call (N5B, P11A), JSON only. Explain more: opus medium with the whole step record (P12B), trusted threads only. New-issue text (113-R3, U20): the translation call's model, pending the fourth round. Sorting: haiku (113-R1), categories only. Every call logs an observation line to `model-stats.jsonl` like the duplicate judge.
- KTD11. **Project language (N12A).** Optional per-repository key `language` in `hermes/triage-config.json` (default English); `load_config` (:244) accepts it, the questioner reads it from the same file.

### High-Level Technical Design

*Directional, not code.*

Flag and Next step over one park round:

```
step parks:      record with ## Decision (validated, KTD2) -> Question=Waiting      [Status, Next step unchanged]
questioner:      selects series -> words -> sends -> records relayed answers
last answer:     flag cleared by the questioner (114-R3)
owner on GitHub: own comment after ## Decision, or hand-clear -> series ends, Telegram withdrawn (114-R4)
resume:          no flag + Next step -> ordinary queue work -> the step reads its record + answers (66-R3, 66-R5)
Reject:          confirmed -> relayed, then closed as not planned (114-R5); declined / hand-cleared -> Next step Triage
outside idea:    approved -> Next step Triage -> full re-triage (N16A guard: no second question)
```

Questioner components:

```
GitHub (issues, Question field, records) <-> roadmap_flow.py <- issue-triage.py (cron 15 min)
                                                    ^
questioner.py (cron 15 min: select/word/send/summary; --after-answer: record/translate/next)
        ^  state.json + lock  v
gateway plugin (callbacks q70:*, sum:*, 👍 reaction, replies, haiku sorting) <-> Telegram
```

### Assumptions

- The gateway plugin API offers a CallbackQueryHandler hook with own prefixes, `gateway_platform_event` for reactions, and access to replies and free text before the core handler (`owner-questions-telegram.md:121-138`); U16 starts with a spike that proves it.
- `IssueFieldAddedEvent` is returned by `timelineItems(itemTypes:[ISSUE_FIELD_ADDED_EVENT])` for the `Question` field (verified once live; the fallback stays, N9A).
- The 50 Decide issues are re-triaged by the ordinary rounds within the daily limit over several days (N1A); no extra budget.

### Risks and Dependencies

- PR2 depends on PR1 merged and deployed (shared module, flag model); the migration (U10) should be finished before the questioner's cron is created, so it never sees old Status values.
- Plugin API drift with Hermes updates: the plugin pins nothing in Hermes; a test with a fake gateway context covers the hooks it uses, and the stop condition applies.
- Owner decisions written by a model (translation): mitigated by the skeleton (N19A), neutralising (N18A) and buttons/👍 without a model.
- Closing issues automatically (75-R1): only Next step Reject, only an allow-listed confirmation, only after the relayed record is written.

### System-Wide Impact

Every step agent, triage, the questioner and later the dispatcher read the flag; `SKILL.md` Hard rules on closing gain one exception; the boards lose three options and rename two.

---

## Implementation Units

| U | Title | PR | Member | Key files | Depends on | Model / effort | Min |
|---|---|---|---|---|---|---|---|
| U1 | Shared park/resume contract module | 1 | #66 | `scripts/roadmap_flow.py`, `tests/test_flow_contract.py` | none | opus high | 170 |
| U2 | `Question` field: lookup, read, set, clear | 1 | #69 | `issue-triage.py`, `tests/harness.py`, `tests/test_question_field.py` | U1 | opus high | 100 |
| U3 | Phase-only Status, Next step without Decide, umbrellas, labels | 1 | #69, #65 | `issue-triage.py`, `tests/*` | U2 | opus high | 150 |
| U4 | Reject, outside ideas and Next step Triage on the flag | 1 | #69 | `issue-triage.py`, `tests/test_owner_flag.py` | U1, U3 | opus max | 150 |
| U5 | Duplicate memory from the owner's decline | 1 | #69 | `issue-triage.py`, `tests/test_duplicates.py` | U4 | opus high | 70 |
| U6 | Relayed answers trusted by account and skeleton | 1 | #100 | `issue-triage.py`, `roadmap_flow.py`, `tests/test_prompts.py` | U1 | opus high | 60 |
| U7 | deploy.sh installs the shared module | 1 | #66 | `tools/deploy.sh`, `tests/test_deploy.py` | U1 | sonnet high | 30 |
| U8 | Migration tool: snapshot, option changes, diff | 1 | #69 | `tools/migrate-status-70.py`, `tests/test_migrate.py` | U3 | opus high | 100 |
| U9 | PR1 documents | 1 | #69, #66, #65, #75, #100 | `SKILL.md`, `flow.md`, README, `owner-questions-telegram.md`, `model-selection.md`, docstring | U3-U6 | opus high | 175 |
| U10 | PR1 gates, PR, deploy and migration runbook | 1 | all PR1 | none | U1-U9 | Hermes session (opus high) | 140 |
| U11 | Questioner state, lock and send record | 2 | #111 | `scripts/questioner.py`, `tests/test_questioner_state.py` | PR1 merged | sonnet high | 120 |
| U12 | Selection, waiting-since and order | 2 | #111, #73 | `questioner.py`, `tests/test_questioner_select.py` | U11 | opus high | 230 |
| U13 | Wording and Telegram rendering | 2 | #112 | `questioner.py` (or `questioner_text.py`), `tests/test_questioner_text.py` | U11 | opus high | 260 |
| U14 | Sending: series, living message, Later, summary, re-ask | 2 | #111, #112 | `questioner.py`, `tests/test_questioner_send.py` | U12, U13 | opus high | 260 |
| U15 | Answer recording, translation, flag clearing, withdrawal, Reject close | 2 | #114 | `questioner.py`, `roadmap_flow.py`, `tests/test_questioner_record.py` | U14 | opus max | 310 |
| U16 | Gateway plugin | 2 | #113 | `hermes/plugins/owner-questions/`, `tests/test_questioner_plugin.py` | U11, U15 | opus max | 360 |
| U20 | New issue from free text | 2 | #113 | `questioner.py` (`--file-issue`), `tests/test_questioner_newissue.py` | U15, U16 | opus high | 60 |
| U17 | Deploy of questioner, plugin and cron job | 2 | #111, #113 | `tools/deploy.sh`, `hermes/cron/owner-questioner.json`, `tests/test_deploy.py` | U11, U16, U20 | sonnet high | 60 |
| U18 | PR2 documents | 2 | #111-#114, #73 | `owner-questions-telegram.md`, `SKILL.md`, README | U12-U17 | sonnet high | 80 |
| U19 | PR2 gates, PR, deploy, phone test | 2 | all PR2 | none | U11-U18 | Hermes session (opus high) | 200 |

Build order: PR1 U1, U2, U3, U4, U5, U6, U7, U8, U9, U10. PR2 after PR1's merge and migration: U11, U12, U13, U14, U15, U16, U20, U17, U18, U19 (U20 was added for P7B after the units were numbered; U12 and U13 are independent; the orchestrator runs units one at a time on a shared branch anyway).

Model / effort follows `plan-and-build.md` (depth 1 & risk 1 -> sonnet high; depth 3 & risk 3 -> opus max; else opus high); the orchestrator's rater call may override it. Execution note for every unit: write the unit's tests first and see them fail, then implement.

### PR1: status model

### U1. Shared park/resume contract module

- **Goal:** one module every consumer uses to read and write the park contract.
- **Requirements:** 66-R1, 66-R2, 66-R3, 66-R4, 66-R7 (helper "takeable": no flag, no open sub-issues), 66-R8; KTD1, KTD2, KTD3.
- **Dependencies:** none.
- **Files:** `skills/roadmap-issue-flow/scripts/roadmap_flow.py` (new), `tests/test_flow_contract.py` (new), `tests/harness.py` (import path).
- **Approach:** parser and validator for `## Decision` (KTD2), `newest_decision(comments)` over trusted marker comments, `answers_after(comments, decision)` returning per question the relayed answer or "settled by the owner's own comment" (8A) or none, `is_waiting(issue)`, `fingerprint(question)`, script-built Reject and outside-idea blocks with their hidden kind line (KTD3), the owner predicate and `outside_thread` (KTD1), the decision stamp (KTD2), the relayed-record skeleton builder and parser (surface form fixed here: channel, dd.mm.yyyy date, sender id, decision stamp, question number, letter, option title, source button/👍/free text), and the GraphQL texts for the field (used by U2). No GitHub calls in the module; callers pass data and a `gql` function. U6 uses the parser, U15 the builder.
- **Tests that must fail first:**
  - a `## Decision` with two questions, letters a-c and one ⭐ each parses to letters, titles and the recommended letter;
  - two ⭐ on one question, no ⭐, a missing letter, or a duplicate number -> parse error with reason (66-R2);
  - a NONE or COLLABORATOR comment with a marker and `## Decision` is never the newest decision; a relayed answer by a NONE or COLLABORATOR author is not an answer; a bare "Duplicate of #N" after a Reject decision settles nothing;
  - a decision rewritten into an older record ignores relayed answers to an older stamp and owner comments created before the stamp;
  - a skeleton builds and parses back; a missing field is rejected;
  - `outside_thread`: an owner's issue with one outside comment is outside;
  - answers: one relayed answer per question -> answered; the owner's own comment after the decision -> all settled; a relayed comment before the decision -> not an answer;
  - fingerprint changes when an option title changes, not when whitespace changes;
  - the script-built Reject block parses and carries kind `reject`.
- **Verification:** green; mutating the "exactly one recommended" check turns a test red.
- **Estimate:** 170 min.

### U2. `Question` field: lookup, read, set, clear

- **Goal:** triage knows the flag per repository and can read, set and clear it.
- **Requirements:** 69-R2, 69-R3 (N7A); KTD4.
- **Dependencies:** U1.
- **Files:** `issue-triage.py` (`discover` :301-341, `ISSUE_Q`/`LIST_Q` :440-462 get `issueFieldValues`, new `set_flag`/`clear_flag`), `tests/harness.py` (fake issue fields, mutations by name), `tests/test_question_field.py` (new).
- **Approach:** `discover` reads `repository{issueFields}` per configured repository and stores the field and `Waiting` option ids; a missing one is a per-repository notice, not a `ConfigError`. Issue summaries get `flag: bool`. `set_flag` uses `setIssueFieldValue` with `singleSelectOptionId`; `clear_flag` uses `deleteIssueFieldValue(input:{issueId, fieldId})`. Dry runs write nothing and say what they would.
- **Tests that must fail first:**
  - a configured repository without `Question` -> the run goes on, no flag write for it, one chat line naming it; another repository is flagged normally;
  - `set_flag` and `clear_flag` send exactly one mutation each and no project item edit; Status and Next step writes are absent (69-R2);
  - an issue with `Question = Waiting` reads `flag=True` from both `LIST_Q` and `ISSUE_Q` shapes;
  - dry run: no mutation.
- **Verification:** green; unknown mutation names fail the fake.
- **Estimate:** 100 min.

### U3. Phase-only Status, Next step without Decide, umbrellas, labels

- **Goal:** the script speaks the new Status and Next step model.
- **Requirements:** 69-R1, 69-R4, 69-R7 (N8A), 69-R8 (N6A, the guard), 66-R5, 65-R1, 65-R2; KTD5.
- **Dependencies:** U2.
- **Files:** `issue-triage.py` (:62-67 constants and rank, :79-80 required options, :92 `NEEDS_HUMAN_STEPS`, :164 `ANALYSED_STATUSES`, :826-839 prompt rules: Decide removed, pure decisions -> Brainstorm, :1466-1476 guard reads the flag, :1499-1500 removed, :2949-2985 umbrella plan clears a hand-set flag, :478-491 `wanted_mode`), `tests/harness.py:109-110`, the six test files that name the old values.
- **Approach:** `REQUIRED_FIELDS` Status = Backlog, Analyzed, Planned, Done; Next step = Ideate, Brainstorm, Debug, Reject, Triage, Done. Umbrella rank Backlog < Analyzed < Planned < Done, with the legacy names ranked like Backlog/Analyzed/Planned (KTD5). `wanted_mode`: open leaf with Next step Triage and no flag -> full. Umbrella with the flag -> clear it, chat line. The model's Next step choices lose Decide; Triage is never chosen by the model (only by the script and the owner).
- **Tests that must fail first:**
  - a project without Needs decision/Reject proposed/Decide but with Analyzed/Planned/Triage passes `discover`; one with the old options too passes as well (KTD5);
  - an umbrella over Backlog + Planned sub-issues gets Backlog; a hand-set flag on it is cleared with a chat line;
  - a model answer `Decide` is rejected like any invalid step (:2938);
  - Next step Triage without the flag -> full mode; with the flag -> no mode;
  - a flagged leaf loses `good first issue`; a `question` label produces no contradiction;
  - legacy: an item with Status Needs decision and Next step Decide gets no write besides ordinary relations/priority work.
- **Verification:** green; `grep` for `NEEDS_DECISION`, `REJECT_PROPOSED`, `"Decide"` in the script finds only the KTD5 legacy mapping.
- **Estimate:** 150 min (#69 135, #65 15).

### U4. Reject, outside ideas and Next step Triage on the flag

- **Goal:** triage parks Reject and outside ideas with a script-built question and never asks the same question twice.
- **Requirements:** 69-R4 (Next step Triage), 69-R5 (N14A, N16A), 69-R6 (N16A), 69-R8 (record shows the flag), 66-R4; KTD3.
- **Dependencies:** U1, U3.
- **Files:** `issue-triage.py` (`apply_full` :2336-2390, `OUTSIDE_IDEA_NOTE` :1191, `render_full` :1213, flag path in the duplicate flag :2128-2140, `finish_flags`), `tests/test_owner_flag.py` (new), `tests/test_triage_rounds.py:52, :81, :97`.
- **Approach:** Next step Reject (model or duplicate) -> the triage record gets the script-built Reject `## Decision`, then the flag is set after the record (write order: record, ledger, fields, flag last), Status stays. Outside idea -> Backlog, Next step Triage, outside-idea `## Decision`, flag. Guard (N16A): before both paths, look for an answered question of the same kind after the newest triage record; if found, take the answer (declined Reject -> Next step from the model, never Reject again until title/body change; approved idea -> ordinary next step), no flag. Before the record write triage saves a pending-flag entry in state (the `dup_pending` pattern, :2143); a later round finishes an interrupted park by setting the flag. A missing flag on an unanswered Reject counts as hand-cleared (N14A) only when triage's state shows it set that decision's flag and the timeline holds an `IssueFieldRemovedEvent` for `Question` after it that neither triage nor the questioner wrote -> declined: Next step Triage, the decline line (KTD3) in the triage record, flag not set again. In a repository without the field (69-R3, N7A) triage parks nothing: Next step Reject is written without a decision block and without a flag, with a chat line, and never read as a decline. When the owner settles a triage decision by his own GitHub comment (66-R4, 8A), triage clears the flag and sets Next step Triage (P4A); nothing is closed automatically on the owner's GitHub comment. The record's Decisions table gets a "Question: Waiting" row when triage set it.
- **Tests that must fail first:**
  - a new trusted issue judged Reject: write order ends with Next step then flag; Status stays Backlog; the record holds a parsable Reject decision;
  - an outside idea: Backlog, Next step Triage, flag, outside-idea decision; no Needs decision write anywhere;
  - re-triage after an approved outside idea (relayed answer `a`): no new decision, no flag;
  - declined Reject: next rounds do not propose Reject until the body changes; after a body change they may;
  - flag cleared by hand on a Reject -> Next step Triage, no flag on the next round;
  - an analysed issue (Planned) judged Reject keeps Planned;
  - a run interrupted between the Next step write and the flag write is finished next round, not declined;
  - a repository without the field never produces a decline;
  - the owner's own comment after a Reject decision clears the flag and gives Next step Triage, no close.
- **Verification:** green; removing the N16A guard makes the re-triage tests ask again.
- **Estimate:** 150 min.

### U5. Duplicate memory from the owner's decline

- **Goal:** the memory of rejected duplicate pairs records only the owner's rejection.
- **Requirements:** 69-R5 (N15A); KTD6.
- **Dependencies:** U4.
- **Files:** `issue-triage.py` (`left_reject` :1642-1645, `unflag_status` :2175-2183, `finish_flags` :2186-2215, `observe_flags` :2260-2330), `tests/test_duplicates.py`.
- **Approach:** "out of Reject" = open, Next step neither Reject nor empty, and either the owner's decline answer (U1 `answers_after`) or a Next step change triage did not write. `unflag_status` no longer moves a Status; an interrupted flag whose record lacks it clears the flag instead.
- **Tests that must fail first:**
  - triage itself changes Next step from Reject to Brainstorm -> pair stays marked, no DUP_REJECTED line, no `duplicate-outcome` observation;
  - the owner's relayed "decline" -> DUP_REJECTED line and observation;
  - the owner sets Next step Brainstorm by hand -> rejected;
  - a hand-cleared flag on a duplicate Reject (detected as in U4) -> DUP_REJECTED line and observation, although triage wrote Next step Triage;
  - an interrupted flag without its record line -> flag cleared, ledger and chat line, no Status write.
- **Verification:** green; the existing duplicate tests pass with the new names.
- **Estimate:** 70 min.

### U6. Relayed answers trusted by account and skeleton

- **Goal:** triage's model sees the owner's relayed answers as his decisions, and only those.
- **Requirements:** 100-R1 (N19A), 100-R2.
- **Dependencies:** U1.
- **Files:** `issue-triage.py` (`describe_comment` :728-735, Priority bases near :2766-2775), `roadmap_flow.py` (skeleton parse from U1), `tests/test_prompts.py` or `tests/test_triage_safety.py`.
- **Approach:** a comment with `RELAYED_MARK` (:2771) by the owner's login (the project owner) is labelled "the owner's relayed decision"; with a valid skeleton (channel, dd.mm.yyyy date, allow-listed sender id, letter) as is, without it "the owner's relayed decision (unverified form)"; by any other account it keeps today's untrusted label. Relayed comments still do not count as urgency words (46-R2a).
- **Tests that must fail first:**
  - relayed by the owner with skeleton -> trusted label; without skeleton -> "unverified form"; by a collaborator -> untrusted;
  - a relayed comment saying "urgent" does not fire the owner-comment Priority basis.
- **Verification:** green.
- **Estimate:** 60 min.

### U7. deploy.sh installs the shared module

- **Goal:** the deployed triage script finds `roadmap_flow.py`.
- **Requirements:** 66-R8; KTD1.
- **Dependencies:** U1.
- **Files:** `tools/deploy.sh`, `tests/test_deploy.py`.
- **Approach:** install `roadmap_flow.py` next to `~/.hermes/scripts/issue-triage.py` (real file, atomic), include it in the drift check.
- **Tests that must fail first:** first deploy installs it; a hand-edited live module is refused as drift; `--force` installs.
- **Verification:** green; `python3 -m py_compile skills/*/scripts/*.py` covers the module.
- **Estimate:** 30 min.

### U8. Migration tool: snapshot, option changes, diff

- **Goal:** the migration's option changes and checks are a tested tool, not hand-typed mutations.
- **Requirements:** 69-R9 (N13A), 69-R1.
- **Dependencies:** U3.
- **Files:** `tools/migrate-status-70.py` (new), `tests/test_migrate.py` (new).
- **Approach:** subcommands `snapshot` (every item's Status and Next step per project, with option ids, to a JSON file the session names), `rename-add` (Ready -> Analyzed and In progress -> Planned by id, add Triage; whole option list with ids through `updateProjectV2Field`), `remove-old` (Needs decision, Reject proposed, Decide; refuses while any item still holds one), `diff` (before vs now: every item keeps a value; ids of kept options unchanged), `move` (set Status, Next step and flag for named issues, or `--by-rule` for every item still in an old option per origin 69-R9 step 4; for Next step Reject plus flag it first writes the script-built Reject `## Decision` into the issue's triage record through U4's helper and sets the flag last, refusing the flag when the record write fails), `restore` (from the snapshot: option lists by id, re-adding removed options, and each moved item's Status, Next step and flag). Dry run is the default; `--apply` writes. Read-only `gh` and `gql` through the same `run` seam the tests fake.
- **Tests that must fail first:**
  - `rename-add` sends the whole option list with the existing ids and the new names, plus Triage without id;
  - `remove-old` refuses while one item holds Decide and names it;
  - `diff` reports an item that lost its Status;
  - `move` on a Reject issue posts a parsable Reject decision before the flag, and no flag when the record write fails;
  - `move --by-rule` maps a Reject proposed item, a Needs decision item with the outside-idea note and one without to the origin's three outcomes;
  - `restore` in dry run lists the option and item writes that undo `rename-add`, `move` and `remove-old`;
  - without `--apply` no mutation is sent.
- **Verification:** green; a dry run against the live boards in U10 prints the planned mutations.
- **Estimate:** 100 min (incl. `--by-rule`, final review A5).

### U9. PR1 documents

- **Goal:** every document describes the flag model, the park contract and the new options.
- **Requirements:** 69-R10, 69-R4 (N3A, N4A as step texts), 66-R1, 66-R3, 66-R5, 66-R6, 66-R7, 65-R1, 65-R2, 75-R1, 100-R1 (What counts as the owner's decision).
- **Dependencies:** U3-U6.
- **Files:** `SKILL.md` (Statuses :29-36, Hard rules :43 `question` contradiction, :45 Next step, :47 umbrellas, :53 triage paragraph, :60-62 owner questions and the owner's decision, :66-67 Human-in-the-loop and questioner, :69-75 the pending design notes they replace, :77, :80 the closing exception, :87, :119, :155, :195, :233, :261 Environment facts), `flow.md` (steps 3-6 and Loops), README.md:46-48, `owner-questions-telegram.md` (every Needs decision mention: header, "Which issues wait" :8-14, Context example, daily-summary count), `model-selection.md:10, :32`, the script docstring.
- **Approach:** no text names Needs decision or Reject proposed as a Status, Ready/In progress as current names, or Decide as a step; the `## Decision` grammar (KTD2) is stated once in Human-in-the-loop; the closing hard rule gets the one exception of 75-R1; the brainstorm step says how a pure decision is prepared (N3A) and finished (N4A).
- **Tests that must fail first:** a doc-consistency test (`tests/test_docs.py`, new) that greps the skill, flow.md and README for the removed names outside an explicit "renamed from" note.
- **Verification:** green; ce-doc-review of the changed docs in U10.
- **Estimate:** 175 min (#69 50, #66 80, #65 20, #75 20, #100 5).

### U10. PR1 gates, PR, deploy and migration runbook

- **Goal:** PR1 merged, deployed and the boards migrated.
- **Requirements:** 69-R9, 69-R1 and the PR1 success criteria.
- **Dependencies:** U1-U9.
- **Steps before the merge:** gates per `plan-and-build.md` "Gates on the bundle" (ce-simplify-code, ce-code-review, owner questions, fix round); `tools/migrate-status-70.py snapshot` and `rename-add` in dry run (the triage script's live dry runs cannot run yet: `discover` requires the new options, :313-318, so they move to runbook step 3a); ce-doc-review of the changed docs; the live skill equals main (`diff -r`); PR `Closes #69, #66, #65, #75, #100`, `Refs #70`.
- **Migration runbook (N13A; only with the owner's consent given in the session; every step logged to `~/.hermes/data/codesigliere/migration-70/`):**
  0. Precondition: `Question` exists and is a field of projects #3 and #4 (verified 03.12.2026; re-check). Snapshot both projects (`snapshot`).
  1. Pause the triage cron (`hermes cron pause issue-triage`); wait until no triage run holds the lock.
  2. Merge is done by the owner; on the main checkout run `tools/deploy.sh` (script, shared module, skill).
  3. `rename-add --apply`: Ready -> Analyzed, In progress -> Planned (ids kept), Next step + Triage; old options stay. `diff` against the snapshot: no item lost a value.
  3a. With the cron still paused, run the deployed script with `--dry-run --only` on an outside idea, a Reject, an umbrella and a Decide issue (outputs to the migration log). Go on only when they are clean.
  4. `move --apply` with the cron still paused (P1A, the owner moved this before the resume): ev3-cockpit#43 and #59 -> Backlog, Next step Brainstorm, no flag (N2A); ev3-cockpit#51 -> Backlog, Next step Reject, then its Reject `## Decision` written into its triage record, then the flag (`move` does all three in this order, U8); every item with Next step Decide (50 on 03.12.2026; list from a fresh snapshot taken after the pause) -> Next step Triage (N1A); and by rule every other item still in an old option at that moment (origin 69-R9 step 4): Reject proposed -> as #51; Needs decision with the outside-idea note -> Backlog, Next step Triage, outside-idea `## Decision`, flag; other Needs decision -> Backlog, Next step kept, flag only with an unanswered `## Decision`, else listed in the report. `diff` against the snapshot.
  5. Resume the cron. Umbrella ev3-cockpit#5 is recomputed by the first round; the Triage issues are re-triaged by the ordinary rounds within the daily limit (N1A).
  6. After the last item left them: `remove-old --apply` (Needs decision, Reject proposed, Decide); `diff` against the snapshot; report counts per Status and Next step.
  7. Watch the next rounds: chat lines for Triage re-triages and flags; stop and report on any error.
  - Rollback (code and boards together; the new script fails on the old options and the old script on the new ones): pause the cron; revert the PR1 merge on main and run `tools/deploy.sh`; `restore --apply` from the snapshot (option lists by id, removed options re-added, moved items' Status, Next step and flags back); `diff` against the snapshot; resume the cron.
- **Estimate:** 140 min (#69 80, #66 30, #100 20, #65 5, #75 5).

### PR2: questioner

### U11. Questioner state, lock and send record

- **Goal:** the cron script and the plugin share one consistent record of what was sent and answered.
- **Requirements:** 111-R2; KTD8.
- **Dependencies:** PR1 merged and deployed and the U10 migration finished (gate, not a unit; U1's shared module).
- **Files:** `skills/roadmap-issue-flow/scripts/questioner.py` (new), `tests/test_questioner_state.py` (new), `tests/harness.py` (questioner loader with redirected data dir).
- **Approach:** state load/save with lock and atomic rename; record shape of KTD8; state transitions as one function so both processes use the same rules.
- **Tests that must fail first:** concurrent save from two processes keeps both updates; the plugin's store completes while a cron round holds `run.lock`; a truncated state file is reported and rebuilt from GitHub, not crashing; invalid transitions (recorded -> sent) are refused.
- **Estimate:** 120 min.

### U12. Selection, waiting-since and order

- **Goal:** the questioner knows which series is next and why.
- **Requirements:** 111-R1 (N20A counting), 111-R4 (N9A), 111-R5, 111-R6 (#73), 66-R4, 66-R7.
- **Dependencies:** U11.
- **Files:** `questioner.py`, `tests/test_questioner_select.py` (new).
- **Approach:** read open issues with `Question = Waiting` of the configured projects (search or per-repository listing), skip umbrellas and issues with open sub-issues, parse the newest decision (U1); unparsable -> counted with numbers. Waiting-since from `IssueFieldAddedEvent.createdAt` (newest), else the first time the state saw the flag. Order: started bundles first (a `Bundle` value with at least one member Analyzed or Planned; P8A), then Priority P1..P4/empty, then oldest waiting-since. A review's questions are an ordinary decision of the step that ran it (no special path, 111-R6).
- **Tests that must fail first:** flagged umbrella and flagged issue with an open sub-issue are skipped; an unparsable decision is counted and named; timeline time beats the state's first-seen time; order with three issues (bundle started P3, P1, P2 old) is bundle, P1, P2; an issue answered on GitHub (owner's comment after the decision) is not waiting.
- **Estimate:** 230 min (#111 210, #73 20).

### U13. Wording and Telegram rendering

- **Goal:** each question becomes one phone-readable HTML message with correct buttons.
- **Requirements:** 112-R1 (N17A), 112-R2, 112-R3.
- **Dependencies:** U11.
- **Files:** `questioner.py` or a sibling `questioner_text.py`, `tests/test_questioner_text.py` (new).
- **Approach:** wording call (sonnet medium, JSON only: title, context, options[letter, short, title, gist, pros, cons]); the script checks the letter set equals the parsed one, sorts by letter, puts ⭐ on the parsed recommended letter and ignores any model suggestion; runs every issue and model text through the link removal of triage's `chat_text` (`URL_LIKE_RE`, issue-triage.py:2022) and breaks `@mentions` before escaping it; builds links from validated keys; template per `owner-questions-telegram.md:16-96`. Reject and outside-idea questions are rendered without a model; outside text only as the escaped title; "Vysvětli víc" on outside threads uses script text only. "Outside" is decided by `outside_thread` (KTD1). Callback data `q<issue-id>:<question>:<fp6>:<letter>` (fp6 = fingerprint prefix), `later:…`, `explain:…`, `sum:ask`, within Telegram's 64-byte limit.
- **Tests that must fail first:** a model answer with a missing or extra letter is refused; a model "recommended" on another letter does not move ⭐; `<script>` in a title is escaped; a link in issue text never becomes an `<a>`, and a bare `https://` URL, a `www.` domain or an `@name` leaves no linkable text; every send and edit carries the preview switch; an owner's issue with one outside comment gets the script-only "Vysvětli víc" text; the Reject question renders with no model call; the outside idea's body never appears.
- **Estimate:** 260 min.

### U14. Sending: series, living message, Later, summary, re-ask

- **Goal:** at most one question message and one summary live in the chat; nothing is sent twice.
- **Requirements:** 111-R1 (N20A summary), 111-R3, 111-R4, 112-R1 (living message, closing line).
- **Dependencies:** U12, U13.
- **Files:** `questioner.py`, `tests/test_questioner_send.py` (new, fake Bot API).
- **Approach:** cron round: when no series is open, start the next (new message, notifies); within a series edit the living message; after the last answer edit to the closing line and never touch it again. `Later` moves the question behind the rest of the series. Daily summary once a day with the first cron round after 8:00 Europe/Prague (P13A) while something waits, previous deleted (or edited to "superseded" after 48 h), `disable_notification`, counts plus the unparsable count and numbers (N20A); none when nothing waits. Re-ask (`🔁`) re-sends pending questions one at a time, deleting earlier copies. Fingerprint change of a sent question -> old copy superseded, new copy sent.
- **Tests that must fail first:** 50 simulated parked issues over 10 rounds -> at most one question message and one summary alive at any time, order as U12; a round with nothing new sends nothing; Later reorders; summary deleted when nothing waits; a changed fingerprint supersedes once; the daily summary is sent by the first round after 8:00 Prague time and not by a round at 7:50 (fake clock, DST-safe via `zoneinfo`).
- **Estimate:** 260 min (#111 200, #112 60).

### U15. Answer recording, translation, flag clearing, withdrawal, Reject close

- **Goal:** every allow-listed answer is on the issue as the owner's relayed decision, and the series ends correctly.
- **Requirements:** 114-R1 (N5B, N11A, N12A, N18A), 114-R2, 114-R3, 114-R4, 114-R5, 75-R1 (code), 66-R4, 113-R1 (explain more); KTD7, KTD8, KTD10, KTD11.
- **Dependencies:** U14.
- **Files:** `questioner.py` (`--after-answer`, `--explain`), `roadmap_flow.py` (uses U1's skeleton builder), `issue-triage.py` (`load_config` accepts `language`), `hermes/triage-config.json`, `tests/test_questioner_record.py` (new).
- **Approach:** one relayed comment per series (marker `relayed`), PATCHed per answer: script-built skeleton (channel, date dd.mm.yyyy, sender id, letter, option title) plus, for free text, a separate sonnet translation into the repository's `language` (default English), neutralised like other model output (no markers, no `## Decision`/`## Decided` headings, `neutralise`-style cleaning). Buttons and 👍 record without a model. A press is recorded or acts only when its fingerprint prefix matches the question in the issue's current newest decision; otherwise it is answered "superseded" and nothing is written. Answers move from `received` to `recorded` only after the PATCH succeeded. After the last answer: clear the flag (U2's mutation via the shared module). The owner's own GitHub comment after the decision also clears the flag (P4A; nothing closed). Free text counts for every question kind, Reject and outside ideas included (P3B): the translation call returns, besides the translation, exactly one of the decision's letters or `unclear`; the script accepts only a letter of the parsed set, `unclear` or anything else asks back and records nothing (113-R1), so an ambiguous sentence never closes. A non-reply free-text message counts only for the question on screen when it was written (Telegram message date vs the send/edit time in the send record); older text asks back (origin 113-R1, final review A2). For Reject and outside-idea questions and on outside threads the haiku and sonnet calls get only the script-built question and option texts and the owner's message (origin 112-R2, review A3). When the questioner clears a flag because of the owner's own comment on a Reject or outside-idea question it also sets Next step Triage, as triage does (origin 66-R4, review A4). No "Recorded / Undo" line is shown after a free-text answer (P6B); the living message moves on to the next question. `--explain`: on trusted threads an opus medium call with the whole step record (P12B) replies to the question message; on outside threads script-built text only (112-R2). Before every write and every send: if the owner commented after the decision or the flag is gone, end the series and delete or supersede its Telegram messages. Reject: confirmed -> write the relayed answer, then close as not planned with a comment linking it (only Next step Reject); declined -> Next step Triage, flag cleared.
- **Tests that must fail first:** a button answer writes the skeleton with letter and title and makes no model call; a free-text answer calls the translation once and the record has no marker or heading even when the translation contains `<!-- roadmap-issue-flow:triage -->` or `## Decided`; the second answer PATCHes the same comment; after the last answer exactly one clear-flag mutation; an answer from a non-allow-listed id is ignored; an owner comment on GitHub after the decision withdraws the living message; Reject confirm: comment written before the close call, close reason NOT_PLANNED; close is refused for Next step Brainstorm; `language: Czech` in the config yields a Czech translation request; an `--after-answer` run killed after the store leaves the answer `received`, and the next cron round records it exactly once; two concurrent answers to one series both end up in the relayed comment; a press from a superseded message records nothing and a stale Reject confirm does not close; a stored sender id not on the allow-list is refused before any write; `--explain` on an outside thread makes no model call and on a trusted thread calls opus medium; a free-text answer "ano, zavři" to a Reject question whose translation call returns letter `a` closes it after the relayed record, while a reply returning `unclear` or a letter outside the parsed set asks back, records nothing and does not close (P3B); an outside-idea approval by free text sets Next step Triage like the button; no confirmation message follows a recorded free-text answer (P6B); a non-reply "ano" dated before the current question was edited in asks back and records nothing; the translation prompt of a Reject question on an outside thread contains no issue title or body; the questioner clearing on an owner comment after a Reject sets Next step Triage.
- **Estimate:** 310 min (incl. the final review's timing and prompt guards, A2-A4).

### U16. Gateway plugin

- **Goal:** the owner answers by button, 👍, reply or free text, without a second poller of the bot.
- **Requirements:** 113-R1 (N5B, N17A, P3B), 113-R2, 113-R3 (stores the request; filing in U20), 114-R2.
- **Dependencies:** U11, U15.
- **Files:** `hermes/plugins/owner-questions/` (new: `plugin.yaml`, `__init__.py`; imports `roadmap_flow.py` and the questioner's state functions), `tests/test_questioner_plugin.py` (new, fake gateway context).
- **Approach:** first a spike against the installed Hermes (`~/.hermes/hermes-agent/plugins/platforms/telegram/adapter.py`) to confirm the hook surface (stop condition). Callback handler for own prefixes; `gateway_platform_event` reaction 👍 on a question message -> the parsed recommended letter; replies mapped by `reply_to_message` to the question; other free text sorted by haiku into answer / follow-up / new issue / general chat / unclear (settled categories): only "answer" is recorded, general chat passes on to Hermes unchanged, unclear asks back, follow-up "explain more" goes to the detached process (KTD7). Free text sorted "new issue" is stored as a `new-issue` request in the shared state and handed to the detached `questioner.py --file-issue` (U20, P7B); the plugin itself makes no GitHub call. Sender checked against `TELEGRAM_ALLOWED_USERS` first. Every handler returns fast; heavy work is the detached `questioner.py --after-answer`/`--explain` (KTD7).
- **Tests that must fail first:** an unknown sender's press is ignored; a press with another plugin's prefix is not consumed; 👍 on a question records the parsed letter even if the wording model suggested another; a reply to a question message skips the haiku call; general chat passes through untouched; "new issue" text is stored as a request and starts `--file-issue` without any GitHub call in the gateway; a handler never awaits a wording, translation or explain call, and the haiku sort is time-limited with a timeout treated as unclear; the state store runs off the event loop.
- **Estimate:** 360 min.

### U20. New issue from free text

- **Goal:** free text the owner means as a new issue lands on the board like any filed issue, and triage takes it from there.
- **Requirements:** 113-R3, 113-R2 (P7B).
- **Dependencies:** U15 (detached process, translation call, neutralising), U16 (the plugin stores the request).
- **Files:** `questioner.py` (`--file-issue`), `tests/test_questioner_newissue.py` (new).
- **Approach:** the detached process takes a stored `new-issue` request (state `received` -> `filed`, so a crash re-files nothing twice: the request carries an idempotency key written into the body's `Source:` line and searched before creating). It re-checks the sender id against `TELEGRAM_ALLOWED_USERS`, chooses the repository only from the configured repositories (`hermes/triage-config.json`; how exactly is a fourth-round question), and has one model call turn the owner's text into a title and a `## What` / `## Why` body in the repository's `language` (JSON only, no tools). The text is neutralised like a translation (no `roadmap-issue-flow` markers, no `## Decision`/`## Decided`, URLs and @mentions defused) and the script adds the `Source:` line (Telegram, dd.mm.yyyy, sender id). Filing follows the skill's rule in one step: `createIssue`, issue type from the model's Bug/Feature/Task (default Task), `addProjectV2ItemById` to the repository's project, Product and Status Backlog; nothing else (no Next step, Priority, Estimate, flag, labels or links; triage's next round does those). A daily cap (pending, recommended 5) refuses further requests with a chat line. The chat gets one confirmation line with the new key (pending; not the answer echo P6B ruled out).
- **Tests that must fail first:** a request from a non-allow-listed id files nothing; a repository outside the configuration is refused; a model title containing `<!-- roadmap-issue-flow:triage -->` or `## Decision` is neutralised; the write sequence is create, type, project item, Product, Status Backlog and nothing else; a rerun after a crash between create and project add finishes the existing issue instead of filing a second; the cap refuses the sixth request of a day; the gateway handler makes no GitHub call.
- **Estimate:** 60 min (#113).

### U17. Deploy of questioner, plugin and cron job

- **Goal:** the questioner runs from this repository like triage.
- **Requirements:** 111-R2, 113-R1 (deployed by `tools/deploy.sh`).
- **Dependencies:** U11, U16, U20.
- **Files:** `tools/deploy.sh`, `hermes/cron/owner-questioner.json` (new, `no_agent`, every 15m), `tests/test_deploy.py`, `AGENTS.md` table of live copies.
- **Approach:** install `questioner.py` and `roadmap_flow.py` under `~/.hermes/scripts/`, the plugin under `~/.hermes/plugins/owner-questions/` with its copy of the module; drift guard over all of them. The cron job is created once by the session after deploy (as for triage). The deploy prints a notice when `plugins.enabled` in `~/.hermes/config.yaml` does not list the plugin (user plugins are opt-in; the config is not a repo-managed live copy).
- **Tests that must fail first:** first deploy installs all files; a hand-edited plugin file is refused.
- **Estimate:** 60 min (#111 30, #113 30).

### U18. PR2 documents

- **Goal:** the Telegram reference and the skill describe the built questioner.
- **Requirements:** 112-R1, 113-R1, 114-R1 (translated records, N5B), 111-R6 (#73 note).
- **Dependencies:** U12-U17.
- **Files:** `owner-questions-telegram.md` (waiting issues by flag, recording translated by sonnet with the letter or `unclear`, no echo, free text for every question kind, new issues filed by the background process, process model), `SKILL.md` (Questioner's messages :67, What counts as the owner's decision: skeleton), README.md, `AGENTS.md`.
- **Tests that must fail first:** `tests/test_docs.py` gets a check that the reference no longer says "verbatim" for the questioner's records.
- **Estimate:** 80 min.

### U19. PR2 gates, PR, deploy, phone test

- **Goal:** PR2 merged and the questioner live.
- **Requirements:** 111-R2, 111-R6 (#73 note), 113-R1 (deployed), the PR2 success criteria.
- **Dependencies:** U11-U18, U20.
- **Steps:** gates as in U10; ce-doc-review of the changed docs; PR `Closes #111, #112, #113, #114, #73` (with the #73 note, N10A), `Refs #70`; after the owner's merge: `tools/deploy.sh`, the owner enables the plugin (`plugins.enabled`) and runs `hermes gateway restart`, the session creates the cron job; phone test with a throwaway issue in codesigliere (park with two questions, answer by button and by free text; a second throwaway with Reject confirmed by free text, P3B; one free-text message sorted as a new issue, which must appear in Backlog with Product and be triaged, then closed with the owner's go-ahead, P7B) with the owner's go-ahead for closing throwaways; #70's umbrella final check.
- **Estimate:** 200 min (#111 50, #112 30, #113 90, #114 30).

---

## Verification Contract

- `ruff check .`, `python3 -m py_compile skills/*/scripts/*.py tools/*.py`, `python3 -m unittest discover -s tests` green locally and in CI after every unit.
- Each unit's tests seen red before its code (recorded in the unit's commit message or the orchestrator's `state.json`).
- PR1: live dry runs per U10 and the migration snapshot diff. PR2: the phone test of U19.

## Definition of Done

- PR1: merged, deployed, migration steps 0-7 done with the snapshot diff clean, #69/#66/#65/#75/#100 closed by the merge.
- PR2: merged, deployed, cron job live, gateway restarted, phone test passed, #111-#114 and #73 closed; #70 left open for its final check.
- Estimates: an estimate row (step Plan) per member and the Estimate field updated once the owner accepts the plan.

## Estimates

Doc total (a3ee5c3) - work done (none) - plan = remaining. Per member, minutes:

| Member | Doc | Plan | Units | Why different |
|---|---|---|---|---|
| #69 | 640 | 685 | U2 100, U3 135, U4 150, U5 70, U8 100, U9 50, U10 80 | migration as a tested tool (U8) instead of hand mutations |
| #66 | 320 | 310 | U1 170, U7 30, U9 80, U10 30 | shared module deploy (U7) new; less doc text than expected |
| #65 | 40 | 40 | U3 15, U9 20, U10 5 | - |
| #75 | 30 | 25 | U9 20, U10 5 | close code in #114 |
| #100 | 90 | 85 | U6 60, U9 5, U10 20 | - |
| PR1 | 1120 | 1145 | | |
| #111 | 570 | 630 | U11 120, U12 210, U14 200, U17 30, U18 20, U19 50 | detached after-answer process (KTD7), own PR overhead |
| #112 | 320 | 360 | U13 260, U14 60, U18 10, U19 30 | living-message edits counted here |
| #113 | 620 | 560 | U16 360, U20 60, U17 30, U18 20, U19 90 | heavy work moved to the detached process (#114); new-issue filing (U20, P7B) |
| #114 | 290 | 360 | U15 310, U18 20, U19 30 | translation call (N5B), skeleton (N19A), withdrawal checks |
| #73 | 15 | 30 | U12 20, U18 10 | note plus a test that a review decision is an ordinary series |
| PR2 | 1815 | 1940 | | |
| Bundle | 2935 | 3085 | | |

#70 (umbrella) = #111 + #112 + #113 + #114 = 1910. #90 stays outside at 240.

## Open Questions

### Questions for the owner

Answered: P1-P16 (`questions-3.md`, relayed on #70 on 03.12.2026). New for the fourth round (`questions-4.md` of this brainstorm, host cache): which plan to take (this session plan A or the `claude -p` redraft B, or a merge), the details of U20 (repository choice, language and model of the issue text, confirmation before filing, daily cap, duplicate check), the owner-level points of the analysis' final ce-doc-review (star/👍 on script-built Reject and outside-idea questions, closing an outside idea answered "close", the owner's own comment on a Reject, a hand-cleared outside-idea flag, forwarded messages), and the final estimates per member. Answers may change U4, U5, U15, U16 and U20.

### Merge gates (waits, not questions)

- PR1 and PR2 merges by the owner; the migration only with his consent in the session; enabling the gateway plugin and `hermes gateway restart` by the owner; closing the phone test's throwaway issues with his go-ahead.

### Deferred to implementation

- The exact `## Decision` surface syntax (KTD2), fixed in U1 against today's records.
- The gateway plugin hook names and registration (U16 spike).
- Whether `timelineItems` filters by `ISSUE_FIELD_ADDED_EVENT` or needs a broader read (U12).
