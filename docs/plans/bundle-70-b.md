---
title: "Bundle codesigliere#70: owner's questions as a flag, parked steps and the Telegram questioner - Plan"
type: feat
date: 2026-12-03
origin: docs/brainstorms/70-owner-questions-bundle.md
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
planner: headless claude -p, opus, max effort
plan: B
---

# Plan B: bundle codesigliere#70

Document metadata

- Origin: `docs/brainstorms/70-owner-questions-bundle.md` ("the doc"). Every owner decision in it is settled (N1-N23, P1-P16) and is not re-opened here.
- Planner: headless `claude -p`, opus, max effort. This is plan B, written for the owner's comparison (P16B, doc :114) without reading `docs/plans/bundle-70.md`.
- Code base: branch `bundle/70` at 74e46d2. Every `file:line` below was read there.
  - `issue-triage.py` means `skills/roadmap-issue-flow/scripts/issue-triage.py`.
  - `SKILL.md`, `flow.md`, `plan-and-build.md` and `owner-questions-telegram.md` mean the skill's files under `skills/roadmap-issue-flow/`.
  - Hermes paths are relative to `~/.hermes/hermes-agent/` and were read only.
- Live facts come from the doc (:22-24). GitHub was not reachable during this run.

---

## Goal Capsule

- **Objective:** every decision only the owner can make reaches him once, on his phone, wherever the issue stands. The step that asked then resumes after his answer without anybody watching the board (doc :7).
- **Means:** one plan, two PRs (N23A).
  - **PR1, status model:** #69, #66, #65, #75 and #100, plus the live migration. Branch `bundle/70`.
  - **PR2, questioner:** #111 (with absorbed #73), #112, #113 and #114; their umbrella is #70. PR2 gets its own branch from main, created after PR1 is merged and the migration is done (P9A).
- **Authority:**
  - Process comes from AGENTS.md, SKILL.md, plan-and-build.md and flow.md, and overrides this plan wherever they speak.
  - Product behaviour comes from the doc's R-IDs.
  - Mechanism comes from this plan's KTDs, within those requirements.
  - A unit overrides none of them.
- **Execution profile:**
  - Units U1-U10 and U13-U21 are built by the plan-and-build orchestrator (plan-and-build.md:31-96):
    - one subagent per unit;
    - tests seen failing before the code;
    - every AGENTS.md check green at the end of each unit;
    - commits that name the unit, its R-IDs and `Refs #N`.
  - The orchestrator stops before U11, U12, U22 and U23, because they need GitHub, the owner or live work (plan-and-build.md:66-67). A Hermes session runs them.
  - The owner answers OQ6-OQ9, OQ13 and OQ14 before PR1's build, and OQ1-OQ5, OQ10-OQ12 and OQ15 before PR2's. "All as recommended" is a complete answer.
- **Stop conditions** (stop and report to the owner instead of working around):
  - the issue-field GraphQL shape differs from the doc's verified mutations (`setIssueFieldValue`, `deleteIssueFieldValue`; doc :24, :34);
  - `Question` or its option `Waiting` is not readable in a configured repository when the migration starts (69-R3; only the owner can create it);
  - an item in an old option fits no rule of 69-R9 step 4. It is listed in the report, not guessed;
  - `dup_pending` is not empty when PR1 is deployed (KTD9);
  - the live skill differs from main before a PR (plan-and-build.md:172-173);
  - the Hermes plugin API differs from what this plan read (hooks, the Telegram handler factory). Stop before U18;
  - any product decision not covered by the doc or by an answered Open Question.
- **Who finishes and ships:**
  - The orchestrator builds the units.
  - A Hermes session runs the gates and opens each PR (U11, U22).
  - The owner merges with a merge commit, consents to the migration (19A) and does the phone test.
  - After each merge, the session deploys with `tools/deploy.sh` on the main checkout (U12, U23).
  - PR1 closes #69, #66, #65, #75 (P10A) and #100. PR2 closes #111, #112, #113, #114 and #73 (111-R6).
  - #70 is an umbrella. Its Status is computed from #111-#114, and closing it is the owner's decision (SKILL.md:80).

---

## Product Contract

### Summary

The owner's queue stops being a Status column. A flag replaces it: the user-level issue field `Question`, whose option `Waiting` means "waiting for the owner".
- **Status** shows the phase only: Backlog, Analyzed, Planned, Done.
- **Reject** becomes Next step Reject plus the flag.
- **Decide** goes. **Triage** asks for a full re-triage after an answer.

Every step parks the same way (#66): it writes a step record with a machine-checkable `## Decision`, sets the flag and leaves Status and Next step alone. The questioner (#70: #111-#114) then does the asking:
- it picks waiting issues, words their questions just in time and sends one series at a time over Telegram;
- it takes the owner's answers through a gateway plugin and records them on the issue as relayed comments, translated into the project's language;
- it clears the flag. It closes an issue only after a confirmed Reject;
- it only asks and records. The step does the work on the answers.

### Requirements

Every R-ID of the doc (:33-100), mapped to the units that deliver it.

#69 Status model

| R-ID | Requirement (short) | Units |
|---|---|---|
| 69-R1 | Status = phase only: Backlog, Analyzed, Planned, Done. The renames keep their ids. The old options are removed after the migration | U4, U9, U12 |
| 69-R2 | Flag = issue field `Question` with option `Waiting`. Set and clear never touch Status or Next step. Read through `issueFieldValues` | U1, U3 |
| 69-R3 | The field is looked up per repository at start. Where it is missing, triage "skips every flag write and every park for that repository and says so in its chat line; the other repositories go on". What "skips every park" means is asked as OQ13 | U3, U5, U12 |
| 69-R4 | Next step options without Decide, with Triage. A pure decision goes to Brainstorm, which ends in `## Decided` and the closing triage | U4, U6, U10 |
| 69-R5 | Reject = Next step Reject + script-built block + flag. Covers N14A, N15A, N16A and P5A | U5, U6, U7, U9 |
| 69-R6 | Outside ideas: Backlog + flag + Next step Triage + script-built block, with the N16A guard | U5, U6 |
| 69-R7 | Umbrellas take the least advanced phase and are never flagged. A hand-set flag is cleared and reported | U4, U12 |
| 69-R8 | The good-first-issue guard reads the flag. The `question` contradiction goes. The record shows the flag | U4, U5 |
| 69-R9 | Migration in the N13A order, with the cron paused while items move (P1A) | U9, U12 |
| 69-R10 | The documents describe the flag model, with no old names. PR1 part and PR2 part | U10, U21 |

#66 Park and resume

| R-ID | Requirement (short) | Units |
|---|---|---|
| 66-R1 | One park contract for every step, in every phase | U1, U5, U10 |
| 66-R2 | Machine-checkable `## Decision`, validated before the flag is set. A block that does not parse is reported, not asked | U1, U5, U13 |
| 66-R3 | Saved state = the step record. A resumed step reads its newest record and the decisions after it | U1, U10 |
| 66-R4 | Answered = every question answered, or the owner's own comment, or a hand-cleared flag. Says who clears the flag, plus withdrawal | U1, U6, U16 |
| 66-R5 | No flag + a Next step = ordinary queue work. New questions start a new park round | U6, U10 |
| 66-R6 | Brainstorm rules: the resumed brainstorm works the answers in | U10 |
| 66-R7 | Step agents and the dispatcher skip flagged issues and umbrellas, and re-check "no sub-issues" just before taking one | U1, U10 |
| 66-R8 | The shared functions live in one place that triage, the questioner and the dispatcher import | U1, U2, U13 |

#111 Questioner core

| R-ID | Requirement (short) | Units |
|---|---|---|
| 111-R1 | Waiting issue = flagged open leaf with an unanswered `## Decision`. Unparsable ones are counted and named | U13, U15 |
| 111-R2 | No-agent cron script. State and lock shared with the plugin. The plugin stores and starts a background process; the cron finishes leftovers (P2A). Send record | U13, U15, U16, U18, U19, U21, U23 |
| 111-R3 | Sent once. Re-ask, later, and the living daily summary after 08:00 Prague (P13A) | U15 |
| 111-R4 | One series at a time. Order: started bundles, Priority, then age. Waiting-since from the timeline, with a fallback. Wording just in time | U13, U15 |
| 111-R5 | GitHub and the send record are the source, never chat history | U13, U15 |
| 111-R6 | Review findings reach the owner as an ordinary series. PR2 closes #73 with a note | U15, U21, U22 |

#112 Wording and Telegram format

| R-ID | Requirement (short) | Units |
|---|---|---|
| 112-R1 | The settled message form, buttons, living message and summary. Sonnet medium wording; opus medium for explain-more. Letters come from the document; ⭐ goes on the parsed recommendation | U14, U15, U19 |
| 112-R2 | Reject and outside-idea questions are script-built. Answer-side prompts never carry the issue's text | U14, U16, U18, U19 |
| 112-R3 | Only trusted step records. Links built by the script. Everything escaped | U14 |

#113 Gateway plugin

| R-ID | Requirement (short) | Units |
|---|---|---|
| 113-R1 | Plugin: callbacks, 👍, replies, free-text sorting and routing, the message-date rule, fast | U18, U19, U21, U23 |
| 113-R2 | Only allow-listed senders count | U16, U18, U20 |
| 113-R3 | New issue from free text, filed by the background process | U20 |

#114 Answer recording

| R-ID | Requirement (short) | Units |
|---|---|---|
| 114-R1 | One relayed comment per series: script-built skeleton plus the translated meaning, neutralised. No echo | U1, U16 |
| 114-R2 | Allow-listed answers count as the owner's | U16, U18 |
| 114-R3 | The flag is cleared after the last answer | U16 |
| 114-R4 | The owner's own comment or a hand-clear ends the series and withdraws its messages | U16 |
| 114-R5 | A confirmed Reject is closed as not planned after the record is written. A decline sets Next step Triage | U16, U17 |

#75, #65, #100

| R-ID | Requirement (short) | Units |
|---|---|---|
| 75-R1 | The exception to the closing hard rule: rule text in PR1, closing code in PR2 | U10, U11, U17 |
| 65-R1 | Owner questions are filed as Backlog issues, and triage gives them Brainstorm. Never created flagged | U4, U10 |
| 65-R2 | The `question`-label part is dropped | U4, U10 |
| 100-R1 | A relayed comment from the owner's account is his decision. With the skeleton it is trusted; without it, it is labelled "unverified form". Other accounts stay untrusted | U1, U8 |
| 100-R2 | Relayed comments never count as urgency words | U8 |

### Scope Boundaries

- Not in this bundle (doc :118-121):
  - the dispatcher (#110), which will import the contract module itself (N21A);
  - voice answers (#90, right after #70);
  - several solvers and conflicting answers;
  - #101 (model choice of demanding steps), #67 (planner column) and #50 (framework-neutral stage contracts).
- No Priority changes beyond wording. Milestones are untouched. Closing anything other than a confirmed Reject stays the owner's.
- The plan adds no feature beyond the R-IDs. Ideas that come up during the build become their own issues (plan-and-build.md:161-164).

### Success Criteria

The doc's criteria (:123-130) and where they are shown:

- No configured project has an old Status or Next step option, and no item lost a Status value: U9's `diff` in U12.
- A parked issue gets its first question within 15 minutes, exactly once. Every answer gesture records a relayed answer. The flag goes, and the step resumes: U15 and U16 tests, then the U23 phone test.
- With 50 simulated parked issues, the chat holds at most one living question message and one summary: a U15 test.
- A confirmed Reject closes the issue as not planned; a decline gets Next step Triage: U17 and U16 tests, then U23.
- Free text sorted as a new issue becomes a Backlog issue that triage picks up: a U20 test, then U23.
- Triage and the questioner read "waiting" and "answered" through the same functions: a U13 test that patches `flow_contract.settlement` and sees both callers change.

---

## Planning Contract

### Key Technical Decisions

KTD1. **One contract module.** `skills/roadmap-issue-flow/scripts/flow_contract.py` is stdlib only, with no module-level I/O and no path constants.
- Its GitHub writers take a `gql` callable, so the module never holds a token or a path.
- issue-triage.py and questioner.py load it by path from their own directory (`importlib.util.spec_from_file_location`), reusing `sys.modules["flow_contract"]` when it is already there. The migration tool loads it from the repo path, the way `tools/backfill-estimates.py:6-8` loads the triage script.
- `tools/deploy.sh` installs it as a real file next to the live triage script (U2).
- Why: 66-R8 needs one place. The scheduler accepts only real files under `~/.hermes/scripts` (AGENTS.md). A package would need `sys.path` changes in a cron script.

KTD2. **The `## Decision` grammar** is pinned, and SKILL.md shows it as the single example (U10):

```
## Decision

### Q1. How should the daily summary show waiting issues?
Settles: 111-R3
- (a) Counts only: one line and the re-ask button. **(recommended: stays one line at any volume)**
- (b) Counts plus up to five issue numbers.
```

- The section runs from the last `## Decision` heading of the comment to the next `## ` heading or the end.
- Questions are `### Q<n>.`, numbered 1..n in order.
- A `Settles:` line is required: R-IDs or `none`.
- An optional `Kind:` line (`reject`, `outside-idea`) appears only in script-built blocks.
- Options run `(a)`, `(b)`, ... consecutively; there must be at least two.
- Exactly one option per question carries `**(recommended: <reason>)**`.
- Every text is non-empty.
- `## Decided` (69-R4) is a different heading and is never parsed as a Decision.
- Model output cannot forge the heading: `neutralise` strips a leading `#` (issue-triage.py:1098-1111).

KTD3. **Script-built blocks live in the triage record.** The Reject and outside-idea blocks are the last section of the triage comment, after the `<sub>` changes line, which `render_full` places last today (issue-triage.py:1213-1234).
- The triage record is the triage step's step record, so the questioner reads it like any other.
- The fixed texts carry no outside text (112-R2).

KTD4. **Park write order:** record (with the block and the flag row), then the estimates comment and the ledger as today, then the flag, then Next step last. This extends today's rule that Next step is written last (`apply_full`, issue-triage.py:2392-2395).
- A park is *complete* when the board's Next step equals the record's Next step row and no `park_pending` entry exists in the state.
- Settlement is read only for complete parks, so a failed flag write can never look like a hand-clear.

KTD5. **Triage is a board option, not a model choice.** Only scripts set it: the settlement step and the migration. `rules()` never offers it, and `validate` refuses it.
- `wanted_mode` runs full mode for Next step Triage when the flag is empty and the newest triage record holds no Open script-built block.
- The re-triage writes a real Next step, so an issue leaves Triage after one round and cannot loop.

KTD6. **A repository without the field** keeps working without the flag (69-R3, N7A). This is the recommended option of OQ13; the literal option writes no park at all.
- Triage still writes the record with the block and the Next step (Reject or Triage), so an unapproved outside idea cannot flow on.
- It skips the flag write, and the flag row says `not set: issue field Question missing in <repo>`.
- A "not set" row never reads as a hand-clear. The chat line names the repository once a day.
- When the field appears, the next round sets the flag on those Open blocks.

KTD7. **Settlement comes from GitHub evidence only**, through `flow_contract.settlement`:
- relayed series from the owner's account that point to the record (answers by letter);
- the owner's own comment after the record (`owner_comment`, issue-triage.py:3082-3086);
- an empty flag on a complete park.

Timeline actors are not used: triage and the questioner act with the owner's token, so an actor cannot tell him from the automation.

KTD8. **Kept decisions.** When triage's own question is settled, the script writes a line into a new `### Owner decisions kept` section of the triage record. Every later triage record carries the section forward.
- A decline reads: "Reject declined on dd.mm.yyyy (link); not proposed again until the title or body changes (digest <12 hex>)". The digest is sha256 over the title and the body.
- An approval reads: "Outside idea approved on dd.mm.yyyy (link)".
- The N16A guards read these lines and the newest record's block. The model sees them in its context as script-built facts.

KTD9. **Duplicate memory moves from Status to the flag.**
- A `dup_pending` entry becomes `{originals, held, flagged}`.
- `left_reject` follows 69-R5.
- `unflag` clears the duplicate's flag when triage itself drops Reject.
- Old-shape entries cannot be converted, because their Status option is gone. So the runbook requires none at deploy, and `load_state` drops any it finds, with a notice.

KTD10. **Relayed records have one skeleton.** flow_contract renders it (the questioner uses this in PR2) and parses it (triage uses this in PR1, for #100).
- Marker `relayed` (`RELAYED_MARK`, issue-triage.py:2771).
- A header line `Answers to <link to the step record>`.
- One line per answer: `- Q<n> (<letter>) <option title> · Telegram · dd.mm.yyyy · sender <id>: <meaning>`.
- Only the meaning is model text, and it is neutralised (N18A).

KTD11. **The migration is a tested tool** (`tools/migrate-status-model.py`): dry run by default, `--apply` to write, with snapshot, rename, move, remove, diff and restore. The live steps become commands with reports, not hand edits on two boards.

KTD12. **Questioner processes.** `questioner.py` has two modes: cron mode, every 15 minutes, and `--process`, started by the plugin per event.
- Both take one state lock: blocking, with a 60 s timeout.
- The plugin never takes the lock. It writes one event file per press or message into `inbox/` (temp file plus rename). It reads `state.json`, which is always replaced atomically, as `save_state` does (issue-triage.py:3364-3370).
- Every cron round processes the inbox before and after its own work (P2A).
- Cron stdout is delivered verbatim, so the script prints only when something changed: an error, or a change in the set of unparsable decisions.

KTD13. **The Bot API is used only for writing**: sendMessage, editMessageText, deleteMessage and answerCallbackQuery, called with `urllib.request`.
- The gateway stays the only poller (doc :25).
- The bot token, the home channel and `TELEGRAM_ALLOWED_USERS` are parsed from `~/.hermes/.env`, and only those keys (owner-questions-telegram.md:140-153).
- Errors name only the method and the status. The token is never printed.

KTD14. **A thin plugin** at `hermes/plugins/codesigliere-questioner/` (`plugin.yaml` + `__init__.py` with `register(ctx)`). All its logic lives in pure functions that are tested without Hermes. It uses three entry points:
- a `CallbackQueryHandler` scoped with `pattern=r"^cq:"`, registered through `ctx.register_telegram_handler`. Core has a catch-all handler (hermes_cli/plugins_context.py:668-672), and plugin handlers are wired before core ones (plugins/platforms/telegram/adapter.py:2715, :2724-2743);
- `gateway_platform_event` for 👍 (hermes_cli/plugins.py:189-206);
- `pre_gateway_dispatch` for replies and free text. It runs before auth, and its result can skip the message or let it through (hermes_cli/plugins.py:142-145; gateway/run_inbound_hooks.py:74-110).

KTD15. **Free text is sorted inside `pre_gateway_dispatch`.** The skip-or-pass decision has to be made before Hermes sees the text.
- Haiku runs with a 20 s timeout, under the default 30 s hook-callback timeout (hermes_cli/plugins.py:243-245).
- Sorting happens only while something waits for the owner (OQ12). A reply to a question message needs no sort.
- The categories are those settled on #70: answer, follow-up, new issue, general chat and unclear. A re-ask request is added, because the settled summary form takes "ask me again" as text (owner-questions-telegram.md:110-117).
- The message date comes from `event.timestamp`, which the Telegram adapter fills from `message.date` (plugins/platforms/telegram/adapter.py:6439). It is compared with the living message's `date` or `edit_date` as returned by the Bot API, so both times are Telegram's.

KTD16. **Every model call** is `claude -p` with no tools (`--tools ""`), an empty temp cwd, `--max-budget-usd` and a JSON schema, like `ask_judge` (issue-triage.py:1068-1079).
- Models: wording sonnet medium, translation sonnet medium (P11A), sorting haiku, explain-more opus medium (P12B), new-issue text per OQ2.
- The questioner has its own daily cap (A5) and writes stats lines like triage's.

KTD17. **Callback data:**
- `cq:<series>:<q>:<x>`, where `<series>` is an 8-hex key from the send record, `<q>` the question number, and `<x>` an option letter, `l` (later) or `e` (explain);
- `cq:sum` (re-ask);
- `cq:new:<id>:y` and `cq:new:<id>:n` (new-issue preview).

All are well under Telegram's 64 bytes, and none carries issue text.

KTD18. **Project language per repository.** The triage config gets an optional `language` key, default English (N12A). `load_config` accepts it; today it allows only `product` and `labels` (issue-triage.py:270). No repository gets a value in this bundle unless the owner names one.

### High-Level Technical Design

```mermaid
flowchart TD
  S[Step or triage parks: record with Decision, flag, Next step unchanged] --> Q[questioner cron: select, order, word just in time, send]
  Q --> T[Telegram: one living message per series]
  T -->|button, thumbs up, reply, free text| P[gateway plugin: allow-list, sort, inbox file]
  P --> B[questioner --process: relayed record, next question]
  B -->|last answer| C[flag cleared; Reject decline or outside approval: Next step Triage]
  B -->|Reject confirmed| X[closed as not planned, after the record]
  G[owner on GitHub: own comment or hand-cleared flag] --> C
  C --> R[step resumes from its record, or triage re-triages]
```

Outcomes once a question is settled (KTD7). "First job" means whichever of triage and the questioner sees the settlement first. Every outcome is idempotent, so the second job finds nothing to do.

| Question | Evidence | Outcome | Who |
|---|---|---|---|
| Reject | relayed confirm letter | relayed answer first, then closed as not planned (75-R1) | questioner (PR2); a session in PR1 |
| Reject | relayed decline letter, or flag cleared by hand (N14A) | flag cleared, decline line (KTD8), Next step Triage | first job |
| Reject | owner's own comment after the record | flag cleared, Next step Triage; the re-triage reads his words (OQ8) | first job |
| Outside idea | relayed approve letter | flag cleared, approval line, Next step Triage | first job |
| Outside idea | relayed "close as not planned" | OQ7 | questioner |
| Outside idea | flag cleared by hand | OQ9 (recommended: approval) | first job |
| Outside idea | owner's own comment after the record | flag cleared, Next step Triage | first job |
| Step question | every question answered | flag cleared; Next step unchanged; the step resumes | questioner |
| Step question | own comment after the record | flag cleared; Next step unchanged | questioner |
| Step question | flag cleared by hand | series ended, messages withdrawn | questioner |

### Assumptions

These are bets made without dialogue. Each one is checked by the unit named.

- A1. The read shapes for issue fields (`repository.issueFields` and the single-select value fragment of `issueFieldValues`) are confirmed with one read-only query before U3 (plan-and-build.md:83-88). The mutations are the doc's verified ones.
- A2. A helper module kept as a real file next to the cron script is accepted. The scheduler rejects only symlinks that point outside (AGENTS.md). U12 step 5 checks this.
- A3. Open leaves with Next step Reject in any phase and without a block also get the block and the flag during migration. 69-R5 says every Reject carries the flag until settled.
- A4. What the script sets when the model proposes Reject again after a kept decline is a product choice. It is asked as OQ14; the build uses the recommended option until the owner answers.
- A5. The questioner has its own spend limits, calibrated in U22 (plan-and-build.md:106-114). They do not share triage's limits (issue-triage.py:107-113).
  - Daily cap: 2 USD.
  - Per call: wording 0.10, translation 0.05, sorting 0.02, explain 0.50, new-issue text 0.10 USD.
- A6. The reaction payload has no actor (plugins/platforms/telegram/adapter.py:2612-2641), and the gateway authorizes the reactor before hooks run (gateway/run_adapters.py:1690-1696). So 👍 counts only in the home-channel private chat, whose chat id is the owner's user id, and that id is re-checked against the allow-list.
- A7. The plugin is turned on through the `plugins.enabled` opt-in (hermes_cli/plugins.py) and a gateway restart, with the owner's consent. `tools/deploy.sh` only copies files.
- A8. The questioner's cron job is registered with the Hermes CLI from `hermes/cron/questioner.json`, the way `hermes/cron/issue-triage.json` was. `jobs.json` is never edited by hand.
- A9. How edited Telegram messages are treated is asked as OQ15.
- A10. How to read 69-R3's "skips every park" for a repository without the field is asked as OQ13. KTD6 is its recommended option.

### Risks and Dependencies

- **Gateway latency.** The haiku sort runs inside the hook. Mitigations:
  - a 20 s cap;
  - sorting only while a series is open (OQ12);
  - a failure asks back instead of guessing (OQ11).
  An exception in the hook is only logged and dispatch goes on (gateway/run_inbound_hooks.py:96-98), so the plugin catches everything itself.
- **Two writers on one issue** (triage and the questioner). Both write Next step last, read settlement through the same functions (66-R8) and are idempotent.
- **The live migration** is protected by a snapshot, dry runs, the paused cron, `restore` and a revert PR (runbook).
- **Public repositories.** Filed issues get a preview and a daily cap (OQ3, OQ4). Translations and issue texts are neutralised. Telegram HTML is escaped.
- **Secrets.** Only three `.env` keys are read, and none is ever printed. The safety tests (tests/test_triage_safety.py:58-135) reject any module path outside the test data.
- **Telegram limits.** Deleting works only within 48 h, so older messages fall back to a one-line "superseded" edit. Callback data is capped at 64 bytes and messages at 4096 characters.
- **Accepted risk.** Relayed comments fire the step-record trigger of change detection (issue-triage.py:3099-3117), so priority mode runs once per series. It never reads relayed text as urgency words (100-R2).
- **Dependencies.** PR2 waits for PR1's merge and the migration (P9A). #110 later imports flow_contract (N21A). #90 follows #70.

### Deferred

- To other issues: #110, #90, several solvers, #101, #67 and #50 (doc :120).
- To implementation, each settled by the unit with one read-only look:
  - the exact issue-field fragments (A1);
  - that the `cq:` prefix collides with no prefix handled by core's `_handle_callback_query` (plugins/platforms/telegram/adapter.py:2715);
  - the Hermes CLI commands for enabling the plugin and registering the cron job (A7, A8);
  - the cap calibration (A5).

---

## Implementation Units

| U | Title | PR | Member | Key files | Depends on | Model / effort | Minutes |
|---|---|---|---|---|---|---|---|
| U1 | Shared park contract module | PR1 | #66, #69, #100 | `flow_contract.py` (new), `tests/test_flow_contract.py` (new) | none | opus high | 150 |
| U2 | Deploy and drift guard for the module | PR1 | #66 | `tools/deploy.sh`, `tests/test_deploy.py`, `AGENTS.md` | U1 | opus high | 40 |
| U3 | Triage reads and writes the flag | PR1 | #69 | `issue-triage.py`, `tests/harness.py`, `tests/test_issue_field.py` (new) | U1 | opus high | 120 |
| U4 | Phases, Next step options, umbrellas, labels | PR1 | #69, #65 | `issue-triage.py`, six test files, `README.md` | U3 | opus high | 150 |
| U5 | Reject and outside-idea parks with N16A guards | PR1 | #69 | `issue-triage.py`, `tests/test_parks.py` (new) | U1, U3, U4 | opus max | 160 |
| U6 | Settlement of triage's questions, Triage re-triage | PR1 | #69, #66 | `issue-triage.py`, `tests/test_parks.py` | U5 | opus max | 110 |
| U7 | Duplicate memory on the flag | PR1 | #69 | `issue-triage.py`, `tests/test_duplicates.py` | U4, U6 | opus max | 140 |
| U8 | Triage reads relayed answers of the owner | PR1 | #100 | `issue-triage.py`, `tests/test_prompts.py`, `tests/test_priority.py` | U1 | opus high | 50 |
| U9 | Migration tool | PR1 | #69 | `tools/migrate-status-model.py` (new), `tests/test_migration.py` (new) | U1, U4, U5 | opus high | 130 |
| U10 | PR1 documents | PR1 | #69, #66, #75, #65 | `SKILL.md`, `flow.md`, `owner-questions-telegram.md`, `README.md`, `tests/test_doc_terms.py` (new) | U4, U5, U6, U7, U8 | opus high | 150 |
| U11 | PR1 gates and pull request | PR1 | all PR1 | none | U1-U10 | Hermes session | 150 |
| U12 | PR1 deploy and live migration | PR1 | #69 | live copies, both boards | U11 | Hermes session | 90 |
| U13 | Questioner core: selection, order, state | PR2 | #111 | `questioner.py` (new), `tests/test_questioner.py` (new) | U12 | opus high | 220 |
| U14 | Wording and Telegram rendering | PR2 | #112 | `questioner.py`, `tests/test_questioner_render.py` (new) | U13 | opus high | 200 |
| U15 | Series runner, Bot API, summary, re-ask | PR2 | #111 | `questioner.py`, `tests/test_questioner_series.py` (new) | U13, U14 | opus high | 230 |
| U16 | Answer recording and withdrawal | PR2 | #114 | `questioner.py`, `tests/test_questioner_answers.py` (new) | U13, U15 | opus max | 200 |
| U17 | Closing after a confirmed Reject | PR2 | #114 | `questioner.py`, `tests/test_questioner_answers.py` | U16 | opus high | 50 |
| U18 | Gateway plugin | PR2 | #113 | `hermes/plugins/codesigliere-questioner/` (new), `tests/test_questioner_plugin.py` (new) | U15, U16 | opus max | 260 |
| U19 | Explain more and follow-up questions | PR2 | #113 | `questioner.py`, `tests/test_questioner_render.py` | U14, U18 | opus high | 70 |
| U20 | New issue from free text | PR2 | #113 | `questioner.py`, `tests/test_questioner_new_issue.py` (new) | U18 | opus high | 130 |
| U21 | Deploy, cron job and PR2 documents | PR2 | #111, #113, #114 | `tools/deploy.sh`, `hermes/cron/questioner.json` (new), `owner-questions-telegram.md`, `SKILL.md`, `AGENTS.md` | U15-U20 | opus high | 150 |
| U22 | PR2 gates and pull request | PR2 | all PR2 | none | U13-U21 | Hermes session | 180 |
| U23 | PR2 deploy, plugin, phone test | PR2 | #113, #111 | live copies, gateway | U22 | Hermes session and owner | 90 |

**Build order**
- **PR1:** U1, U2, U3, U4, U5, U6, U7, U8, U9, U10 (orchestrator). U8 may run at any point after U1. Then U11 (gates, PR), the owner's merge, and U12 (deploy, migration).
- **PR2:** a new branch from main after U12. U13, U14, U15, U16, U17, U18, U19, U20, U21 (orchestrator). Then U22 (gates, PR), the owner's merge, and U23 (deploy, phone test).

**Model and effort** follow plan-and-build.md:43-46 (depth 1 and risk 1 → sonnet high; depth 3 and risk 3 → opus max; anything else → opus high). The depth and risk given per unit are this plan's expectation; the orchestrator's rater decides.

**Execution note for every unit:** write the unit's tests first and see them fail, then implement. Never touch `~/.hermes`. Stop with a question instead of guessing a product decision.

### PR1: Status model and park contract

### U1. Shared park contract module

- **Goal:** one place that defines "waiting", "answered", "park" and "clear". Triage imports it now; the questioner and the dispatcher import it later (66-R8).
- **Requirements:** 66-R1, 66-R2, 66-R3, 66-R4 (the functions), 66-R7 (the predicate), 66-R8, 69-R2 (field writers), 100-R1 (skeleton), 114-R1 (skeleton).
- **Dependencies:** none
- **Files:** `skills/roadmap-issue-flow/scripts/flow_contract.py` (new), `skills/roadmap-issue-flow/scripts/issue-triage.py` (the loader), `tests/test_flow_contract.py` (new), `tests/harness.py` (loads the module and registers it in `sys.modules`).
- **Approach:**
  1. Stdlib only, no I/O at import, no path constants (KTD1). The safety scan (tests/test_triage_safety.py:58-135) then has nothing to redirect.
     - Loader: issue-triage.py loads the module from `os.path.dirname(os.path.abspath(__file__))`, as KTD1 describes. The live script will find the live module (U2). The harness, which loads the script from the repo (tests/harness.py:32-35), finds the repo copy. Every later unit that calls the module from the triage script depends on this unit only.
  2. `parse_decision(body) -> (questions, errors)` implements the KTD2 grammar. Each error names the line and the broken rule: a number gap, a letter gap, fewer than two options, zero or several recommended options, or an empty text.
  3. `render_decision(questions)` is the inverse.
  4. `reject_block()` and `outside_idea_block()` build the fixed English texts with `Kind:` lines.
     - Reject: (a) close as not planned, (b) keep the issue (decline the Reject).
     - Outside idea: (a) approve for the flow, (b) close as not planned.
     - The recommended marker follows OQ6.
  5. `render_relayed(series)` and `parse_relayed(body)` handle the KTD10 skeleton. `parse_relayed` returns `None` when the skeleton does not parse, so callers can label the comment "unverified form" (N19A).
  6. `newest_step_record(comments, owner, marks)` returns the newest comment from the owner's account that carries a step marker and a `## Decision`. `answers_after(record, comments, owner)` returns the relayed series that point to that record and the owner's own comments after it. The owner predicate is today's `owner_comment` (issue-triage.py:3082-3086), moved here and re-exported. That predicate excludes every comment that starts with a marker, so relayed comments are never "own comments" by it.
  7. `settlement(decision, answers, own_comments, flag, park_complete)` returns `Open`, `Answered(letters)`, `OwnComment(id)`, `HandCleared` or `Unparsable` (66-R4, KTD7).
     - A relayed comment from the owner's account, after the record, whose skeleton does not parse or does not point to the record settles the series like his own comment: `OwnComment`. N19A says it is still his decision. Relayed answers written by hand before the skeleton existed, like those on ev3-cockpit#43 and #59 (doc :23), are read this way.
  8. `is_waiting(item)` is true when the flag is set and the item is not an umbrella. Step agents and the dispatcher use it for 66-R7.
  9. Field operations, each checking the mutation's result and raising on an error payload:
     - `set_flag(gql, issue_id, field_id, option_id)` uses `setIssueFieldValue` with `singleSelectOptionId`;
     - `clear_flag(gql, issue_id, field_id)` uses `deleteIssueFieldValue(input:{issueId, fieldId})`;
     - `flag_value(node)` reads `issueFieldValues` (A1).
- **Tests that must fail first:** `tests/test_flow_contract.py`:
  - A valid block parses: two questions, three options.
  - Each validation rule produces its error.
  - `neutralise` output that starts with `## Decision` yields no Decision.
  - The script-built blocks survive `parse_decision(render_decision(...))` unchanged.
  - `parse_relayed` accepts the skeleton and returns `None` without it.
  - `settlement`, one case each:
    - every question answered;
    - one answer missing;
    - own comment after the record;
    - own comment before it (ignored);
    - empty flag with `park_complete` (HandCleared) and without it (Open);
    - a relayed comment from another account (ignored);
    - a skeleton-less relayed comment from the owner after the record (`OwnComment`).
  - The flag writers send the verified mutation shapes and raise on an error payload.
  - The triage script loaded by the harness uses the repo copy of the module.
- **Verification:** the AGENTS.md checks. Then make `settlement` ignore `park_complete` and see a test fail.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 150 min (#66 105, #69 25, #100 20).

### U2. Deploy and drift guard for the module

- **Goal:** `flow_contract.py` becomes a live copy like the triage script: installed next to it and covered by the drift check.
- **Requirements:** 66-R8 (the one place must also exist live).
- **Dependencies:** U1
- **Files:** `tools/deploy.sh`, `tests/test_deploy.py`, `AGENTS.md` (live-copy table).
- **Approach:**
  1. In `tools/deploy.sh`:
     - a `contract_live` path next to `script_live` (:10);
     - the drift check (:38-39) also compares the module with the last deployed commit's copy, when that commit has one. A first deploy has none, handled like the configuration branch at :29-37;
     - installation through `.tmp` and `mv`, like the script (:50-51).
  2. AGENTS.md gets a new row in the live-copy table: `skills/roadmap-issue-flow/scripts/flow_contract.py` → `~/.hermes/scripts/flow_contract.py`, a real file for the same reason as the script.
- **Tests that must fail first:** in the world of `tests/test_deploy.py` (:33-39):
  - the module is installed;
  - a hand-changed live module is refused as drift;
  - the first deploy after a commit without the module passes.
- **Verification:** the AGENTS.md checks, including CI's `bash -n tools/deploy.sh`.
- **Model / effort:** depth 1, risk 2 → opus high.
- **Estimate:** 40 min (#66 40).

### U3. Triage reads and writes the flag

- **Goal:** triage knows each repository's `Question` field, reads every issue's flag, and writes the flag only where the field exists.
- **Requirements:** 69-R2, 69-R3.
- **Dependencies:** U1
- **Files:** issue-triage.py (`discover` :301-340, `FIELDS` :434-438, `LIST_Q` :440-448, `ISSUE_Q` :450-462, `project_fields` :468-475, `configure` :3456-3475), `tests/harness.py` (FakeGitHub :158-689), `tests/test_issue_field.py` (new).
- **Approach:**
  1. At start, one `repository{issueFields}` query per configured repository looks up `Question` and its option `Waiting` by name. Ids are never hard-coded; the doc's ids serve only as test data.
  2. A missing field or option maps that repository to `None`. The chat line names it once a day, and the other repositories go on (N7A, KTD6).
  3. `LIST_Q` and `ISSUE_Q` read `issueFieldValues`. Each issue summary gets `flag`: True, False, or None where the repository has no field.
  4. Writes go through `flow_contract.set_flag` and `clear_flag` with the run's `gql`. A dry run prints them like other writes.
  5. FakeGitHub gets:
     - per-repository issue fields;
     - `issueFieldValues` on issue nodes;
     - `_m_setIssueFieldValue` and `_m_deleteIssueFieldValue`, which change the value and append `IssueFieldAddedEvent` or `IssueFieldRemovedEvent` to a per-issue timeline. U13 reads that timeline.
- **Tests that must fail first:**
  - In a repository without the field: no flag write, one notice, and the other repository is triaged.
  - The flag is read from `issueFieldValues`.
  - The option is found by name even when the fake gives it a different id.
  - The mutation shapes are the verified ones.
- **Verification:** the AGENTS.md checks. The live read is checked in U12 step 5.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 120 min (#69 120).

### U4. Phases, Next step options, umbrellas and labels

- **Goal:** the script speaks the new model.
  - Phases: Backlog, Analyzed, Planned, Done.
  - Next step: Ideate, Brainstorm, Debug, Reject, Triage, Done.
  - Umbrellas take the least advanced phase and are never flagged.
- **Requirements:** 69-R1, 69-R4 (options and prompt), 69-R7, 69-R8 (guard and contradiction), 65-R1, 65-R2.
- **Dependencies:** U3
- **Files:**
  - issue-triage.py: constants :62-67, `REQUIRED_FIELDS` :79-80, `NEEDS_HUMAN_STEPS` :92, `ANALYSED_STATUSES` :164, `rules` :822-837, `plan_labels` :1464-1475, `label_contradictions` :1489-1501, `validate` :2935-2944, `umbrella_plan` :2949-2986, `run_umbrellas` :3012-3067;
  - `README.md:46-48`;
  - the old names in `tests/harness.py` (`STATUS`, `NEXT_STEPS` :109-110), `tests/test_duplicates.py`, `tests/test_priority.py`, `tests/test_triage_config.py`, `tests/test_triage_rounds.py` and `tests/test_prompts.py`.
- **Approach:**
  1. Constants:
     - `ANALYZED, PLANNED = "Analyzed", "Planned"`. `NEEDS_DECISION`, `REJECT_PROPOSED`, `READY` and `IN_PROGRESS` go.
     - `UMBRELLA_RANK = {BACKLOG: 1, ANALYZED: 2, PLANNED: 3, DONE: 4}`, and `RANK_STATUS` without rank 0.
     - `REQUIRED_FIELDS` requires the four phases and the six Next step options.
     - `ANALYSED_STATUSES = (ANALYZED, PLANNED)`.
     - `OPEN_STEPS` drops Decide.
  2. The model is never offered Triage (KTD5). `rules()` drops the Decide line (:832) and says that a choice between named options gets Brainstorm, which prepares the recommendation and parks (65-R1, 69-R4). `validate` refuses Decide and Triage. `NEEDS_HUMAN_STEPS` loses Decide.
  3. Umbrellas:
     - ranks use the new phases, and the all-done case (:2980-2982) gives Planned;
     - a flag set by hand on an umbrella is cleared and reported in the chat line (69-R7, N8A);
     - the skip condition (:3020-3022) reads the flag.
  4. Labels:
     - the good-first-issue guard (:1470) reads `issue["flag"]` instead of the two Statuses;
     - the `question` contradiction (:1499-1500) goes (N6A, 65-R2).
  5. README.md:46-48 lists the new required options.
  6. The tests take the new names. The write-order test changes in U5.
- **Tests that must fail first:**
  - Discovery refuses a board without Analyzed, Planned or Triage, and accepts one without Needs decision, Reject proposed or Decide.
  - An umbrella with Backlog and Planned children is Backlog. One with all children Done is Planned.
  - A hand-set flag on an umbrella is cleared and reported.
  - The model's Decide and Triage are refused.
  - Good-first-issue is not added while the flag is set.
  - No `question` contradiction appears.
- **Verification:** the AGENTS.md checks. A grep of the script and the tests finds no old Status name and no Decide as a step; the migration tool's old-option table in U9 is the only exception.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 150 min (#69 135, #65 15).

### U5. Reject and outside-idea parks with the N16A guards

- **Goal:** triage's own questions park on the issue (record with a script-built block, then the flag, then Next step last), and a settled decision is never asked again.
- **Requirements:** 69-R5 (park and N16A), 69-R6, 69-R8 (flag row), 69-R3 (no flag where the field is missing), 66-R1, 66-R2.
- **Dependencies:** U1, U3, U4
- **Files:** issue-triage.py (`OUTSIDE_IDEA_NOTE` :1191-1192, `render_full` :1213-1234, `publish` :1573-1589, `apply_full` :2336-2406, `save_state` and `load_state` for `park_pending`), `tests/test_triage_rounds.py` (:39-90), `tests/test_parks.py` (new).
- **Approach:**
  1. In `apply_full`, the Status moves at :2361-2365 go.
     - Next step Reject from the model, including a probable duplicate: Status stays; the record gets `reject_block()`; then the flag; Next step Reject last.
     - An outside idea (the condition at :2359): Status stays Backlog; the record gets `outside_idea_block()`; then the flag; Next step Triage last.
  2. The block is the record's last section (KTD3). The Decisions table gets a row: `Flag | Waiting (set by triage)`, or the KTD6 "not set" row.
  3. Writes follow KTD4. If the flag write fails, Next step is not written and a `park_pending` entry is saved. The next round retries the flag first.
  4. The N16A guards run before the model's result is applied, in the script:
     - **Reject:** if the newest triage record's Reject block is settled as declined, or a kept decline line (KTD8) has the current digest, the Reject path is not taken. The model's context shows the line. If the model still says Reject, the script sets what OQ14 decides.
     - **Outside idea:** if the block is settled as approved, or a kept approval line exists, the outside-idea path is not taken, the model's Next step applies, and the line is carried forward.
  5. Before the flag is set, the record's block is checked with `flow_contract.parse_decision` (66-R2). A failure is a script error: it is reported and no flag is set.
  6. `OUTSIDE_IDEA_NOTE` stops naming Needs decision. Its new text says the idea waits for the owner's approval (flag `Question`).
  7. Catch-up (KTD6, only under OQ13 (a)): in a repository whose field has appeared, an Open block whose flag row says "not set" gets the flag.
- **Tests that must fail first:**
  - The rewritten write-order test (tests/test_triage_rounds.py:39-90) expects record, estimates comment, ledger, Estimate, Priority, flag, then Next step last. Reject and outside ideas get no Status write.
  - A failed flag mutation leaves Next step unwritten, and the next round completes the park.
  - A declined Reject with an unchanged title and body is not proposed again. After a body edit it is.
  - An approved outside idea is not asked again.
  - In a repository without the field the record has the "not set" row, no flag is written, and a later round with the field sets the flag.
- **Verification:** the AGENTS.md checks. Drop the Reject guard and see a test fail.
- **Model / effort:** depth 3, risk 3 → opus max.
- **Estimate:** 160 min (#69 160).

### U6. Settlement of triage's own questions and the Triage re-triage

- **Goal:** triage notices when the owner has settled its Reject or outside-idea question and moves the issue on. Next step Triage runs exactly one full re-triage.
- **Requirements:** 66-R4 (triage's part, P4A), 66-R5, 69-R4 (Triage), 69-R5 (N14A; a decline leads to Triage), 69-R6.
- **Dependencies:** U5
- **Files:** issue-triage.py (`wanted_mode` :478-491, `fingerprint` :3099-3117, round order in `main` :3571-3579), `tests/test_parks.py`.
- **Approach:**
  1. `fingerprint` includes the flag value, so a hand-clear triggers a look. Relayed and own comments already change it.
  2. A new round step, `observe_parks`, runs after the umbrellas and before change detection. It looks at open leaves whose newest triage record holds a script-built block on a complete park (KTD4), and applies the outcome table of the design section:
     - **Reject.** A confirmation does nothing in PR1. A decline or a hand-clear clears the flag, writes the decline line and sets Next step Triage. An own comment clears the flag and sets Next step Triage (P4A, OQ8).
     - **Outside idea.** An approval or a hand-clear (OQ9) clears the flag, writes the approval line and sets Next step Triage. A "close" answer follows OQ7. An own comment clears the flag and sets Next step Triage.
     - Writes run in this order: record PATCH, flag clear, Next step last.
  3. `wanted_mode` handles Next step Triage as KTD5 says. Migrated Decide issues have no block, so they go to full mode at once, spread over days by the daily limit (N1A).
  4. Triage never clears a flag on a step's own question. That is the questioner's job (66-R4).
- **Tests that must fail first:**
  - One test per triage row of the outcome table.
  - A hand-clear while `park_pending` is set is not a decline.
  - Next step Triage with the flag set is skipped.
  - With a settled block, Triage runs full mode once, and the next round does nothing.
  - An own comment from before the record is ignored.
- **Verification:** the AGENTS.md checks. Remove the park-complete check and see a test fail.
- **Model / effort:** depth 3, risk 3 → opus max.
- **Estimate:** 110 min (#69 60, #66 50).

### U7. Duplicate memory on the flag

- **Goal:** the #39 duplicate machinery reads "taken out of Reject" from the owner's evidence instead of from the Status.
- **Requirements:** 69-R5 (N15A, P5A).
- **Dependencies:** U4, U6
- **Files:** issue-triage.py (`left_reject` :1642-1645, `own_rejections` :1655-1667, `flag_in_record` :2107-2150, `finish_flag` :2158-2172, `unflag_status` :2175-2183, `finish_flags` :2186-2223, `observe_flags` :2260-2307, `load_state` :3293-3335), `tests/test_duplicates.py`.
- **Approach:**
  1. `flag_in_record` no longer moves the Status (:2134-2136). The duplicate Reject parks as in U5. The pending entry becomes `{originals, held, flagged}` (:2137-2138) and is still saved before the record (:2143-2144).
  2. `left_reject(s, record)` returns true only on the owner's evidence (N15A):
     - (a) the board's Next step is not Reject while the newest triage record's row says Reject, a change triage did not write;
     - (b) U6 found his decline (OQ8 decides how an own comment counts);
     - (c) he cleared the flag of a duplicate Reject by hand (P5A).
  3. `unflag_status` becomes `unflag`. When triage itself drops Reject, it clears the flag it set, and the pair stays only marked. The unflag condition at :2203-2205 follows.
  4. `load_state` (:3317-3321) validates the new shape and drops old-shape entries with a notice (KTD9).
- **Tests that must fail first:**
  - The existing duplicate tests, restated in flag terms.
  - A hand-cleared duplicate Reject rejects the pair.
  - Triage's own drop of Reject does not.
  - The owner moving Next step away from Reject does.
  - An old-shape `dup_pending` entry is dropped with a notice.
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 3, risk 3 → opus max.
- **Estimate:** 140 min (#69 140).

### U8. Triage reads relayed answers of the owner's account

- **Goal:** a relayed comment from the owner's account is labelled as his decision in the context file. Relayed comments from other accounts stay untrusted.
- **Requirements:** 100-R1, 100-R2.
- **Dependencies:** U1
- **Files:** issue-triage.py (`describe_comment` :728-735, `write_context` :751-804, `priority_rules` :890-899), `tests/test_prompts.py`, `tests/test_priority.py`.
- **Approach:** `describe_comment(c, owner)` labels a comment as follows:
  - `relayed` marker + the owner's account + `flow_contract.parse_relayed` succeeds: "the owner's relayed decision (trusted)";
  - the same without the skeleton: "the owner's relayed decision (unverified form)" (N19A);
  - the marker on any other account: today's untrusted label.

  The Priority rule (:895) is unchanged.
- **Tests that must fail first:**
  - The three labels.
  - A relayed comment from another account stays untrusted.
  - "urgent" in a relayed comment does not raise Priority (100-R2).
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 1, risk 2 → opus high.
- **Estimate:** 50 min (#100 50).

### U9. Migration tool

- **Goal:** a tested, repeatable tool for 69-R9, with a snapshot and a rollback, so the live migration in U12 is a series of commands.
- **Requirements:** 69-R9, 69-R1, 69-R5 (every Reject carries the block and the flag, A3).
- **Dependencies:** U1, U4, U5
- **Files:** `tools/migrate-status-model.py` (new), `tests/test_migration.py` (new), `tests/harness.py` (FakeGitHub option-list mutation).
- **Approach:**
  1. Loads issue-triage.py and flow_contract.py by path, like `tools/backfill-estimates.py:6-8`. Uses the script's `gql`, configuration and project registry.
  2. Dry run by default; `--apply` writes. Snapshots and reports go under `~/.hermes/data/hermes-flow/migration-70/`, a path constant that the harness redirects.
  3. `snapshot` records:
     - the Status and Next step option lists of both projects, with every attribute: id, name, color, description. `DISCOVER_Q` (issue-triage.py:282-284) reads only ids and names, so the tool has its own query;
     - every item's Status, Next step, flag, repository, number and node ids;
     - the bodies of the triage records that `move` will edit.
  4. `rename`: Ready → Analyzed, In progress → Planned, and Next step Triage added. One `updateProjectV2Field` per field, passing the whole option list with ids (SKILL.md:98). It verifies afterwards that the ids are unchanged.
  5. `move` applies the runbook's step 4 rules to every item found in an old option at run time.
     - Per-item write order: record PATCH, flag, Status, Next step last.
     - Each item gets a report line.
     - It is idempotent: a second run finds nothing.
  6. `remove` drops Status Needs decision and Reject proposed, and Next step Decide, passing the whole option list with ids. It refuses while any item still holds one of them.
  7. `diff` compares the snapshot with now: every item still has a Status, and only expected changes appear. Its table goes to the owner.
  8. `restore` carries out the runbook's rollback recipe.
  9. Pace: one mutation per second. It stops at the first failed mutation and keeps the report so far.
- **Tests that must fail first:** every subcommand against FakeGitHub.
  - `rename` keeps the ids.
  - `move` sorts a fixture with one item per rule correctly:
    - a brainstorm answered by a skeleton-less relayed comment (like ev3-cockpit#43);
    - Reject proposed;
    - an outside idea;
    - another leaf with an Open block;
    - another leaf without one;
    - an umbrella;
    - a Decide issue;
    - a Backlog item with Next step Reject (A3).
  - `remove` refuses while an item holds an old option.
  - `restore` returns the fixture to the snapshot.
  - A dry run writes nothing.
- **Verification:** the AGENTS.md checks. Live dry runs come in U12.
- **Model / effort:** depth 2, risk 3 → opus high.
- **Estimate:** 130 min (#69 130).

### U10. PR1 documents

- **Goal:** the skill, the flow, the README and the questioner reference describe the flag model, the park contract, the new Next step options and the 75-R1 exception.
- **Requirements:** 69-R10 (PR1 part), 69-R4 (light brainstorm, `## Decided`), 66-R1, 66-R3, 66-R5, 66-R6, 66-R7, 75-R1 (rule text), 65-R1, 65-R2.
- **Dependencies:** U4, U5, U6, U7, U8
- **Files:**
  - `skills/roadmap-issue-flow/SKILL.md`: Statuses :29-36, Next step :45, umbrellas :47, Step 3 :53, owner questions :61, owner's decision :62, Human-in-the-loop :66, flow direction :68-75, hard rule :80, Using ce-* steps 4-5 :136-242, Environment facts :260-261;
  - `references/flow.md`: steps 3-6 :16-38, loops :84-88;
  - `references/owner-questions-telegram.md`: :3-6, :8-14, :50-55, :112;
  - `references/model-selection.md:10`, `:32` (Needs decision, Ready, Decide);
  - `references/plan-and-build.md:4`, `:25` (Ready, In progress);
  - `README.md:46-48`;
  - `AGENTS.md:47` ("the Ready gate" becomes the Analyzed phase, named the way SKILL.md names the gate after this unit);
  - the issue-triage.py docstring: :10, :27-29, :49;
  - `tests/test_doc_terms.py` (new).
  - A Grep for the old terms over `skills/roadmap-issue-flow/`, README.md, AGENTS.md and `hermes/` found them in exactly these files and the script. The script's own occurrences are U4's.
- **Approach:**
  1. SKILL.md gets one park-contract section (66-R1). It shows the KTD2 grammar as the single example, the write order, Status and Next step left unchanged, and one batch per step. Until PR2 ships, a session relays answers and clears the flag with the contract's functions.
  2. **Pure decisions:**
     - Next step Brainstorm; a light brainstorm compares the options and parks with its recommendation;
     - after the answers it writes `## Decided` and runs the closing triage (69-R4, N3A, N4A);
     - questions from a review or any other step are filed as ordinary Backlog issues, never already flagged (65-R1);
     - the `question` label part goes (65-R2).
  3. Resuming and taking work (66-R3, 66-R5, 66-R7): flagged issues and umbrellas are skipped, and "no sub-issues" is re-checked before an issue is taken. In the brainstorm rules (66-R6), the resumed brainstorm works the answers in, not the questioner.
  4. The hard rule (SKILL.md:80, and flow.md) gets the single exception of 75-R1: the questioner may close an issue as not planned after a Reject confirmed over Telegram by an allow-listed sender, only after the relayed answer is written, and only for Next step Reject. It is widened only if the owner answers OQ7 that way.
  5. owner-questions-telegram.md: every mention of Needs decision as a Status (header, "Which issues wait", the Context example, the summary count) becomes the flag.
  6. The script docstring describes the flag, Triage and the parks.
- **Tests that must fail first:** `tests/test_doc_terms.py` scans SKILL.md, `references/*.md`, README.md, AGENTS.md and the script docstring. It fails on Needs decision or Reject proposed used as a Status, Ready or In progress as current names, or Decide as a step. A short allow-list keeps clearly historical mentions ("removed 03.12.2026"). This keeps 69-R10 checked in CI from now on.
- **Verification:** the term test is green; ce-doc-review runs in U11.
- **Model / effort:** depth 1, risk 2 (the text of a hard rule) → opus high.
- **Estimate:** 150 min (#69 65, #66 45, #75 25, #65 15).

### U11. PR1 gates and pull request

- **Goal:** PR1 passes the owner's gates and is opened.
- **Requirements:** every PR1 R-ID (verification); 75-R1 (PR1 closes #75, P10A).
- **Dependencies:** U1, U2, U3, U4, U5, U6, U7, U8, U9, U10
- **Files:** none in the repo; reports go to the work dir.
- **Approach:**
  1. Gates as plan-and-build.md:123-173 describes:
     - ce-simplify-code, report-only, then the owner's decisions and the safe batch;
     - ce-code-review with two report-only subagents (correctness and reliability; security and adversarial). Fixes come with red tests;
     - ce-doc-review of SKILL.md, flow.md, README.md, owner-questions-telegram.md and AGENTS.md.
  2. Live dry runs cannot happen before the migration: the new script refuses boards that lack Analyzed, Planned and Triage. They run in U12 step 5 instead.
  3. Before the PR, the live skill must equal main (`diff -r`).
  4. The PR body has `Closes` lines for #69, #66, #65, #75 and #100, plus the migration runbook's link. CI must be green. The owner merges with a merge commit.
- **Tests that must fail first:** none (gates).
- **Verification:** CI is green, the reports are in the work dir, and no P1 is open.
- **Model / effort:** Hermes session. Its subagents follow plan-and-build.md (fix subagent: opus high).
- **Estimate:** 150 min (#69 90, #66 35, #100 15, #75 5, #65 5).

### U12. PR1 deploy and live migration

- **Goal:** the boards and the live script move to the new model in the 69-R9 order, with the cron paused while items move.
- **Requirements:** 69-R9, 69-R1, 69-R3 (preconditions), 69-R7 (umbrella recomputed).
- **Dependencies:** U11
- **Files:** none in the repo. Live: `~/.hermes/scripts/`, projects #3 and #4.
- **Approach:** the Migration Runbook below, with the owner's consent (19A).
- **Tests that must fail first:** none (live).
- **Verification:** `diff` is clean; the first rounds after resume recompute #5 and re-triage Triage issues without an error notice; no old option is left on either board.
- **Model / effort:** Hermes session.
- **Estimate:** 90 min (#69 90).

### PR2: Questioner

Waits on: U12 (PR1 merged, deployed and migrated).

Reason: P9A. PR2's branch starts from main after PR1's merge and the migration, so the questioner is built and tested on the deployed flag model and the migrated boards.

### U13. Questioner core: selection, order, state

- **Goal:** a no-agent script that finds the waiting issues, orders them, and keeps state that it shares safely with the plugin.
- **Requirements:** 111-R1, 111-R2 (state, lock, send record), 111-R4 (order, waiting-since), 111-R5, 66-R2 (unparsable blocks are not asked), 66-R8 (imports the contract).
- **Dependencies:** U12
- **Files:** `skills/roadmap-issue-flow/scripts/questioner.py` (new), `tests/test_questioner.py` (new), `tests/harness.py` (the `PATHS` tuple at :30 gains the questioner's paths; the module is registered as `sys.modules["issue_triage"]`, which today it is not, :32-35; FakeGitHub gains the `Bundle` field and timeline reads), issue-triage.py (`load_config` :244-277 accepts `language`, KTD18), `tests/test_triage_config.py`.
- **Approach:**
  1. Loads issue-triage.py and flow_contract.py from its own directory. The loader reuses `sys.modules` entries, so tests run against the harness copies. From the triage script it uses `gql`, `load_config`, the project registry, `claude`, `neutralise`, `finish_body` and `upsert_comment`.
  2. Paths are module constants redirected by the harness:
     - `~/.hermes/data/codesigliere/questioner/`: `state.json`, `inbox/`, `done/`, `log.jsonl`, model stats;
     - `~/.hermes/.env`, read for three keys only (KTD13). It lies outside `~/.hermes/data`, which `redirect()` refuses (tests/harness.py:44-48). The harness redirects `ENV_FILE` through one named exception for that exact path, pointing it at a temp file in the test data dir. A test proves that every other path outside `~/.hermes/data` is still refused.
  3. One lock, `fcntl.flock` `LOCK_EX`, blocking with a 60 s timeout, used by the cron round and by every `--process` run. State is written atomically (KTD12).
  4. Selection (111-R1):
     - open leaves of the configured projects with the flag set;
     - the newest step record from the owner's account with a marker and a `## Decision`, judged by `settlement`;
     - `Open` means waiting;
     - `Unparsable` is counted, named in the cron output when the set changes, and listed in the daily summary (N20A).
  5. Order (111-R4, P8A):
     - started bundles first: a `Bundle` value with a member in Analyzed or Planned;
     - then Priority;
     - then the longest waiting. Waiting-since is the `createdAt` of the newest `IssueFieldAddedEvent` or `IssueFieldChangedEvent` of `Question`. Without one, it is the time the questioner first saw the flag, kept in its state.
  6. Send record per question: issue, question fingerprint (sha256 of the question block), letters, Telegram message id, state (pending, sent, answered, superseded, withdrawn), waiting-since, and the Telegram time it was sent or edited in.
- **Tests that must fail first:**
  - Selection from a fixture:
    - flagged with an Open block;
    - flagged with an unparsable block;
    - a flagged umbrella (ignored);
    - unflagged (ignored);
    - answered (ignored).
  - The order with a started bundle, Priority and age.
  - Waiting-since from the event and from the fallback.
  - The lock times out.
  - The state is written atomically.
  - The safety scan covers the new paths.
  - Patching `flow_contract.settlement` changes both triage's and the questioner's result (66-R8).
  - `load_config` accepts `language` and still rejects other unknown keys.
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 220 min (#111 220).

### U14. Wording and Telegram rendering

- **Goal:** each question becomes one Telegram HTML message in the settled form, worded just before it is sent. Reject and outside-idea questions are built without a model.
- **Requirements:** 112-R1, 112-R2 (script-built questions), 112-R3.
- **Dependencies:** U13
- **Files:** `questioner.py` (wording and rendering), `tests/test_questioner_render.py` (new).
- **Approach:**
  1. Wording follows KTD16 and owner-questions-telegram.md:77-84.
     - Sonnet medium returns JSON: title, context, and options with letter, short, title, gist, pros and cons.
     - The input is the step record, fetched fresh from GitHub and accepted only from the owner's account with a marker (112-R3).
     - The model's own pick of a recommended option is ignored. ⭐ goes on the button of the letter parsed as recommended (N17A).
  2. The script requires exactly the parsed set of letters and sorts the options by letter (owner-questions-telegram.md:85-89). A mismatch counts as a failed wording, which is retried the next round and shown in the cron output.
  3. Rendering follows the template and the 30.11.2026 changes: keycap digits, the series header, no ⭐ in the option block, no pros and cons count line.
     - Every text from an issue or a model is escaped.
     - Links are built only from validated keys.
     - The message is capped below 4096 characters.
  4. Script-built Reject and outside-idea questions use the fixed texts. The only outside text is the issue title, escaped (112-R2).
  5. Buttons: the options, `⏸ Později` and `❔ Vysvětli víc`, with callback data per KTD17.
- **Tests that must fail first:**
  - A fixture renders with its HTML escaped, and an `<a href>` injected into a title stays inert.
  - A letter mismatch is refused.
  - ⭐ lands on the parsed letter when the model recommends another.
  - A Reject question makes no model call and shows only the escaped title.
  - Callback data stays within 64 bytes.
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 2, risk 3 → opus high.
- **Estimate:** 200 min (#112 200).

### U15. Series runner, Bot API, daily summary and re-ask

- **Goal:** one series in the chat at a time, each question sent once and moved along by edits, plus the living daily summary and the re-ask.
- **Requirements:** 111-R1 (unparsable decisions in the summary, N20A), 111-R2 (cron mode), 111-R3, 111-R4 (one series at a time), 111-R5, 111-R6, 112-R1 (living message and summary).
- **Dependencies:** U13, U14
- **Files:** `questioner.py`, `tests/test_questioner_series.py` (new).
- **Approach:**
  1. The Bot API client follows KTD13. HTML parse mode, `disable_notification` for the summary, and a fake client in tests.
  2. A cron round:
     - processes leftover inbox events (P2A);
     - checks the open series for settlement on GitHub (U16);
     - when no series is open, picks the first waiting issue by the order, words its first question and sends it as a new message, which notifies the owner;
     - processes the inbox again.
     `--dry-run` prints what it would send or write and touches nothing.
  3. After each answer, the living message is edited into the next question. After the last one, it becomes the closing line without buttons and is never touched again (owner-questions-telegram.md:65-76).
  4. `⏸ Později` moves the question behind the rest of the series.
  5. A changed fingerprint deletes the old copy, or edits it into a one-line "superseded" after 48 h, and sends the new one (111-R3).
  6. Daily summary: in the first round after 08:00 Europe/Prague (`zoneinfo`, P13A), delete yesterday's summary and send one silent line with the counts and the unparsable issues, plus one `🔁 Zeptej se znovu` button. Send nothing when nothing waits (owner-questions-telegram.md:98-119).
  7. A re-ask, by the `🔁` button or by text sorted as a re-ask (U18), deletes or supersedes earlier copies, then asks the pending questions one at a time, most important first. "Ask me about #39" asks only that issue's questions.
  8. #73 (111-R6): a review step's `## Decision` is an ordinary series. A test with a ce-doc-review record shows that no special path exists.
- **Tests that must fail first:**
  - The 50-issue simulation: at most one living message with buttons and one summary at any time, in the 111-R4 order.
  - A question is sent once across rounds.
  - A fingerprint change supersedes the old copy.
  - The summary time rule around 08:00 Prague, including a date when daylight saving time changes.
  - A re-ask deletes the earlier copies.
  - A Bot API error loses no state.
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 230 min (#111 230).

### U16. Answer recording and withdrawal

- **Goal:** every answer becomes one relayed record on the issue, translated into the project's language. The flag is cleared after the last answer. An answer on GitHub or a hand-clear withdraws the Telegram messages.
- **Requirements:** 114-R1, 114-R2, 114-R3, 114-R4, 114-R5 (decline), 66-R4 (the questioner's part, P4A), 112-R2 (answer-side prompts), 111-R2 (`--process`), 113-R2 (re-check before writing).
- **Dependencies:** U13, U15
- **Files:** `questioner.py` (`--process` mode and recording), `tests/test_questioner_answers.py` (new).
- **Approach:**
  1. `--process` takes the lock, consumes the `inbox/` events in order (moving each to `done/` when finished), does what each event needs, and exits.
  2. Before any GitHub write, every event's sender id is re-checked against `TELEGRAM_ALLOWED_USERS` (114-R2, 113-R2).
  3. A button or 👍 is recorded by the script from the parsed option's letter and title, with no model call.
  4. Free text (a reply, or text sorted as an answer):
     - one sonnet medium call returns JSON `{translation, letter | "unclear"}` in the repository's `language`;
     - only a letter of the parsed Decision is accepted. Anything else asks back and records nothing;
     - the translation is neutralised (issue-triage.py:1098-1111);
     - for Reject, outside-idea and outside-thread questions, the prompt holds only the script-built texts and the owner's message (112-R2);
     - no echo is sent (P6B), and the original text is not kept (N11A).
  5. One relayed comment per series uses the KTD10 skeleton and is PATCHed per answer. The POST is never retried (`upsert_comment`, issue-triage.py:1366).
  6. After the last answer the flag is cleared (114-R3). A Reject decline or an outside approval also writes Next step Triage last (66-R4). A Reject confirmation goes to U17.
  7. Every round checks each open series. The owner's own comment after the record (P4A), or a flag cleared by hand, ends the series:
     - its messages are deleted or superseded (114-R4);
     - after his comment, the flag is cleared, and for a Reject or outside-idea question Next step Triage is set.
- **Tests that must fail first:**
  - A button, 👍 and free text all produce the same skeleton line.
  - `unclear` records nothing and asks back.
  - A forged letter is refused.
  - An event from a sender outside the allow-list writes nothing.
  - A canary in a Reject issue's body is absent from the translation prompt.
  - The flag is cleared only after the last answer.
  - An own comment and a hand-clear each withdraw the messages.
- **Verification:** the AGENTS.md checks. Remove the allow-list re-check and see a test fail.
- **Model / effort:** depth 3, risk 3 → opus max.
- **Estimate:** 200 min (#114 200).

### U17. Closing after a confirmed Reject

- **Goal:** a Reject confirmed over Telegram closes the issue as not planned, and only after the relayed answer is written.
- **Requirements:** 114-R5, 75-R1 (code).
- **Dependencies:** U16
- **Files:** `questioner.py`, `tests/test_questioner_answers.py`.
- **Approach:**
  1. The conditions: the parsed confirm letter of a script-built Reject block (by button, 👍 or free text, P3B), Next step Reject on the board, and an allow-listed sender.
  2. The order:
     - write the relayed answer and read it back;
     - close the issue as not planned, with a comment linking the answer;
     - clear the flag.
  3. A decline takes U16's path. OQ7 decides whether an outside idea answered "close as not planned" is closed too.
- **Tests that must fail first:**
  - A confirmation closes the issue only after the record exists, and the order is checked.
  - A failed record write closes nothing.
  - If Next step changed meanwhile, nothing is closed.
  - A decline never closes.
- **Verification:** the AGENTS.md checks. Close before writing the record and see the order test fail.
- **Model / effort:** depth 2, risk 3 → opus high.
- **Estimate:** 50 min (#114 50).

### U18. Gateway plugin

- **Goal:** the Hermes gateway quickly hands the questioner the owner's presses, 👍, replies and sorted free text, and passes everything else to Hermes unchanged.
- **Requirements:** 113-R1, 113-R2, 114-R2, 111-R2 (store, then start the background process), 112-R2 (sorting prompt).
- **Dependencies:** U15, U16
- **Files:** `hermes/plugins/codesigliere-questioner/plugin.yaml` (new), `hermes/plugins/codesigliere-questioner/__init__.py` (new), `tests/test_questioner_plugin.py` (new), `.github/workflows/ci.yml` and `AGENTS.md` Checks (py_compile also covers `hermes/plugins/*/*.py`).
- **Approach:**
  1. `register(ctx)` wires the three entry points of KTD14.
  2. **Presses:**
     - `answerCallbackQuery` at once;
     - `from_user.id` checked against the allow-list;
     - one inbox file;
     - `questioner.py --process` spawned detached (`start_new_session`) and never awaited.
  3. **👍** (`event_type == "reaction"`) counts only on the living message in the home-channel private chat (A6).
  4. **Messages** (`pre_gateway_dispatch`, which runs before auth):
     - not Telegram, not the home chat, or a sender outside the allow-list → return `None`, so normal dispatch and Hermes's own auth take over;
     - a reply to a send-record message id (`reply_to_message_id`, gateway/platforms/event.py:99) → inbox file and `skip`;
     - other text while something waits for the owner (OQ12) → the haiku sort (KTD15). Its prompt holds only the on-screen question's text and the owner's message;
     - an answer, a follow-up or a new issue → inbox file and `skip`;
     - general chat → `None`;
     - unclear, or a sort failure → ask back and `skip` (OQ11);
     - text older than the on-screen question (113-R1) counts as unclear;
     - text sorted as a re-ask ("ask me again", "ask me about #39"; owner-questions-telegram.md:110-117) → inbox file and `skip`. `--process` runs U15's re-ask, limited to that issue when a number is named;
     - forwarded messages follow OQ10, and edited messages follow OQ15.
  5. The plugin never logs message text. Any exception is logged as a warning, and the hook returns `None`.
- **Tests that must fail first:** each routing row above, with fake update and event objects.
  - A press from a sender outside the allow-list writes nothing.
  - A reaction in another chat is ignored.
  - A sort timeout asks back.
  - A late "ano" sent after the question changed counts as unclear.
  - The callback pattern matches only `cq:`.
- **Verification:** the AGENTS.md checks, including py_compile of the plugin.
- **Model / effort:** depth 3, risk 3 → opus max.
- **Estimate:** 260 min (#113 260).

### U19. Explain more and follow-up questions

- **Goal:** `❔ Vysvětli víc` and a follow-up text get a deeper explanation without blocking the gateway.
- **Requirements:** 112-R1 (opus medium with the whole step record, P12B), 113-R1 (follow-up), 112-R2 (outside threads get script-built text only), 111-R2.
- **Dependencies:** U14, U18
- **Files:** `questioner.py`, `tests/test_questioner_render.py`.
- **Approach:**
  1. The plugin only acknowledges the press.
  2. `--process` runs opus medium (KTD16) with the whole trusted step record and the question. For Reject and outside-idea questions it uses only the script-built texts.
  3. The escaped answer is sent as a reply to the living message, and the living message stays.
  4. A follow-up text ("reword", "dig deeper") takes the same path, with the owner's text as the question.
- **Tests that must fail first:**
  - An outside-thread prompt holds no issue text.
  - The explanation is escaped.
  - The cost cap is passed to the call.
  - The acknowledgement does not wait for the model.
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 70 min (#113 70).

### U20. New issue from free text

- **Goal:** free text sorted as "new issue" becomes a Backlog issue on the right project, safely.
- **Requirements:** 113-R3, 113-R2.
- **Dependencies:** U18
- **Files:** `questioner.py`, `tests/test_questioner_new_issue.py` (new).
- **Approach:** the defaults are the recommended options of OQ1-OQ5.
  1. The sender is re-checked against the allow-list.
  2. The repository is one of the configured ones only (OQ1).
  3. The title and body come from sonnet medium in the repository's language (OQ2), neutralised. The body has `## What`, `## Why` and a script-built `Source:` line (Telegram, dd.mm.yyyy, the allow-listed sender id).
  4. A preview with ✅ and ✖ comes before filing (OQ3).
  5. A daily cap applies (OQ4). There is no duplicate check (OQ5).
  6. Filing follows the skill's rule: create the issue, set the issue type, add the project item, set Product and Status Backlog. No Next step, Priority, Estimate or flag is set.
- **Tests that must fail first:**
  - A repository name the model invents is refused.
  - A body that forges `## Decision` or a marker is neutralised.
  - The cap stops the fourth issue of the day.
  - A sender outside the allow-list files nothing.
  - The filed issue has Product and Backlog and no Next step.
- **Verification:** the AGENTS.md checks, then the phone test in U23.
- **Model / effort:** depth 2, risk 3 → opus high.
- **Estimate:** 130 min (#113 130).

### U21. Deploy, cron job and PR2 documents

- **Goal:** everything PR2 adds becomes a deployed live copy, and the documents describe the questioner as built.
- **Requirements:** 111-R2 (deployed by `tools/deploy.sh`), 113-R1 (deployed by `tools/deploy.sh`), 69-R10 (PR2 part), 111-R6 (no separate scope confirmation).
- **Dependencies:** U15, U16, U17, U18, U19, U20
- **Files:** `tools/deploy.sh`, `tests/test_deploy.py`, `hermes/cron/questioner.json` (new), `AGENTS.md` (live-copy table), `skills/roadmap-issue-flow/references/owner-questions-telegram.md` (:90-93, :121-138, :140-153), `skills/roadmap-issue-flow/SKILL.md` (:61, :67).
- **Approach:**
  1. `tools/deploy.sh` installs `questioner.py` next to the triage script and the plugin directory to `~/.hermes/plugins/codesigliere-questioner/`, both with drift checks.
  2. The cron JSON copies `hermes/cron/issue-triage.json`: every 15 minutes, no agent, deliver to origin.
  3. The documents now say:
     - records hold the translated meaning, not the owner's verbatim words;
     - there is no echo;
     - free text counts for every kind of question;
     - new issues are filed from free text;
     - review findings arrive as an ordinary series;
     - forwarded messages are handled as OQ10 decides.
- **Tests that must fail first:**
  - deploy.sh installs and drift-checks both new live copies.
  - The term test from U10 stays green.
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 150 min (#111 60, #113 50, #114 40).

### U22. PR2 gates and pull request

- **Goal:** PR2 passes the owner's gates and is opened.
- **Requirements:** every PR2 R-ID (verification); 111-R6 (`Closes #73` with its note, N10A).
- **Dependencies:** U13, U14, U15, U16, U17, U18, U19, U20, U21
- **Files:** none in the repo; reports go to the work dir.
- **Approach:**
  1. The same gates as U11. ce-doc-review covers owner-questions-telegram.md, SKILL.md and AGENTS.md.
  2. Live dry runs: `questioner.py --dry-run` against the live boards prints the selection, the order and the rendered first question. Nothing is sent or written. The cost caps are calibrated here (A5).
  3. The PR body:
     - `Closes` lines for #111, #112, #113, #114 and #73;
     - the note on #73: review findings reach the owner as an ordinary series of the step that ran the review, and the separate scope confirmation is gone.
- **Tests that must fail first:** none (gates).
- **Verification:** CI is green and no P1 is open.
- **Model / effort:** Hermes session.
- **Estimate:** 180 min (#111 50, #112 30, #113 60, #114 40).

### U23. PR2 deploy, plugin and the owner's phone test

- **Goal:** the questioner runs live, and the owner sees the success criteria on his phone.
- **Requirements:** 113-R1 (live), 111-R2 (live), and the doc's success criteria :126-129.
- **Dependencies:** U22
- **Files:** none in the repo. Live: `~/.hermes/scripts/`, `~/.hermes/plugins/`, the cron job, the gateway.
- **Approach:**
  1. After the owner's merge:
     - run `tools/deploy.sh`;
     - enable the plugin and restart the gateway with the owner's consent (A7; owner-questions-telegram.md:162-171);
     - register the cron job (A8).
  2. The phone test:
     - a step parks a throwaway issue, and the first question arrives within 15 minutes, exactly once;
     - answers by button, 👍, reply and free text each show up in the relayed comment;
     - the flag is cleared and the closing line appears;
     - a Reject confirmation closes a throwaway issue (the owner's go-ahead);
     - a declined Reject gets Next step Triage;
     - "new issue" free text produces a preview and then a Backlog issue, which the next triage round picks up.
  3. Throwaway issues are closed with the owner's go-ahead.
- **Tests that must fail first:** none (live).
- **Verification:** the owner confirms each criterion. The first day's daily summary arrives after 08:00.
- **Model / effort:** Hermes session and the owner.
- **Estimate:** 90 min (#113 60, #111 30).

---

## Migration Runbook (PR1, U12)

This follows 69-R9 in the N13A order, and items move while the cron is paused (P1A).
- Commands run on the main checkout at the merged origin/main.
- Every `tools/migrate-status-model.py` command runs first without `--apply`, and its report is read before the `--apply` run.

0. **Preconditions.** Stop if any fails.
   - (a) PR1 is merged, and the owner consents in the session (19A) at a time when he can answer questions.
   - (b) `Question` with `Waiting` is readable in codesigliere, ev3-c and ev3-cockpit and on projects #3 and #4. One read-only query; the owner created it on 03.12.2026.
   - (c) `dup_pending` in `~/.hermes/data/issue-triage/state.json` is empty (KTD9). If it is not, let the rounds finish it first.
   - (d) `snapshot --apply` writes the snapshot (69-R9 step 0).
1. **Pause the triage cron** with `hermes cron pause`.
   - Check that the job shows as paused, and wait until no round holds the lock (issue-triage.py:3516).
   - Never use `hermes cron run` while paused: it resumes the job.
   - Repeat check 0(c) and run `snapshot --apply` again. A round between 0(d) and the pause can change both, and nothing changes on the boards after the pause, so this snapshot is the reference for `diff` and `restore`.
2. **Deploy** with `tools/deploy.sh`. A refusal is drift, which is a fault and goes to the owner. Until step 3 the new script refuses to run, because its required options are missing; that is harmless while paused.
3. **Rename** with `rename --apply`: Ready → Analyzed, In progress → Planned, Next step + Triage, on both projects. The ids are kept, and the old options stay for now.
4. **Move** with `move --apply`, with the cron still paused. It covers every item in an old option at this moment, not only those the doc named on 03.12.2026.
   - (a) Needs decision, with relayed answers after the newest step record, with or without the skeleton (ev3-cockpit#43 and #59, whose answers were relayed by hand; U1 step 7) → Backlog, Next step kept (Brainstorm), no flag (N2A).
   - (b) Reject proposed (ev3-cockpit#51) → Backlog, Next step Reject, the Reject block appended to the newest triage record, flag.
   - (c) Needs decision with the outside-idea note in its triage record → Backlog, Next step Triage, the outside-idea block, flag.
   - (d) Any other leaf in Needs decision → Backlog, Next step kept. It gets the flag only when its newest step record holds an Open `## Decision`; otherwise it is listed in the report.
   - (e) Umbrellas in Needs decision (ev3-cockpit#5) are not moved: the first round recomputes them (69-R9 step 5). They are listed in the report.
   - (f) Next step Decide (50 issues on 03.12.2026) → Next step Triage (N1A).
   - (g) Open leaves with Next step Reject and no block → the block and the flag (A3).
5. **Live dry run**, with the cron still paused: `python3 ~/.hermes/scripts/issue-triage.py --dry-run --only` on ev3-cockpit#51, one outside idea, two Triage issues and ev3-cockpit#5. Check that:
   - the Triage issues are picked for full mode;
   - flagged issues are skipped;
   - #5 is recomputed to a phase;
   - no write names an old option;
   - the module loads next to the script (A2).
6. **Resume the cron** with `hermes cron resume`, and watch the first rounds:
   - #5 is recomputed in the first round (umbrellas run early; issue-triage.py:3571-3579);
   - the Triage issues are re-triaged over the following days, within the daily limit.
7. **Remove the old options** with `remove --apply`: Status Needs decision and Reject proposed, Next step Decide, passing the whole option lists with ids. The tool refuses while any item still holds one, so #5 must have been recomputed first.
8. **Diff** with `diff`: no item lost a Status value, and only the expected changes appear. The table goes to the owner.

**What the live cron sees in between**
- Before step 1, the old script runs. It may keep writing old options until the pause; step 4 handles whatever is there by then.
- In steps 1-5 nothing runs. If the job runs anyway (a failed pause, or a `hermes cron run`):
  - between steps 2 and 3, the new script stops at discovery with an alert and writes nothing;
  - between steps 3 and 4, it may triage items that are still in old options. `move` re-reads the board and is idempotent, so it handles whatever is left.
- From step 6 on, the new script runs while the old and new options coexist. It never writes an old option, and after step 4 no item holds one.

**Rollback recipe**
- **Before step 3** (deployed, board untouched): pause the cron if it runs; open a revert PR, which the owner merges; run `tools/deploy.sh`; resume.
- **After step 3**, at any later point:
  1. Pause the cron.
  2. Run `restore --apply`, which:
     - re-creates any removed old options with their snapshot attributes (they get new ids, so items are set by name);
     - renames Analyzed → Ready and Planned → In progress (ids kept);
     - puts every item's Status and Next step back from the snapshot, and only then removes Triage;
     - clears the flags the migration set;
     - writes back the triage record bodies saved in the snapshot.
  3. Open a revert PR; the owner merges it; run `tools/deploy.sh`; resume.
  - Records that the new script wrote after step 6 keep their trailing `## Decision` block. The old script does not read it, so it is harmless.

---

## Verification Contract

- **Every unit:** its tests seen red first, then green. All AGENTS.md checks pass:
  - `ruff check .`;
  - `python3 -m py_compile skills/*/scripts/*.py tools/*.py`, plus `hermes/plugins/*/*.py` from U18 on;
  - `python3 -m unittest discover -s tests`;
  - CI's `bash -n tools/deploy.sh`.
- **Mutation checks** named in U1, U5, U6, U16 and U17. Each mutation is made from content saved in Python and restored in `finally`, never undone with `git checkout` (SKILL.md:102). A review's proof mutations use a temp copy (plan-and-build.md:154-159).
- **Gates for each PR**, in order:
  1. ce-simplify-code, report-only, with the owner deciding.
  2. ce-code-review: two report-only subagents, then a fix subagent with red tests.
  3. ce-doc-review of every changed document.
  4. Green CI.
  5. The live skill equals main.
  6. The owner merges.
  7. Deploy only with `tools/deploy.sh` on the main checkout, after the merge.
- **PR-specific gates:**
  - PR1 adds the migration with its dry run (runbook step 5) and the snapshot diff (step 8).
  - PR2 adds the questioner's live dry run (U22) and the owner's phone test (U23).
- **After each deploy:** watch the first rounds. A non-zero exit, an alert or an unexpected write stops the rollout and goes to the owner.

---

## Definition of Done

- **PR1:**
  - Every PR1 R-ID is covered by a test or by a document, and the term test (U10) is green.
  - Gates passed and CI is green.
  - The owner has merged it, and it is deployed.
  - The migration is done with a clean diff.
  - The first rounds ran without an error.
  - #69, #66, #65, #75 and #100 are closed by the merge.
- **PR2:**
  - Every PR2 R-ID is covered by a test.
  - Gates passed and CI is green.
  - The owner has merged it, and it is deployed.
  - The plugin is enabled and the cron job is registered.
  - The phone test passed every criterion in the doc (:126-129).
  - #111, #112, #113, #114 and #73 are closed by the merge. #70 stays for the owner.

---

## Estimates

Minutes on the owner's indicative scale.
- "Doc" is the requirements document's figure (:132-150).
- "Plan" is the sum of this plan's unit shares, including each PR's gates and live work.

| Member | Doc | Plan | Difference and reason |
|---|---|---|---|
| #69 | 640 | 1015 | +375. Four reasons. The duplicate machinery's Status-based memory (`left_reject`, `unflag_status`, the `dup_pending` shape and its state handling) is a unit of its own (U7, 140). The N16A guards, the kept decisions and the settlement step are new logic (U5, U6). The migration becomes a tested tool with snapshot and restore (U9, 130) plus 90 live. The harness has no issue fields yet (U3) |
| #66 | 320 | 275 | −45. The contract is a pure module whose writers take a `gql` callable, so it needs no fakes of its own. It is tested without the round harness |
| #65 | 40 | 35 | −5. Prompt line and rule text; the script part sits in U4 |
| #75 | 30 | 30 | 0. Rule text in PR1; the closing code is counted in #114 (U17) |
| #100 | 90 | 85 | −5. The skeleton parser is shared with #114 and is counted in U1 |
| PR1 total | 1120 | 1440 | +320 |
| #111 | 570 | 590 | +20. The `--process` inbox model of P2A, and the waiting-since fallback |
| #112 | 320 | 230 | −90. Wording reuses triage's `claude()` call and caps. The script-built blocks come from U1 (PR1); explain-more is counted in #113 (U19) |
| #113 | 620 | 630 | +10. The plugin's three entry points, the date rule and the new-issue preview |
| #114 | 290 | 330 | +40. Withdrawal on both settlement paths, the answer-side prompt limits of 112-R2, and the inbox processing |
| #70 (umbrella = #111 + #112 + #113 + #114) | 1800 | 1780 | −20 |
| PR2 total | 1815 | 1780 | −35. The doc's PR2 includes #73's 15 |
| Bundle total (PR1 + PR2) | 2935 | 3220 | +285 |

How #73 is counted, stated once: #73 is absorbed into #111. Its Estimate field stays 5 under the absorption rule (SKILL.md:203-210). Its only work, the `Closes #73` note, is inside #111's share of U22, and the 5 is added to no total above. #90 stays outside at its 240.

---

## Open Questions

Questions for the owner. Each lists its options and the recommended one, and names the units it gates. "All as recommended" lets every unit go ahead.

OQ1. Which repository receives an issue filed from free text (113-R3)?
- (a) The model picks from the configured repositories, given as a closed list. The script accepts only a configured key; anything else makes the preview ask. **(recommended: no repository name is ever taken from the text unchecked, and the preview shows the choice)**
- (b) Always codesigliere; triage or the owner moves it later.
- (c) The preview offers one button per configured repository.
- Gates U20.

OQ2. Language and model of the filed issue's text?
- (a) The repository's configured language (KTD18, default English), written by sonnet medium in the same kind of call as the translation. **(recommended: one rule for every text the questioner writes to GitHub)**
- (b) Always English, written by haiku.
- Gates U20.

OQ3. Confirm before filing, or tell after?
- (a) A preview with ✅ File / ✖ Discard. Nothing is filed without ✅. **(recommended: the repositories are public, so a mis-sorted private message must never be published)**
- (b) File at once, then send a notice with a link and a "close it" button.
- Gates U20.

OQ4. Daily cap on filed issues?
- (a) 3 per day. Beyond the cap the owner is told and nothing is filed. **(recommended: enough for real use; a sorting error cannot flood the board)**
- (b) 10 per day.
- Gates U20.

OQ5. Duplicate check when filing?
- (a) None. The next triage round's duplicate check (#39) handles duplicates. **(recommended: one check, in one place)**
- (b) Run the filing rule's search and show hits in the preview.
- Gates U20.

OQ6. Which option of a script-built question carries ⭐ and accepts 👍? 66-R2 requires exactly one.
- (a) Reject: "close as not planned". Outside idea: "approve for the flow". **(recommended: these are triage's own proposals, and 👍 confirms a proposal)**
- (b) Reject: "keep the issue". Outside idea: "close as not planned". The cautious side.
- Gates U1, U5, U14.

OQ7. What does the answer "close as not planned" to an outside idea do? 75-R1 lets the questioner close only a Reject.
- (a) The answer is recorded and the issue closed exactly like a confirmed Reject; U10 writes the hard-rule exception to cover it. **(recommended: the owner chose to close; asking a second Reject question about the same idea would repeat him)**
- (b) It is recorded, the flag cleared and Next step set to Reject without a new flag; a session closes the issue on the owner's word.
- Gates U6, U10, U17.

OQ8. Does the owner's own GitHub comment after a Reject count as a decline (N16A guard, N15A duplicate memory)?
- (a) Not by itself. The flag is cleared and Next step set to Triage, and the re-triage reads his words. If the re-triage drops Reject, that drop counts as his decline (kept decline line, rejected duplicate pair). If it keeps Reject, it asks again and cites his comment. **(recommended: a comment can confirm as well as decline, and only reading it tells which)**
- (b) Every own comment after a Reject counts as a decline at once.
- Gates U6, U7.

OQ9. What does a hand-cleared flag on an outside idea mean? N14A covers only Reject.
- (a) Approval: an approval line, Next step Triage, and no new question. **(recommended: 7A says a hand-clear settles the question, and clearing the flag reads as "let it in")**
- (b) Settled without a direction: Next step Triage, and the re-triage decides without asking again.
- Gates U6.

OQ10. How are forwarded Telegram messages handled?
- (a) Never as an answer. They are sorted only as a possible new issue, filed through the OQ3 preview with an `(outside author)` Source line. Otherwise they pass to Hermes. **(recommended: they are not the owner's words)**
- (b) The plugin ignores forwards and passes them to Hermes untouched.
- Gates U18, U20.

OQ11. What happens when the haiku sort fails or times out?
- (a) The text is treated as unclear: the owner is asked back, nothing is recorded, and nothing goes to Hermes. **(recommended: he sees at once that his text was not taken)**
- (b) The text passes to Hermes as general chat.
- Gates U18.

OQ12. When is free text sorted?
- (a) Only while something waits for the owner: a series is open, or questions are pending behind a daily summary. Otherwise every message goes to Hermes untouched. **(recommended: no sorting cost and no delay on ordinary chat when nothing waits; a text re-ask still works whenever there is something to re-ask; when nothing waits, Hermes itself can file an issue on request)**
- (b) Always, so a new issue can be filed from any message, at the cost of a sort and its delay on every message.
- Gates U18, U20.

OQ13. What does "skips every park" (69-R3) mean for a repository without the `Question` field?
- (a) Triage still writes the record with the script-built block and sets Next step (Reject, or Triage for an outside idea). It skips only the flag, and the record says "flag not set". When the field appears, the next round sets the flag on those open blocks. **(recommended: an outside idea cannot flow on unapproved, and nothing loops)**
- (b) Literal: there, the Reject and outside-idea paths write no block and no flag, and the model's Next step stands. An outside idea in that repository flows on without the owner's approval. A Reject stays as Next step Reject, with no question until the field exists.
- Gates U5 (KTD6).

OQ14. A re-triage proposes Reject again after the owner declined it, with the title and body unchanged. N16A forbids asking again. What does the script set?
- (a) Next step Brainstorm, with the reason in the record ("the owner declined the Reject; the brainstorm analyses the issue"). **(recommended: deterministic, stops the loop, and puts the analysis where a decline points)**
- (b) Next step Ideate.
- (c) Keep the Next step from before the Reject, or Brainstorm when there was none.
- Gates U5.

OQ15. Edited Telegram messages: the gateway forwards edits to plugins (`message_edited`, hermes_cli/plugins.py:189-206).
- (a) An edit is never an answer; the first text counts, and the owner can answer again. **(recommended: a recorded answer never changes silently, and a correction is simply a new answer)**
- (b) An edit of the last answered text, made before the next question is shown, replaces that answer in the relayed record.
- Gates U18.
