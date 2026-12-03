# Requirements: owner's questions as a flag, parked steps and the Telegram questioner (bundle codesigliere#70)

Brainstorm 03.12.2026 (Codesigliere, ce-brainstorm, Deep, asynchronous). Bundle codesigliere#70 = #70 (questioner agent over Telegram), #69 (status model), #66 (step agents park and resume). Unreviewed draft with questions for the owner: requirements that depend on an answer are marked `(pending Qn)`; the questions are numbered Q1-Q19 in the separate owner list (Czech) and summarised under Open questions. The draft is NOT document-reviewed (owner's flow, #66 comment of 29.11.2026).

Evidence: the three issues and all their comments; #75, #90, #110, #101, #100, #73, #65 (read-only); `skills/roadmap-issue-flow/SKILL.md`, `references/flow.md`, `references/owner-questions-telegram.md`, `scripts/issue-triage.py` and README.md on `bundle/70` at 2dba289 (= main); live project fields and items of projects #3 and #4 (read-only GraphQL, 03.12.2026); labels of the three configured repositories; `~/.hermes/config.yaml` (gateway and stt sections, secrets not read). Line numbers refer to 2dba289.

Goal: every decision only the owner can make reaches him once, on his phone, wherever the issue stands in the flow, and the step that asked resumes after his answer without anybody watching the board, also when the dispatcher (#110) starts producing questions for the whole backlog.

### Summary

The owner's decision of 03.12.2026 (relayed on #69, #66 and #70) replaces the Status column **Needs decision** with a **flag** "waiting for the owner" that any step can set without the issue leaving its phase. Status shows the phase only (Backlog, Ready, In progress, Done). This draft proposes the flag as a repository **label** `needs-decision` (Q1, Q2), folds **Reject proposed** into the same model (Next step Reject + flag, Q3), keeps **Decide** as the step that prepares a question and adds the Next step value **Triage** (Q4).

#66 becomes one **park/resume contract** shared by every step agent, by triage, by the questioner and later by the dispatcher (#110): a step record with a `## Decision` section + the flag + Next step unchanged; the flag is cleared when the answers are recorded and the step resumes from its record.

#70 is the **questioner**: a no-agent cron script (selection, send record, daily summary) plus a Hermes gateway plugin (buttons, 👍, replies, free-text sorting), with the message form the owner already settled on #70. It records answers as relayed comments, clears the flag and leaves the work on the answers to the resumed step (Q9). It is built to stay calm when the dispatcher parks hundreds of issues: one series at a time, ordered, wording made only just before sending.

Proposed to join the bundle: #75 (the questioner closes a confirmed Reject), #100 (triage reads relayed answers as the owner's), #65 (question issues), #73 (absorbed). Not proposed: #90 (voice), which follows after #70.

### Problem frame

- Today the owner's queue is a Status column. Status is also the phase, so a step that needs him mid-phase (a gate finding in In progress, review questions after a brainstorm) has to throw the phase away, and the board then misreports where the issue stands. The owner removed the column for that reason (03.12.2026).
- `issue-triage.py` builds on the two Status options: constants `NEEDS_DECISION`, `REJECT_PROPOSED` (:62), the umbrella rank where a pending decision anywhere below wins (:65-66), the required options (:79), the outside-idea path Backlog -> Needs decision with `OUTSIDE_IDEA_NOTE` (:1191, :2360-2381), Backlog -> Reject proposed for Next step Reject (:2362-2363, :2136), the good-first-issue guard (:1470), the label contradiction for `question` vs Decide (:1499), and the duplicate machinery that reads "out of Reject" from the Status (`left_reject` :1642, `unflag_status` :2175, `dup_pending`). 58 test lines in 6 test files name these values. README.md:46-48 lists them as required options.
- Live state (03.12.2026): project #4 has no item in Needs decision or Reject proposed. Project #3 has ev3-cockpit#43 and #59 (Needs decision, Next step Brainstorm), umbrella ev3-cockpit#5 (Needs decision, computed) and ev3-cockpit#51 (Reject proposed, Reject). 50 Backlog items carry Next step Decide (35 in #3, 15 in #4).
- The repositories have no label for the flag yet. `question` exists in all three (GitHub default); `needs-prototype`, `needs-bakeoff` (and `needs-brick` in EVƎ) are the existing flag labels. Triage never creates a missing label (SKILL.md Hard rules).
- Nothing of the questioner exists. The owner settled its message form, buttons, summary, re-ask, recording and models on #70 (28.-30.11.2026, confirmed by him on 29.11.2026). Open there: several solvers and conflicting answers. Checked constraints: the Hermes gateway is the only allowed poller of the bot; buttons need a gateway plugin with its own CallbackQueryHandler; reactions reach plugins through `gateway_platform_event`; `hermes send` cannot add buttons or `disable_notification`.
- #66's 29.11.2026 decision gave the questioner the work after the answers (work them into the document, doc review, commit, closing triage). With #110 a generic dispatcher will run the steps; doing a step's work inside a Telegram plugin blocks the gateway and duplicates every step's logic (Q9).
- Scale: #110 will run the next step of each backlog leaf (today ~170 Backlog leaves with a Next step across both projects). Each brainstorm asks several questions (the #39 draft had 7, then 6 review questions). Wording costs ~0.023 USD per question with sonnet medium (#70 blind test).

### Requirements

#### #69 Status model (flag instead of a column)

- 69-R1. Status shows only the phase: Backlog, Ready, In progress, Done (Ready/In progress renamed to Analyzed/Planned if Q18 = A). The options Needs decision and Reject proposed are removed from both projects after migration (69-R9).
- 69-R2. "Waiting for the owner" is a flag independent of Status: the repository label `needs-decision` (pending Q1, Q2). Any step may set it in any phase; setting or clearing it never changes Status or Next step.
- 69-R3. The flag is part of the configured repository setup like the other triage labels: the triage script checks that it exists in every configured repository at start and skips park/flag writes for a repository without it, saying so in its chat line; it never creates it (pending Q19 for the one-off creation).
- 69-R4. Next step keeps meaning "the step that runs next". While the flag is set it names the step that resumes or the destination after the answer. New value **Triage**: after the owner's answer a full re-triage sets the real Next step (outside idea approved, Reject declined, a Decide answer that does not lead to Brainstorm). Decide stays as the step that prepares a question with a recommendation (pending Q4).
- 69-R5. Reject: triage's Next step Reject (including a probable duplicate) sets the flag and leaves Status in its phase; no Reject proposed column (pending Q3). An issue with Next step Reject always carries the flag (triage re-sets it each round). Confirmed by the owner -> closed as not planned (by whom: pending Q13); declined -> Next step Triage and the flag cleared. "Taken out of Reject" for the duplicate memory (`left_reject`, `unflag_status`, `dup_pending`) is read from Next step alone: open, Next step neither Reject nor empty.
- 69-R6. Outside ideas: triage keeps Status Backlog, sets the flag and Next step Triage, and writes a script-built `## Decision` block into its record ("approve the idea for the flow / close as not planned"), so the questioner never invents a question (pending Q5). The P2 cap for outside threads stays as it is (it already applies in every Status, 02.12.2026).
- 69-R7. Umbrellas: Status = least advanced phase of the open sub-issues (Backlog, Ready, In progress, Done rank); umbrellas never carry the flag, and triage removes one set by hand only by reporting it (pending Q6).
- 69-R8. Labels and records: `needs-decision` joins the labels that exclude `good first issue` (`NEEDS_HUMAN`); the `question` contradiction is rewritten for the new model (pending Q16); the triage record's Decisions table shows the flag when triage set it.
- 69-R9. Migration, in this order: deploy the script that no longer requires the two options and knows the flag; create the label in the three repositories; move ev3-cockpit#43 and #59 to Backlog + flag, #51 to Backlog + Next step Reject + flag (#5 is recomputed); then remove the options with the whole option list passed with ids (`updateProjectV2Field`, SKILL.md Automation pitfalls), snapshot before and diff after (pending Q19).
- 69-R10. SKILL.md (Statuses, Hard rules on Next step, owner questions, umbrellas, Step 3 triage, flow direction), references/flow.md (steps 3-6, loops), README.md:46-48, references/owner-questions-telegram.md ("Which issues wait") and the script docstring describe the flag model; no text names Needs decision or Reject proposed as a Status any more.

#### #66 Park and resume

- 66-R1. One park contract for every step (triage, ideation, brainstorm, decide, debug, gates, planner, work; and the dispatcher's steps): the step (a) writes its analysis so far and its questions into its own step record (marker per step, e.g. `brainstorm-decision`), with a `## Decision` section of numbered questions, lettered options, the recommended option and the requirements each question settles; (b) sets the flag; (c) leaves Status and Next step unchanged. All questions it cannot settle go in one batch (owner's rule of 27.11.2026).
- 66-R2. The `## Decision` section has a machine-checkable shape (question number, option letters, exactly one recommended option per question), validated by the script before the flag is set; a section that does not parse is not parked but reported, so the questioner never guesses.
- 66-R3. Saved state = the step record on the issue (the host copy under `~/.hermes/data/<tool-repo>/<step>-<n>/` is only a cache). A resumed step finds its own newest record with `## Decision` and the owner decisions after it (SKILL.md, What counts as the owner's decision) and continues from them instead of starting over.
- 66-R4. Answered = every question of the newest `## Decision` has a recorded answer (relayed comment of the series), or the owner wrote his own comment after it, or he removed the flag by hand. Then the flag is cleared (by whom: pending Q7; own comment covering the series: pending Q8). Removing the flag by hand withdraws the pending Telegram questions of that issue.
- 66-R5. Resumption: an issue without the flag and with a Next step is ordinary queue work; the step agent (by hand today, the dispatcher of #110 later) takes it and works the answers in. Answers that raise new questions start a new park round (new `## Decision`, flag again).
- 66-R6. Brainstorm keeps the owner's rules of 29.-30.11.2026 except who works the answers in (pending Q9): draft + questions on the issue, answers worked in, ce-doc-review on the final document, commit to `docs/brainstorms/` on the bundle branch, closing triage and Status Ready, the draft on the issue replaced by a link.
- 66-R7. Taking an issue: a step agent and the dispatcher skip flagged issues and umbrellas and re-check "no sub-issues" just before taking one (owner, 27.11.2026).
- 66-R8. The shared functions (parse a `## Decision`, is waiting, answers after the decision, park, clear) live in one place in the repository that triage, the questioner and the dispatcher import, so the three cannot read the contract differently.

#### #70 Questioner

- 70-R1. Waiting issue = open leaf with the flag and a newest step record whose `## Decision` has unanswered questions (66-R4). Flagged issues without a parsable `## Decision` are not turned into invented questions; they are counted and named in the cron output. Reject and outside ideas get script-built questions (69-R5, 69-R6), worded without a model.
- 70-R2. Architecture: a no-agent Hermes cron script (every 15 min: select, word, send, daily summary, GitHub writes) plus a Hermes gateway plugin for incoming updates (callback buttons with its own prefixes, the 👍 reaction via `gateway_platform_event`, replies to a question message, free text sorted by haiku). Both are deployed from this repository by `tools/deploy.sh`. They share a state file under `~/.hermes/data/codesigliere/questioner/` written atomically under a lock; the record holds issue, question fingerprint, document option letters, Telegram message id and state.
- 70-R3. Message form, buttons, `⏸ Později`, `❔ Vysvětli víc`, living message per series, closing line, daily summary with `🔁 Zeptej se znovu`, re-ask with superseding, language order and models (sonnet medium for wording, haiku for sorting) as settled on #70 and in `references/owner-questions-telegram.md`; option buttons map by the document's letter, never by position.
- 70-R4. Sent once: a question is sent again only on the owner's re-ask, or when its fingerprint changed (then the old copy is deleted or marked superseded).
- 70-R5. Scale for #110: one series in the chat at a time; the order is started bundles first, then Priority, then the longest waiting (time the flag was set, from the label event); after a finished series the next one starts as a new message (pending Q10). Wording happens just before a question is sent, never at park time, so questions superseded before sending cost nothing; the daily summary only counts.
- 70-R6. Recording: one relayed comment per series (marker `relayed`), PATCHed per answer, with channel, date dd.mm.yyyy, sender id checked against the allow-list and the document's option letter plus his own words. Only allow-listed senders (`TELEGRAM_ALLOWED_USERS`) count; several solvers and conflicting answers are out of scope (pending Q12).
- 70-R7. After the last answer of a series: the questioner clears the flag (pending Q7) and stops; the resumed step does the rest (pending Q9).
- 70-R8. GitHub stays the source: counts and selection come from GitHub and the send record, never chat history; an owner answer given directly on GitHub (own comment) ends the series and withdraws its Telegram messages (pending Q8).
- 70-R9. Security: questions are worded only from step records of the owner's account with a marker (trusted); outside text reaches the chat only as an escaped title; `Vysvětli víc` on an outside thread uses script-built text only; links are built by the script from validated keys; every text from an issue or a model is escaped before the HTML template.
- 70-R10. Reject confirmed over Telegram: the questioner records the relayed answer and then closes the issue as not planned with a comment linking it (pending Q13, #75).

### Key decisions

- Status = phase only; a flag marks waiting for the owner; any step can set it without leaving the phase (session-settled: user-directed, 03.12.2026).
- #69, #66, #70 are one bundle, #110 follows (session-settled: user-directed, 03.12.2026).
- Message form, summary, re-ask, models, recording as relayed answers (session-settled: user-directed, #70, 28.-30.11.2026, confirmed 29.11.2026).
- Flag as a label named `needs-decision` (agent inference, pending Q1, Q2): it is visible on the issue, in issue lists and on board cards, filterable in project views and in search across repositories, its timeline event gives who set it and since when (the order of 70-R5), labels fire webhooks where user projects have none, and it follows the existing flag pattern (`needs-prototype`). Costs: one label per repository, the board cannot group by it (filter view instead).
- The questioner only asks and records; the step resumes (agent inference, pending Q9): a gateway plugin must answer fast and must not run opus-length work, and every step kind would otherwise need its post-answer logic inside the questioner.
- Script-built questions for Reject and outside ideas, no model (agent inference: no outside text in a model prompt for the owner's channel, no cost).
- Wording just in time, one series at a time (agent inference, for #110's volume).

### Scope boundaries

- Not in this bundle: the dispatcher (#110); voice answers (#90, proposed to follow, Q15); several solvers per project, routing to them and conflicting answers (follow-up issue, Q12); the model choice of demanding steps (#101); the planner and its column (#67, except the rename if Q18 = A); framework-neutral stage contracts (#50; 66-R1 is written framework-neutral so #50 can adopt it).
- Proposed for the bundle (pending Q13, Q16, Q17): #75, #100, #65; #73 absorbed into #70 (Q17).
- No change to Priority rules beyond wording; milestones untouched; closing other than a confirmed Reject stays the owner's.

### Success criteria

- No configured project has a Status option Needs decision or Reject proposed; every issue that waited in them before carries the flag in its phase, and no item lost a Status value (snapshot diff).
- A step run by hand parks an issue with one comment and the flag; within 15 minutes the first question arrives on the owner's phone in the settled form, exactly once; 👍, a button, a reply or free text records a relayed answer; after the last answer the flag is gone and the step resumes from its record without repeating its analysis.
- With 50 simulated parked issues (test), the chat holds at most one question message and one summary at any time, and the order follows 70-R5.
- A Reject confirmed by an allow-listed button closes the issue as not planned with a link to the relayed answer (if Q13 = A); a declined one gets Next step Triage and a re-triage.
- Triage, the questioner and a dispatcher stub read "waiting" and "answered" through the same functions (66-R8), covered by tests that fail without them.

### Estimate

Minutes of work (the owner's indicative complexity numbers, same scale as triage; not a promise).

| Issue | Earlier | New | Basis |
|---|---|---|---|
| #69 | 200 (triage) | 480 | Script: statuses, umbrella rank, outside-idea and Reject paths, the duplicate memory read from Next step (`left_reject`, `unflag_status`, `dup_pending`), flag checks, Triage value (~200); tests, 58 lines in 6 files to rewrite plus new ones (~120); SKILL/flow/README/references (~60); migration of 4 items, label in 3 repos, option removal with snapshot (~40); share of gates/PR (~60). +40 if the rename (Q18) joins. |
| #66 | 720 (triage) | 300 | Shared contract functions and `## Decision` validator (~120); SKILL Human-in-the-loop, Using ce-* steps 4-5, flow.md (~80); tests (~60); gates share (~40). No ideation split needed: this brainstorm settles its design areas. |
| #70 | 1800 (triage) | 1650 | Cron script, state, selection and order (~250); wording JSON + rendering, letter mapping (~200); sending, living message, summary, re-ask, superseding (~200); gateway plugin: callbacks, reaction, replies, haiku sorting and routing, explain more (~400); recording, allow-list, flag clearing, own-comment detection (~150); Reject/outside questions and close (~80); tests (~150); deploy of the plugin (~40); owner's phone test (~60); gates/PR (~120). Less than triage's figure: no ideation, and the work on answers moves to the step (Q9). |
| #75 (proposed) | 60 | 30 | Rule text in the hard rule and flow.md; the close code is counted in #70. |
| #100 (proposed) | 120 | 120 | Triage's basis unchanged. |
| #65 (proposed) | 100 | 60 | Its `question`-label part shrinks or goes (Q16). |
| #73 (proposed) | 90 | 15 | Absorbed: note and closing via the bundle PR. |

Bundle core 2430 min; with all proposed members 2655 min. #90 stays outside at its 240.

### Open questions (asked in Czech, list Q1-Q19)

Q1 flag form (label / project field / issue field) -> 69-R2. Q2 label name -> 69-R2. Q3 Reject without its column -> 69-R5. Q4 Decide kept, Triage added -> 69-R4. Q5 outside ideas over Telegram -> 69-R6. Q6 umbrellas and the flag -> 69-R7. Q7 who clears the flag -> 66-R4, 70-R7. Q8 own GitHub comment ends the series -> 66-R4, 70-R8. Q9 questioner only asks, step resumes -> 66-R6, 70-R7. Q10 order and continuation of series -> 70-R5. Q11 #70 and #66 stay leaves (no split) -> Estimate. Q12 who may answer in v1 -> 70-R6. Q13 #75 and closing over Telegram -> 69-R5, 70-R10. Q14 flag in later phases set by gates -> 66-R1. Q15 #90 outside the bundle. Q16 #65 in the bundle -> 69-R8. Q17 #73 absorbed, #100 in the bundle. Q18 rename Ready/In progress now -> 69-R1. Q19 migration and label creation -> 69-R3, 69-R9.
