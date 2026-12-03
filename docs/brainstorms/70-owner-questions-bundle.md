# Requirements: owner's questions as a flag, parked steps and the Telegram questioner (bundle codesigliere#70)

Brainstorm 03.12.2026 (Codesigliere, ce-brainstorm, Deep, asynchronous). Bundle codesigliere#70: #69 (status model), #66 (step agents park and resume), #70 (questioner over Telegram, umbrella of #111 core, #112 wording, #113 gateway plugin, #114 answer recording), #75 (closing after a confirmed Reject), #65 (owner questions start in Backlog), #100 (triage reads relayed answers); #73 absorbed into #111. The draft at f9dc5af asked Q1-Q19; the owner answered them and a follow-up round on 03.12.2026 (relayed on #70: [answers](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7385053912), [follow-up](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7385546161); the same on #69 and #66). This version works those answers in; the second round of questions (N1-N…, asked in Czech) is listed under Open questions, and requirements that depend on them are marked `(pending Nn)`. Not yet document-reviewed as a final document: the review follows the second round (owner's flow, #66 comments of 29.11. and 30.11.2026).

Evidence: the three issues and all their comments; #111-#114, #75, #65, #100, #73, #90, #110, #101 (read-only); `skills/roadmap-issue-flow/SKILL.md`, `references/flow.md`, `references/owner-questions-telegram.md`, `scripts/issue-triage.py` and README.md on `bundle/70` at 2dba289 (= main); live project fields and items of projects #3 and #4 (read-only GraphQL, 03.12.2026); issue fields and labels of the configured repositories, and the GraphQL schema of issue fields (`IssueFieldCreateOrUpdateInput`, `IssueFieldAddedEvent`/`ChangedEvent`/`RemovedEvent`, read-only, 03.12.2026); ev3-cockpit#43, #51, #59 (read-only); `~/.hermes/config.yaml` (gateway and stt sections, secrets not read). Line numbers refer to 2dba289.

Goal: every decision only the owner can make reaches him once, on his phone, wherever the issue stands in the flow, and the step that asked resumes after his answer without anybody watching the board, also when the dispatcher (#110) starts producing questions for the whole backlog.

### Summary

The owner's decision of 03.12.2026 replaces the Status column **Needs decision** with a **flag** "waiting for the owner" that any step can set without the issue leaving its phase. The flag is the single-select **issue field `Question`** with one option `Waiting` (empty = nothing waiting), pinned to Bug, Feature and Task, created by the owner in the UI and added to both projects. Status shows the phase only: Backlog, **Analyzed** (renamed from Ready), **Planned** (renamed from In progress), Done. **Reject proposed** goes away: a Reject is Next step Reject + the flag. Next step **Decide** goes away; the new value **Triage** asks for a full re-triage after an answer, and a pure-decision issue gets Next step Brainstorm, which prepares the question and its recommendation.

#66 becomes one **park/resume contract** shared by every step, by triage, by the questioner and later by the dispatcher (#110): a step record with a `## Decision` section (questions, lettered options, recommendation) + the flag + Next step unchanged; the flag is cleared when the answers are recorded, and the step resumes from its record (by hand, later the dispatcher).

#70 is the **questioner**, split into four sub-issues: #111 a no-agent cron script (selection, order, send record, one series at a time, later, daily summary, re-ask; plus the review-findings series of absorbed #73), #112 wording (sonnet just before sending, Telegram HTML; Reject and outside ideas script-built), #113 a Hermes gateway plugin (buttons, 👍, replies, free-text sorting), #114 recording (allow-list, answers recorded translated into the project's language, flag cleared, Telegram withdrawn when settled on GitHub, closing after a confirmed Reject, #75). The questioner only asks and records; the step does the work on the answers.

Also in the bundle: #65 (questions start in Backlog; its `question`-label part replaced by the flag), #100 (triage reads relayed answers of the owner's account as his decisions). Outside: #90 (voice), right after #70; #110 (dispatcher) after the bundle.

### Problem frame

- Today the owner's queue is a Status column. Status is also the phase, so a step that needs him mid-phase (a gate finding in In progress, review questions after a brainstorm) has to throw the phase away, and the board then misreports where the issue stands. The owner removed the column for that reason (03.12.2026).
- `issue-triage.py` builds on the two Status options: constants `NEEDS_DECISION`, `REJECT_PROPOSED` (:62), the umbrella rank where a pending decision anywhere below wins (:65-66), the required options (:79), the outside-idea path Backlog -> Needs decision with `OUTSIDE_IDEA_NOTE` (:1191, :2360-2381), Backlog -> Reject proposed for Next step Reject (:2362-2363, :2136), the good-first-issue guard (:1470), the label contradiction for `question` vs Decide (:1499), and the duplicate machinery that reads "out of Reject" from the Status (`left_reject` :1642, `unflag_status` :2175, `dup_pending`). 58 test lines in 6 test files name these values. README.md:46-48 lists them as required options. The script already accepts Analyzed/Planned as analysed statuses (`ANALYSED_STATUSES` :164).
- Live state (03.12.2026): project #4 has no item in Needs decision or Reject proposed. Project #3 has ev3-cockpit#43 and #59 (Needs decision, Next step Brainstorm; both already have relayed answers of 03.12.2026 after their brainstorm records, so they wait for the brainstorm to resume, not for the owner), umbrella ev3-cockpit#5 (Needs decision, computed) and ev3-cockpit#51 (Reject proposed, Reject). 50 Backlog items carry Next step Decide (35 in #3, 15 in #4).
- Issue fields (03.12.2026): the user-level field `Bundle` (text) exists; `Question` does not exist yet. The automation token can read and set issue field values (`setIssueFieldValue` with `singleSelectOptionId`, clearing with `delete: true`; SKILL.md Project fields) but cannot create a field or add it to a project (needs the `user` scope). The schema has timeline events for issue fields (`IssueFieldAddedEvent`, `IssueFieldChangedEvent`, `IssueFieldRemovedEvent`, each with `actor` and `createdAt`); whether they are emitted for a user-level single-select field is not tested yet. The default label `question` was deleted by the owner in all three repositories on 03.12.2026 (it was on no issue).
- Nothing of the questioner exists. The owner settled its message form, buttons, summary, re-ask, recording and models on #70 (28.-30.11.2026, confirmed by him on 29.11.2026). Checked constraints: the Hermes gateway is the only allowed poller of the bot; buttons need a gateway plugin with its own CallbackQueryHandler; reactions reach plugins through `gateway_platform_event`; `hermes send` cannot add buttons or `disable_notification`.
- #66's 29.11.2026 decision gave the questioner the work after the answers (work them into the document, doc review, commit, closing triage). The owner replaced it on 03.12.2026 (answer 9A): the questioner only asks and records; the step resumes.
- Scale: #110 will run the next step of each backlog leaf (today ~170 Backlog leaves with a Next step across both projects). Each brainstorm asks several questions (the #39 draft had 7, then 6 review questions). Wording costs ~0.023 USD per question with sonnet medium (#70 blind test).

### Requirements

#### #69 Status model (flag instead of a column)

- 69-R1. Status shows only the phase: Backlog, Analyzed, Planned, Done. Ready is renamed to Analyzed and In progress to Planned in this bundle (option ids kept); Needs decision and Reject proposed are removed from both projects after migration (69-R9).
- 69-R2. "Waiting for the owner" is the issue field `Question` (single select, one option `Waiting`; empty = nothing waiting), user-level, pinned to Bug, Feature and Task, added to both projects. Any step may set it in any phase (Backlog, Analyzed, Planned); setting or clearing it never changes Status or Next step. The script sets it with `setIssueFieldValue` (`singleSelectOptionId` of `Waiting`) and clears it with `delete: true`; it reads it with the issue's `issueFieldValues`.
- 69-R3. The field is part of the configured setup like the required project options: at start the triage script looks up `Question` and its option `Waiting` by name per configured repository (`repository{issueFields}`); where it is missing it skips every flag write and every park for that repository and says so in its chat line (pending N7). It never creates the field; the owner creates it in the UI (Settings -> Planning -> Issue fields) and adds it to both projects.
- 69-R4. Next step keeps meaning "the step that runs next"; while the flag is set it names the step that resumes or the destination after the answer. Options: Ideate, Brainstorm, Debug, Reject, Triage, Done. **Decide is removed.** New value **Triage**: after the owner's answer a full re-triage sets the real Next step (outside idea approved, Reject declined, migrated Decide issues). A pure-decision issue (a choice between named options, e.g. a review question) gets Next step Brainstorm; the brainstorm prepares the question with options and a recommendation and parks (66-R1) (pending N3, N4).
- 69-R5. Reject: triage's Next step Reject (including a probable duplicate) sets the flag and leaves Status in its phase; there is no Reject proposed column. An issue with Next step Reject always carries the flag (triage re-sets it each round). Confirmed by the owner -> closed as not planned (over Telegram by the questioner, 114-R5; in a session by the session); declined -> Next step Triage and the flag cleared. "Taken out of Reject" for the duplicate memory (`left_reject`, `unflag_status`, `dup_pending`) is read from Next step alone: open, Next step neither Reject nor empty.
- 69-R6. Outside ideas: triage keeps Status Backlog, sets the flag and Next step Triage, and writes a script-built `## Decision` block into its record ("approve the idea for the flow / close as not planned"), so the questioner never invents a question. The P2 cap for outside threads stays as it is (it already applies in every Status, 02.12.2026).
- 69-R7. Umbrellas: Status = least advanced phase of the open sub-issues (rank Backlog < Analyzed < Planned < Done); umbrellas never carry the flag; triage clears one set by hand on an umbrella and reports it in its chat line (pending N8).
- 69-R8. Labels and records: the flag joins the conditions that exclude `good first issue` (the guard at :1470 reads the field, not a label); the `question` contradiction (:1499) is removed with Decide (pending N6); the triage record's Decisions table shows the flag when triage set it.
- 69-R9. Migration, done by the bundle session with the owner's consent (answer 19A), in this order: (1) the owner creates `Question` and adds it to both projects; (2) deploy the script that knows the field, Triage and the new names and no longer requires Needs decision, Reject proposed or Decide; (3) ev3-cockpit#43 and #59 -> Backlog, Next step Brainstorm, no flag (answers already recorded; pending N2); ev3-cockpit#51 -> Backlog + Next step Reject + flag; #5 is recomputed; (4) the 50 issues with Next step Decide are re-triaged (pending N1); (5) the Status options are renamed and reduced and Next step loses Decide and gains Triage, each with the whole option list passed with ids (`updateProjectV2Field`, SKILL.md Automation pitfalls), snapshot before and diff after.
- 69-R10. SKILL.md (Statuses, Hard rules on Next step, What counts as the owner's decision, Human-in-the-loop, owner questions, umbrellas, Step 3 triage, flow direction, Project fields), references/flow.md (steps 3-6, loops), README.md:46-48, references/owner-questions-telegram.md ("Which issues wait") and the script docstring describe the flag model and the Next step options without Decide; no text names Needs decision or Reject proposed as a Status, Ready or In progress as current names, or Decide as a step.

#### #66 Park and resume

- 66-R1. One park contract for every step (triage, ideation, brainstorm, debug, gates, planner, work; and the dispatcher's steps), in every phase: the step (a) writes its analysis so far and its questions into its own step record (marker per step, e.g. `brainstorm`), with a `## Decision` section of numbered questions, lettered options, the recommended option with its reason and the requirements each question settles; (b) sets the flag; (c) leaves Status and Next step unchanged. All questions it cannot settle go in one batch (owner's rule of 27.11.2026). With Decide gone, every parking step writes its own recommendation (follow-up answer 3A).
- 66-R2. The `## Decision` section has a machine-checkable shape (question number, option letters, exactly one recommended option per question), validated by the script before the flag is set; a section that does not parse is not parked but reported, so the questioner never guesses.
- 66-R3. Saved state = the step record on the issue (the host copy under `~/.hermes/data/<tool-repo>/<step>-<n>/` is only a cache). A resumed step finds its own newest record with `## Decision` and the owner decisions after it (SKILL.md, What counts as the owner's decision) and continues from them instead of starting over.
- 66-R4. Answered = every question of the newest `## Decision` has a recorded answer (relayed comment of the series), or the owner wrote his own comment after it (settles the whole series, answer 8A; what stays open is asked by the resumed step in a new round), or he cleared the flag by hand (settled; answer 7A). The questioner clears the flag after the last recorded answer of a series (answer 7A). Clearing the flag by hand or answering on GitHub withdraws the pending Telegram messages of that issue (114-R4).
- 66-R5. Resumption: an issue without the flag and with a Next step is ordinary queue work; the step agent (by hand today, the dispatcher of #110 later) takes it and works the answers in. Answers that raise new questions start a new park round (new `## Decision`, flag again).
- 66-R6. Brainstorm keeps the owner's rules of 29.-30.11.2026 except who works the answers in, which is now the resumed brainstorm, not the questioner (answer 9A): draft + questions on the issue, answers worked in, ce-doc-review on the final document, commit to `docs/brainstorms/` on the bundle branch, closing triage and Status Analyzed, the draft on the issue replaced by a link. An analysis is final after a brainstorm without questions or after a review without questions (30.11.2026).
- 66-R7. Taking an issue: a step agent and the dispatcher skip flagged issues and umbrellas and re-check "no sub-issues" just before taking one (owner, 27.11.2026).
- 66-R8. The shared functions (parse a `## Decision`, is waiting, answers after the decision, park, clear) live in one place in the repository that triage, the questioner and the dispatcher import, so the three cannot read the contract differently.

#### #70 Questioner (umbrella; requirements per sub-issue)

Mapping from the draft at f9dc5af: 70-R1 -> 111-R1; 70-R2 -> 111-R2 (cron, state) and 113-R1 (plugin); 70-R3 -> 112-R1, 113-R2; 70-R4 -> 111-R3; 70-R5 -> 111-R4; 70-R6 -> 114-R1, 114-R2; 70-R7 -> 114-R3; 70-R8 -> 111-R5, 114-R4; 70-R9 -> 112-R3; 70-R10 -> 114-R5.

##### #111 Questioner core (cron, selection, order, send record; absorbs #73)

- 111-R1. Waiting issue = open leaf with `Question = Waiting` and a newest step record whose `## Decision` has unanswered questions (66-R4). Flagged issues without a parsable `## Decision` are not turned into invented questions; they are counted and named in the cron output. Reject and outside ideas get script-built questions (69-R5, 69-R6, 112-R2).
- 111-R2. A no-agent Hermes cron script (every 15 min: select, have #112 word, send, daily summary, GitHub writes through #114), deployed from this repository by `tools/deploy.sh`. It shares a state file under `~/.hermes/data/codesigliere/questioner/` with the plugin (#113), written atomically under a lock; the record holds issue, question fingerprint, document option letters, Telegram message id, state and the waiting-since time (111-R4).
- 111-R3. Sent once: a question is sent again only on the owner's re-ask (`🔁 Zeptej se znovu`), or when its fingerprint changed (then the old copy is deleted or marked superseded). `⏸ Později` moves a question behind the rest of the series; the living daily summary (silent, previous one deleted, nothing when nothing waits) and the re-ask follow #70's settled form.
- 111-R4. Scale for #110: one series in the chat at a time; the order is started bundles first, then Priority, then the longest waiting; after a finished series the next one starts as a new message (answer 10A). Waiting-since = the time the field was set, from its timeline event (`IssueFieldAddedEvent`/`ChangedEvent` `createdAt`); when the event does not reach the timeline, the questioner keeps the time it first saw the flag in its own record (follow-up answer 1A; pending N9). Wording happens just before a question is sent, never at park time, so questions superseded before sending cost nothing; the daily summary only counts.
- 111-R5. GitHub stays the source: counts and selection come from GitHub and the send record, never chat history.
- 111-R6. Review findings (absorbed #73): the questions a ce-doc-review or code review leaves for the owner are an ordinary `## Decision` of the step that ran the review and reach him as an ordinary series; there is no separate scope confirmation any more (#66, 29.11.2026: the draft is not reviewed). #73 is closed by the bundle PR (pending N10).

##### #112 Wording and Telegram format

- 112-R1. Message form, buttons (`⏸ Později`, `❔ Vysvětli víc`), living message per series, closing line, daily summary, language order and models (sonnet medium for wording) as settled on #70 and in `references/owner-questions-telegram.md` (with the 30.11.2026 changes: no pros/cons count line, no ⭐ or recommendation line in the option block, ⭐ on the button only); option buttons map by the document's letter returned by the model and checked by the script, never by position (#70, 30.11.2026).
- 112-R2. Questions about Reject and outside ideas are built by the script without a model; outside text reaches the chat only as an escaped title; `Vysvětli víc` on an outside thread uses script-built text only.
- 112-R3. Security: questions are worded only from step records of the owner's account with a marker (trusted); links are built by the script from validated keys; every text from an issue or a model is escaped before the HTML template.

##### #113 Gateway plugin

- 113-R1. A Hermes gateway plugin (the gateway stays the single poller of the bot) takes callback buttons with its own prefixes, the 👍 reaction via `gateway_platform_event` (accepts the recommended option), replies to a question message and free text, which haiku sorts to a question of the open series; it hands each answer to #114 and answers fast (no long model runs in the gateway). Deployed from this repository by `tools/deploy.sh`.
- 113-R2. Only messages from allow-listed senders (`TELEGRAM_ALLOWED_USERS`) are taken as answers; anything else is ignored by the plugin.

##### #114 Answer recording

- 114-R1. Recording: one relayed comment per series (marker `relayed`), PATCHed per answer, with channel, date dd.mm.yyyy, the sender id checked against the allow-list, the document's option letter, and the owner's meaning **translated into the project's language** (mostly English), not a verbatim quote (follow-up answer of 03.12.2026; replaces the verbatim rule for the questioner's records only; pending N5, N11, N12). A button or 👍 answer is recorded from the document's option (letter and title) without a model.
- 114-R2. Only allow-listed senders count, and their answer counts as the owner's decision (answer 12A); several solvers and conflicting answers are a separate issue, not in this bundle.
- 114-R3. After the last answer of a series the questioner clears the flag and stops; the resumed step does the rest (answers 7A, 9A).
- 114-R4. An owner answer given directly on GitHub (his own comment after the `## Decision`) or the flag cleared by hand ends the series and withdraws its Telegram messages (answers 7A, 8A).
- 114-R5. Reject confirmed over Telegram by an allow-listed sender: the questioner records the relayed answer first and then closes the issue as not planned with a comment linking it (answer 13A, 75-R1). Declined: Next step Triage, flag cleared.

#### #75 Closing after a confirmed Reject

- 75-R1. The hard rule "close only on the owner's go-ahead given directly in the current session" gets one explicit exception in SKILL.md and flow.md: the questioner may close an issue as not planned after a Reject confirmed by an allow-listed sender over Telegram, only after the relayed answer is written, and only for Next step Reject (answer 13A).

#### #65 Owner questions start in Backlog

- 65-R1. Questions for the owner from a review or any other step are created as ordinary issues in Backlog; triage gives them Next step Brainstorm (it used to be Decide), and the brainstorm prepares the recommendation and parks (69-R4, 66-R1). Never created with the flag already set.
- 65-R2. The `question`-label part of #65 is dropped: the flag shows waiting issues instead, and the label no longer exists (answers 16A and follow-up 2B).

#### #100 Triage reads relayed answers

- 100-R1. `describe_comment` labels a comment with the `relayed` marker posted by the owner's account as the owner's relayed decision (trusted, SKILL.md What counts as the owner's decision (b)), not as model output; a `relayed` comment of any other account stays untrusted. A translated record (114-R1) counts like any relayed answer.
- 100-R2. The Priority rule stays: relayed comments still do not count as the owner's urgency words (46-R2a).

### Key decisions

- Status = phase only; a flag marks waiting for the owner; any step can set it without leaving the phase (user-directed, 03.12.2026).
- #69, #66, #70 are one bundle, #110 follows (user-directed, 03.12.2026).
- Flag = issue field `Question`, single select with `Waiting`, pinned to Bug/Feature/Task, created by the owner (answers 1C, 2C, follow-up 1A, 03.12.2026). Default label `question` deleted (follow-up 2B).
- Reject = Next step Reject + flag; Reject proposed goes (3A). Decide goes, Triage added; pure-decision issues go to Brainstorm; Decide issues re-triaged (4B, follow-up 3A).
- Outside ideas: Backlog + flag + Next step Triage, script-built question (5A). Umbrellas never flagged (6A). The questioner clears the flag; clearing by hand = settled (7A). An own GitHub comment settles the series (8A).
- The questioner only asks and records; the step resumes (9A, replaces 29.11.2026). One series at a time, ordered (10A).
- #70 split into #111-#114 (11B, follow-up 4A); only the allow-list answers in v1 (12A); #75 joins and the questioner closes a confirmed Reject (13A); same flag in later phases (14A); #90 outside, right after #70 (15A); #65 joins without its label part (16A); #73 absorbed, #100 joins (17A); Ready -> Analyzed and In progress -> Planned here (18A); the bundle session migrates with consent (19A).
- The questioner's records carry the owner's meaning translated into the project's language, not verbatim (03.12.2026).
- Message form, summary, re-ask, models as settled on #70 (28.-30.11.2026, confirmed 29.11.2026).
- Script-built questions for Reject and outside ideas, no model (agent inference: no outside text in a model prompt for the owner's channel, no cost).
- Wording just in time (agent inference, for #110's volume).

### Scope boundaries

- Not in this bundle: the dispatcher (#110); voice answers (#90, right after #70); several solvers per project, routing to them and conflicting answers (separate issue); the model choice of demanding steps (#101); the planner and its column (#67; the rename of Ready/In progress is done here); framework-neutral stage contracts (#50; 66-R1 is written framework-neutral so #50 can adopt it).
- No change to Priority rules beyond wording; milestones untouched; closing other than a confirmed Reject stays the owner's.

### Success criteria

- No configured project has a Status option Needs decision, Reject proposed, Ready or In progress, nor a Next step option Decide; every issue that waited in them before has its phase and, where it waits for the owner, the flag; no item lost a Status value (snapshot diff).
- A step run by hand parks an issue with one comment and the flag; within 15 minutes the first question arrives on the owner's phone in the settled form, exactly once; 👍, a button, a reply or free text records a relayed answer; after the last answer the flag is gone and the step resumes from its record without repeating its analysis.
- With 50 simulated parked issues (test), the chat holds at most one question message and one summary at any time, and the order follows 111-R4.
- A Reject confirmed by an allow-listed button closes the issue as not planned with a link to the relayed answer; a declined one gets Next step Triage and a re-triage.
- Triage, the questioner and a dispatcher stub read "waiting" and "answered" through the same functions (66-R8), covered by tests that fail without them.

### Estimate

Minutes of work (the owner's indicative complexity numbers, same scale as triage; not a promise).

| Issue | Earlier | New | Basis |
|---|---|---|---|
| #69 | 200 (triage), 480 (draft) | 600 | Script: statuses and new names, umbrella rank, outside-idea and Reject paths, duplicate memory read from Next step, Decide removed and Triage added, field lookup/read/set/clear through GraphQL instead of a label (~240); tests, 58 lines in 6 files plus new ones (~140); SKILL/flow/README/references incl. Decide removal (~70); migration: 3 items, 50 Decide re-triages watched, option rename/removal on two fields in two projects with snapshot (~90); gates share (~60). |
| #66 | 720 (triage), 300 (draft) | 320 | Shared contract functions on the field and the `## Decision` validator (~130); SKILL Human-in-the-loop and owner's decision text, Using ce-* steps 4-5, flow.md (~90); tests (~60); gates share (~40). |
| #111 | part of #70 | 570 | Cron script, state and lock, selection and order with waiting-since from the timeline and own-record fallback (~270); sending, living message, later, summary, re-ask, superseding (~200); review-findings series of #73 (~20); tests (~50); gates share (~30). |
| #112 | part of #70 | 320 | Wording JSON with document letters, rendering to Bot API HTML, letter check (~200); script-built Reject/outside questions (~50); tests (~40); gates share (~30). |
| #113 | part of #70 | 560 | Plugin: callbacks, 👍 via `gateway_platform_event`, replies, haiku sorting and routing, explain more, allow-list (~400); deploy (~40); tests (~30); owner's phone test of the whole flow (~60); gates share (~30). |
| #114 | part of #70 | 280 | Relayed comment per series, translation of free text, flag clearing, own-comment and hand-clear detection with withdrawal (~180); close after confirmed Reject (~30); tests (~40); gates share (~30). |
| #70 | 1800 (triage), 1650 (draft) | 1730 | Umbrella: sum of #111-#114. More than the draft: translated records, timeline/fallback for waiting-since, #73's series. |
| #75 | 60 | 30 | Rule text in the hard rule and flow.md; the close code is counted in #114. |
| #65 | 100 | 40 | Rule text (Backlog, Next step Brainstorm); the label part goes; script change counted in #69. |
| #100 | 120 | 90 | Design settled here (100-R1), no diagnosis needed: `describe_comment` change by author account (~30), tests (~30), gates and PR share (~30). |
| #73 | 90 | 15 | Absorbed into #111: note and closing via the bundle PR. |

Bundle total 2825 min (#69 600, #66 320, #70 1730, #75 30, #65 40, #100 90, #73 15). #90 stays outside at its 240.

### Open questions (second round, asked in Czech, list N1-N…)

Listed in `questions-2.md` of this brainstorm (host cache); every question the owner decides is asked, also where the answer seems to follow from his earlier decisions, with the reading of this document as the recommended option. N1 migration of the 50 Decide issues -> 69-R9. N2 ev3-cockpit#43, #59 without the flag -> 69-R9. N3 how the brainstorm prepares a pure decision -> 69-R4. N4 after a pure decision is answered -> 69-R4. N5 which model translates free text -> 114-R1. N6 `question` contradiction removed -> 69-R8. N7 missing field -> 69-R3. N8 flag on an umbrella -> 69-R7. N9 waiting-since source -> 111-R4. N10 closing #73 -> 111-R6. N11 original text kept with the translation -> 114-R1. N12 project's language -> 114-R1.
