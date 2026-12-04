---
title: "Bundle codesigliere#70: owner's questions as a flag, parked steps and the Telegram questioner - Plan"
type: feat
date: 2026-12-03
origin: docs/brainstorms/70-owner-questions-bundle.md
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
planner: headless claude -p (opus, max effort) as plan B, merged in the session with five guards of the session plan A (owner's answer 1A, 03.12.2026)
plan: merged (B + A's guards)
---

# Plan: bundle codesigliere#70

Document metadata

- Origin: `docs/brainstorms/70-owner-questions-bundle.md` ("the doc"). Every owner decision in it is settled (N1-N23, P1-P16, the fourth round 1-22, the fifth round 1-9, the sixth round 1-6, and the plan assumptions A11 and A12, decided 1B and 2B) and is not re-opened here; the six points the fifth round left open were answered in the sixth round and the two assumptions by the owner, so no question is open.
- History: plan B (`docs/plans/bundle-70-b.md`, kept unchanged) was written by a headless `claude -p` (opus, max effort) for the owner's comparison (P16B) without reading the session plan A. The owner chose plan B as the base with five guards of plan A (fourth round 1A, [relayed on #70](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7392882827)):
  - G1, the decision stamp on `## Decision` (KTD2, U1): records are edited in place, so answers and own comments are matched by stamp, not by comment order or `createdAt`;
  - G2, the question fingerprint in the callback data (KTD17, U14, U16): a stale button never answers a newer question;
  - G3, link previews off and URLs/@mentions defused on every Telegram send and edit (KTD13, U14);
  - G4, a filing key for the new-issue path (U20): a crash between creating the issue and adding it to the project never files twice;
  - G5, transition tolerance (KTD19, U4): the new script tolerates items that still hold the old Status and Next step options during the migration.
  The answers to plan B's Open Questions (fourth round 7A-22A) replace its recommended defaults; where they differ (OQ4: no cap, 21C; OQ9: a hand-cleared outside idea is not approved, 10A) the text follows the answer. The fifth round (1A-9A, every recommended option, 04.12.2026, [relayed on #70](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7403436488)) settles the owner-level points of this plan's review and of the analysis' third review. The sixth round (1A-6A, every recommended option, 04.12.2026, [relayed on #70](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7403870230)) answers the six points the fifth round left open. The two readings of those answers this plan first stated as assumptions A11 and A12 were decided by the owner on 04.12.2026 (1B and 2B, [relayed on #70](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7404281271), [follow-up](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7404334939)). "Resolved Questions" at the end maps each.
- Code base: branch `bundle/70` at 74e46d2. Every `file:line` below was read there (the merge's own references were checked at b94f095; the code is unchanged since 2dba289 = main).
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
  - Every product question of plan B is answered (fourth round, see Resolved Questions). Nothing gates the build except the stop conditions below.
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
- it clears the flag. It closes an issue only after a confirmed Reject or an outside idea answered "close as not planned" (8A);
- it only asks and records. The step does the work on the answers.

### Requirements

Every R-ID of the doc (:33-100), mapped to the units that deliver it.

#69 Status model

| R-ID | Requirement (short) | Units |
|---|---|---|
| 69-R1 | Status = phase only: Backlog, Analyzed, Planned, Done. The renames keep their ids. The old options are removed after the migration | U4, U9, U12 |
| 69-R2 | Flag = issue field `Question` with option `Waiting`. Set and clear never touch Status or Next step. Read through `issueFieldValues` | U1, U3 |
| 69-R3 | The field is looked up per repository at start. Where it is missing, triage skips only the flag: its record, block and Next step are written, the flag row says "not set", and the flag is caught up when the field appears (12A). The other repositories go on | U3, U5, U12 |
| 69-R4 | Next step options without Decide, with Triage. A pure decision goes to Brainstorm, which ends in `## Decided` and the closing triage | U4, U6, U10 |
| 69-R5 | Reject = Next step Reject + script-built block (⭐ on "close", 7A) + flag. Covers N14A, N15A, N16A, P5A, the own-comment reading (9A) and a re-proposed Reject -> Brainstorm (11A), never for an unapproved outside idea, which gets the outside-idea question again (5th 1A); an idea not approved a second time keeps Next step Reject without the flag (6th 1A) | U1, U5, U6, U7, U9 |
| 69-R6 | Outside ideas, including a Source line `(outside author)` without a parent (5th 3A): Backlog + flag + Next step Triage + script-built block, with the N16A guard as refined. Approve -> approval line with a title-and-body digest, Triage; a changed text asks again (5th 6A); "close" -> closed (8A); hand-clear -> not approved, Next step Reject with its question (10A), and a declined Reject asks the outside-idea question again (5th 1A); own comment -> no approval, the re-triage asks again citing it (5th 2A); a second non-approval while a decline matches -> Next step Reject, no flag, no question, listed in the daily summary (6th 1A); a hand-clear is followed by one "neschváleno" line (6th 4A); every outside Bug needs approval, whoever filed it and however (6th 5A, 1B); steps check the approval digest before taking it (6th 6A) | U1, U5, U6, U9, U10, U15, U16, U17 |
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
| 66-R7 | Step agents and the dispatcher skip flagged issues and umbrellas, and re-check "no sub-issues" just before taking one. Before taking an approved outside idea they compare its approval digest; a mismatch: no start, Next step Triage (6th 6A) | U1, U10 |
| 66-R8 | The shared functions live in one place that triage, the questioner and the dispatcher import | U1, U2, U13 |

#111 Questioner core

| R-ID | Requirement (short) | Units |
|---|---|---|
| 111-R1 | Waiting issue = flagged open leaf with an unanswered `## Decision`. Unparsable ones are counted and named | U13, U15 |
| 111-R2 | No-agent cron script. State and lock shared with the plugin. The plugin stores and starts a background process; the cron finishes leftovers (P2A). Send record. Own spend caps (17A); a used-up day keeps buttons and 👍, answers a reply with the fixed sentence, passes other text to Hermes, drafts no new issue (5th 5A); a forward is stored for the next day with "Uloženo na zítra" (6th 2A), sorted by haiku the next day, and only an issue gets a preview; a non-issue gets one line with `Přesto založit` (2B); explain-more is refused with a button notice (6th 3A) | U13, U15, U16, U18, U19, U20, U21, U23 |
| 111-R3 | Sent once. Re-ask, later, and the living daily summary after 08:00 Prague (P13A); the summary lists ideas not approved a second time and is sent while any is listed (6th 1A) | U15 |
| 111-R4 | One series at a time. Order: started bundles, Priority, then age. Waiting-since from the timeline, with a fallback. Wording just in time | U13, U15 |
| 111-R5 | GitHub and the send record are the source, never chat history | U13, U15 |
| 111-R6 | Review findings reach the owner as an ordinary series. PR2 closes #73 with a note | U15, U21, U22 |

#112 Wording and Telegram format

| R-ID | Requirement (short) | Units |
|---|---|---|
| 112-R1 | The settled message form, buttons, living message and summary. Sonnet medium wording; opus medium for explain-more. Letters come from the document; ⭐ goes on the parsed recommendation. Reject and outside-idea series close with the outcome (5th 7A); after a 👍 the next question is a new silent message (5th 8A); a hand-cleared outside idea gets one "#N: neschváleno (příznak zrušen ručně)" line (6th 4A) | U14, U15, U16, U17, U19, U21 |
| 112-R2 | Reject and outside-idea questions are script-built. Answer-side prompts never carry the issue's text | U14, U16, U18, U19 |
| 112-R3 | Only trusted step records. Links built by the script. Everything escaped | U14 |

#113 Gateway plugin

| R-ID | Requirement (short) | Units |
|---|---|---|
| 113-R1 | Plugin: callbacks, 👍 (private chat only, every question of a series, 5th 8A), replies, free-text sorting only while something waits (16A) except forwards, which are always offered as new issues (5th 4A), sort failure = unclear (15A), forwards (13A) and edits (14A) never answer, the used-up day (5th 5A; a forward stored for the next day and sorted then, 6th 2A, 2B; explain-more refused on the button, 6th 3A), the message-date rule, fast | U15, U18, U19, U21, U23 |
| 113-R2 | Only allow-listed senders count | U16, U18, U20 |
| 113-R3 | New issue from free text, filed by the background process: configured repository (18A), preview before filing (19A), sonnet in the repository's language (20A), no daily cap (21C), no duplicate search (22A); forwards also with nothing waiting (5th 4A); none drafted on a used-up day, a shown preview still files on ✅ (5th 5A); a forward stored on such a day is sorted by haiku the next day and only an issue is drafted; a non-issue gets one line with `Přesto založit`, and without a press it is dropped within 7 days (6th 2A, 2B) | U18, U20, U21, U23 |

#114 Answer recording

| R-ID | Requirement (short) | Units |
|---|---|---|
| 114-R1 | One relayed comment per series: script-built skeleton plus the translated meaning, neutralised. No echo | U1, U16 |
| 114-R2 | Allow-listed answers count as the owner's | U16, U18 |
| 114-R3 | The flag is cleared after the last answer | U16 |
| 114-R4 | The owner's own comment or a hand-clear ends the series and withdraws its messages; a hand-cleared outside-idea question is followed by one "neschváleno" line (6th 4A) | U16 |
| 114-R5 | A confirmed Reject, or an outside idea answered "close" (8A), is closed as not planned after the record is written. A decline sets Next step Triage. The closing line names the outcome, after the close succeeded (5th 7A) | U15, U16, U17 |

#75, #65, #100

| R-ID | Requirement (short) | Units |
|---|---|---|
| 75-R1 | The exception to the closing hard rule (confirmed Reject, and an outside idea answered "close", 8A): rule text in PR1, closing code in PR2 | U10, U11, U17 |
| 65-R1 | Owner questions are filed as Backlog issues, and triage gives them Brainstorm. Never created flagged | U4, U10 |
| 65-R2 | The `question`-label part is dropped | U4, U10 |
| 100-R1 | A relayed comment from the owner's account is his decision. With the skeleton it is trusted; without it, it is labelled "unverified form". Other accounts stay untrusted | U1, U8 |
| 100-R2 | Relayed comments never count as urgency words | U8 |

### Scope Boundaries

- Not in this bundle (doc :120-123):
  - the dispatcher (#110), which will import the contract module itself (N21A);
  - voice answers (#90, right after #70);
  - several solvers and conflicting answers;
  - #101 (model choice of demanding steps), #67 (planner column) and #50 (framework-neutral stage contracts).
- No Priority changes beyond wording. Milestones are untouched. Closing anything other than a confirmed Reject or an outside idea answered "close as not planned" (8A) stays the owner's.
- The plan adds no feature beyond the R-IDs. Ideas that come up during the build become their own issues (plan-and-build.md:161-164).

### Success Criteria

The doc's criteria (:125-134) and where they are shown:

- No configured project has an old Status or Next step option, and no item lost a Status value: U9's `diff` in U12.
- A parked issue gets its first question within 15 minutes, exactly once. Every answer gesture records a relayed answer. The flag goes, and the step resumes: U15 and U16 tests, then the U23 phone test.
- With 50 simulated parked issues, the chat holds at most one living question message and one summary: a U15 test.
- A confirmed Reject closes the issue as not planned; a decline gets Next step Triage: U17 and U16 tests, then U23.
- Free text sorted as a new issue becomes a Backlog issue that triage picks up: a U20 test, then U23.
- A forwarded idea, also with nothing waiting, is filed only through the preview with `(outside author)`, and triage asks the outside-idea question for it; an outside idea reaches a step only after an approval whose digest matches (5th 1A-4A, 6A): U18, U20, U5 and U6 tests, then U23.
- 👍 answers the second and later questions of a series, and a Reject or outside-idea series ends with its outcome (5th 7A, 8A): U15, U16 and U17 tests, then U23.
- Every outside Bug, forwarded or filed by an outside account, gets the outside-idea question (1B); an idea not approved a second time keeps Next step Reject without the flag and is listed in the daily summary; a step never starts an approved idea whose text changed (6th 1A, 5A, 6A): U5, U6, U15 and U1 tests, the take rule in U10.
- A forward saved on a used-up day reaches the preview the next day only when haiku sorts it as an issue; otherwise the owner gets the one "Včerejší přeposlaná zpráva („<začátek textu>…“) nevypadá jako issue" line with `Přesto založit`, and without a press the saved text is gone within 7 days (2B): U20 and U18 tests, then U23.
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
- **Decision stamp (G1).** Records are edited in place (`upsert_comment`, issue-triage.py:1366; triage rewrites its record every full round), so neither comment order nor the comment's `createdAt` tells which answers belong to the decision now in the record.
  - Every script-built or helper-built block carries a hidden line right under the heading: `<!-- decision-stamp: <UTC ISO time> <12-hex fingerprint> -->`. The fingerprint is sha256 over the normalised questions, letters and option titles.
  - `render_decision` writes it. When a record is rewritten with an unchanged fingerprint while the earlier block is still Open, the old stamp is kept, so a rewrite never invalidates an answer already given. A block written after its predecessor was settled (Answered, OwnComment, HandCleared), or where no block was, always gets a fresh stamp time: the script-built Reject and outside-idea texts are fixed, so their fingerprint alone cannot tell a re-ask from the old question, and an old own comment must not settle the re-ask (that would loop: settle, Triage, re-ask, settle).
  - Relayed records name the full stamp (time and fingerprint) they answer (KTD10). Only a relayed series naming the current stamp counts; a well-formed series naming an older stamp is ignored. The owner's own comment, and a relayed comment of his without a parsable skeleton (N19A), count only when created after the stamp time.
  - Which record is "newest" is decided by the stamp time (fallback `lastEditedAt`, then `createdAt`), not by comment position: a triage record rewritten in place with a fresh Reject block (also a duplicate flagged into an existing record, `flag_in_record`) is newer than a later brainstorm record whose decision was answered.
  - A block written by an agent without a stamp (a brainstorm writing its record by hand) falls back to the comment's last edit time (`lastEditedAt`, else `createdAt`) and the fingerprint computed from the parsed block. SKILL.md (U10) tells parking steps to write the stamp with the contract's helper; the fallback keeps unstamped blocks safe, only stricter.

KTD3. **Script-built blocks live in the triage record.** The Reject and outside-idea blocks are the last section of the triage comment, after the `<sub>` changes line, which `render_full` places last today (issue-triage.py:1213-1234).
- The triage record is the triage step's step record, so the questioner reads it like any other.
- The fixed texts carry no outside text (112-R2).

KTD4. **Park write order:** record (with the block and the flag row), then the estimates comment and the ledger as today, then the flag, then Next step last. This extends today's rule that Next step is written last (`apply_full`, issue-triage.py:2392-2395).
- A park is *complete* when the board's Next step equals the record's Next step row and no `park_pending` entry exists in the state.
- Settlement is read only for complete parks, so a failed flag write can never look like a hand-clear.

KTD5. **Triage is a board option, not a model choice.** Only scripts set it: the settlement step and the migration. `rules()` never offers it, and `validate` refuses it.
- `wanted_mode` runs full mode for Next step Triage when the flag is empty and the newest triage record holds no Open script-built block.
- The re-triage writes a real Next step, so an issue leaves Triage after one round and cannot loop.

KTD6. **A repository without the field** keeps working without the flag (69-R3, N7A; owner's answer 12A).
- Triage still writes the record with the block and the Next step (Reject or Triage), so an unapproved outside idea cannot flow on.
- It skips the flag write, and the flag row says `not set: issue field Question missing in <repo>`.
- A "not set" row never reads as a hand-clear. The chat line names the repository once a day.
- When the field appears, the next round sets the flag on those Open blocks.

KTD7. **Settlement comes from GitHub evidence only**, through `flow_contract.settlement`:
- relayed series from the owner's account that point to the record and name its current stamp (answers by letter);
- the owner's own comment created after the decision's stamp time (`owner_comment`, issue-triage.py:3082-3086; KTD2);
- an empty flag on a complete park.

Timeline actors are not used: triage and the questioner act with the owner's token, so an actor cannot tell him from the automation.

KTD8. **Kept decisions.** When triage's own question is settled, the script writes a line into a new `### Owner decisions kept` section of the triage record. Every later triage record carries the section forward.
- A decline reads: "Reject declined on dd.mm.yyyy (link); not proposed again until the title or body changes (digest <32 hex>)". The digest is sha256 over the title and the body, computed by `flow_contract.text_digest`, so triage and the steps' take check (66-R7, 6th 6A) compute the same value.
- An approval reads: "Outside idea approved on dd.mm.yyyy (link); valid while the title and body are unchanged (digest <32 hex>)", with the same digest as a decline (5th 6A). An approval line whose digest no longer matches is carried forward marked "superseded by a change of the title or body" and approves nothing.
- The owner's own comment on an outside idea writes no line (5th 2A): it approves nothing, and the re-triage asks again.
- A non-approval reads: "Outside idea not approved on dd.mm.yyyy (flag cleared by hand); not taken into any step" (10A).
- A second non-approval while a kept decline still has the current digest (6th 1A) reads: "Outside idea not approved again on dd.mm.yyyy (flag cleared by hand) while the Reject decline holds (digest <32 hex>); left in Next step Reject without the flag for the owner to close by hand". Triage asks nothing more on such an issue, and the questioner's daily summary lists it (U15).
- After the owner's own comment on a Reject (9A), the re-triage that drops Reject writes a decline line citing his comment; that line counts as his decline for N16A and for the duplicate memory (KTD9).
- Whichever job settles a triage question (triage's `observe_parks` or the questioner) first PATCHes the triage record: the kept line for a decline, approval or non-approval, and the record's Next step row set to the value it will write, with the reason. Only then does it clear the flag and write Next step last. Board and record then agree, the park stays complete (KTD4), and `left_reject` never mistakes the settling write for the owner's own change (KTD9).
- The N16A guards read these lines and the newest record's block. The model sees them in its context as script-built facts. As refined by the fifth round, the outside-idea question is asked again only after the owner's own comment (2A), after a declined Reject of an unapproved idea (1A) and after a change of an approved idea's text (6A).

KTD9. **Duplicate memory moves from Status to the flag.**
- A `dup_pending` entry becomes `{originals, held, flagged}`.
- `left_reject` follows 69-R5.
- `unflag` clears the duplicate's flag when triage itself drops Reject.
- Old-shape entries cannot be converted, because their Status option is gone. So the runbook requires none at deploy, and `load_state` drops any it finds, with a notice.
- The owner's decline that rejects a pair (N15A) is a relayed decline, a hand-clear (P5A), his own change of Next step away from Reject, or a re-triage that drops Reject after his own comment (9A). Triage's own drop leaves the pair only marked, and a Next step that triage or the questioner wrote on settlement (KTD8: the record's row says so) is never his own change.

KTD10. **Relayed records have one skeleton.** flow_contract renders it (the questioner uses this in PR2) and parses it (triage uses this in PR1, for #100).
- Marker `relayed` (`RELAYED_MARK`, issue-triage.py:2771).
- A header line `Answers to <link to the step record>` with the decision's full stamp (time and fingerprint; G1, KTD2).
- One line per answer: `- Q<n> (<letter>) <option title> · Telegram · dd.mm.yyyy · sender <id>: <meaning>`.
- Only the meaning is model text, and it is neutralised (N18A).
- One relayed comment per series, never through `upsert_comment` (it PATCHes the newest comment with the marker, issue-triage.py:1366-1372, and `RELAYED_MARK` is one fixed marker, :2771, so a second series would overwrite the first). The send record keeps the comment id per series; when it is missing (first answer, or a crash after the POST), the questioner looks for the series' comment by `parse_relayed` matching the record link and the full stamp, PATCHes that id, and POSTs only when none matches.

KTD11. **The migration is a tested tool** (`tools/migrate-status-model.py`): dry run by default, `--apply` to write, with snapshot, rename, move, remove, diff and restore. The live steps become commands with reports, not hand edits on two boards.

KTD12. **Questioner processes.** `questioner.py` has two modes: cron mode, every 15 minutes, and `--process`, started by the plugin per event.
- Both take one state lock: blocking, with a 60 s timeout.
- The plugin never takes the lock. It writes one event file per press or message into `inbox/` (temp file plus rename). It reads `state.json`, which is always replaced atomically, as `save_state` does (issue-triage.py:3364-3370).
- Every cron round processes the inbox before and after its own work (P2A). A `--process` run re-lists `inbox/` after each event and exits only when it is empty, so an event written while a long call (explain, translation) holds the lock is still handled by that holder and does not wait for the cron.
- Every inbox event carries what was on screen when the plugin accepted it: series key, question number, question fingerprint and the Telegram message date. The recording side records an answer only if that question is still the open one; otherwise it asks back and records nothing (113-R1: a press, reply, 👍 or text accepted for Q1 never lands on Q2 after Q1 was answered by an earlier event).
- The inbox event schema (kind, sender id, payload, on-screen question, Telegram date) and the consumer loop (lock, read `inbox/` in order, move to `done/` after success, dispatch by kind) live in U13; U15, U16, U19 and U20 add only their handlers.
- Cron stdout is delivered verbatim, so the script prints only when something changed: an error, or a change in the set of unparsable decisions.

KTD13. **The Bot API is used only for writing**: sendMessage, editMessageText, deleteMessage and answerCallbackQuery, called with `urllib.request`.
- The gateway stays the only poller (doc :25).
- The bot token, the home channel and `TELEGRAM_ALLOWED_USERS` are parsed from `~/.hermes/.env`, and only those keys (owner-questions-telegram.md:140-153).
- Errors name only the method and the status. The token is never printed.
- **No previews, no live links (G3).** Every sendMessage and editMessageText carries `link_preview_options: {"is_disabled": true}`. Before escaping, every text from an issue or a model goes through triage's link removal (`URL_LIKE_RE` and `chat_text`, issue-triage.py:2019-2024) and `@name` mentions are broken (a zero-width joiner after `@`), and a zero-width joiner goes after the dot of every remaining domain-like token (`[\w-]+\.[a-z]{2,}`), because Telegram clients link bare domains such as `example.com/login` by themselves; so no URL, `www.` domain, bare domain or mention becomes a link. Unlike `chat_text`, the questioner's defusing does not cut or flatten the text. Only the script's own links, built from validated keys, are `<a href>`.

KTD14. **A thin plugin** at `hermes/plugins/codesigliere-questioner/` (`plugin.yaml` + `__init__.py` with `register(ctx)`). All its logic lives in pure functions that are tested without Hermes. It uses three entry points:
- a `CallbackQueryHandler` scoped with `pattern=r"^cq:"`, registered through `ctx.register_telegram_handler`. Core has a catch-all handler (hermes_cli/plugins_context.py:668-672), and plugin handlers are wired before core ones (plugins/platforms/telegram/adapter.py:2715, :2724-2743);
- `gateway_platform_event` for 👍 (hermes_cli/plugins.py:189-206);
- `pre_gateway_dispatch` for replies and free text. It runs before auth, and its result can skip the message or let it through (hermes_cli/plugins.py:142-145; gateway/run_inbound_hooks.py:74-110).

KTD15. **Free text is sorted inside `pre_gateway_dispatch`.** The skip-or-pass decision has to be made before Hermes sees the text.
- Hermes does not time-bound `pre_gateway_dispatch` (it is left out of the bounded hooks on purpose, hermes_cli/plugins_dispatch.py:26-52), and a sync callback runs inline on the gateway's event loop (`ainvoke_hook`, :613-636). So the callback is `async def`: it runs haiku with `asyncio.create_subprocess_exec` under `asyncio.wait_for(..., 20)`, kills the process on timeout, and does no other blocking I/O than reading `state.json`. Telegram updates of one chat are handled in order (plugins/platforms/telegram/update_admission.py:155-162), so a sort can delay the owner's next press in that chat by up to 20 s; that is accepted.
- An edited message reaches `pre_gateway_dispatch` as an ordinary MessageEvent with `edit_revision` set (plugins/platforms/telegram/adapter.py:6439-6452); the plugin never sorts or stores it (14A): it returns `skip` when the edit belongs to a message it consumed (ids kept in its state) and `None` otherwise.
- Sorting happens only while something waits for the owner: a series is open, or questions wait behind the daily summary (16A). Otherwise the hook returns at once and Hermes gets the message. A reply to a question message needs no sort.
- **Forwards (5th 4A).** A message with `forward_origin` set is always taken by the plugin, also when nothing waits (the one exception to 16A): haiku sorts it only as "new issue or not"; a new issue goes to U20 marked `(outside author)`, anything else returns `None`.
- **Used-up day (5th 5A).** When `state.json` marks the day's cap as used up, the hook sorts nothing: a reply to a question gets the fixed sentence "limit modelů na dnešek vyčerpán, odpověz tlačítkem nebo zítra" (silent, as a reply, not recorded) and `skip`; other free text returns `None` (Hermes, unsorted); presses and 👍 go on as usual. A forward on such a day is not sorted: it is written to the inbox as a deferred event, answered at once with the silent line "Uloženo na zítra" as a reply, and `skip` (6th 2A; U20 sorts it the next day and drafts only an issue, 2B). A `❔ Vysvětli víc` press gets the button notice "limit modelů na dnešek vyčerpán" and no inbox file (6th 3A).
- A failed or timed-out sort counts as unclear: the owner is asked back, nothing is recorded and nothing goes to Hermes (15A).
- The categories are those settled on #70: answer, follow-up, new issue, general chat and unclear. A re-ask request is added, because the settled summary form takes "ask me again" as text (owner-questions-telegram.md:110-117).
- The message date comes from `event.timestamp`, which the Telegram adapter fills from `message.date` (plugins/platforms/telegram/adapter.py:6439). It is compared with the living message's `date` or `edit_date` as returned by the Bot API, so both times are Telegram's.

KTD16. **Every model call** is `claude -p` with no tools (`--tools ""`), an empty temp cwd, `--max-budget-usd` and a JSON schema, like `ask_judge` (issue-triage.py:1068-1079).
- Models: wording sonnet medium, translation sonnet medium (P11A), sorting haiku, explain-more opus medium (P12B), new-issue text sonnet medium (20A).
- The questioner has its own spend limits (17A, A5) and writes stats lines like triage's.

KTD17. **Callback data:**
- `cq:<series>:<q>:<fp6>:<x>`, where `<series>` is an 8-hex key from the send record, `<q>` the question number, `<fp6>` the first six hex digits of the question's fingerprint (G2), and `<x>` an option letter, `l` (later) or `e` (explain). A press whose `<fp6>` differs from the question in the issue's current newest decision is answered "superseded" and writes nothing;
- `cq:sum` (re-ask);
- `cq:new:<id>:y` and `cq:new:<id>:n` (new-issue preview);
- `cq:new:<id>:f` (`Přesto založit` on the "nevypadá jako issue" line of a saved forward, 2B).

All are well under Telegram's 64 bytes, and none carries issue text.

KTD18. **Project language per repository.** The triage config gets an optional `language` key, default English (N12A). `load_config` accepts it; today it allows only `product` and `labels` (issue-triage.py:270). No repository gets a value in this bundle unless the owner names one.

KTD19. **Transition tolerance (G5).** Between the deploy (runbook step 2) and the removal of the old options (step 7) the boards still carry Needs decision, Reject proposed and Decide, and until `move` (step 4) items may still hold them. The script needs no table for this; one test pins the existing behaviour:
- discovery requires the new options and ignores extra ones;
- a leaf in Status Needs decision or Reject proposed ranks as Backlog for its umbrella (the rank lookup's Backlog default, issue-triage.py:2979, once the two names leave `UMBRELLA_RANK`), and the script never writes those values to a leaf (`move` does);
- an umbrella in an old Status is recomputed to a phase by `run_umbrellas`; that is the one write to an item holding an old Status (runbook 4(e), step 7);
- an item with Next step Decide gets no mode (`wanted_mode`, :478-491, has no Decide branch), so it is left for `move`.
This matters only if the cron runs while paused (a failed pause or `hermes cron run`).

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
| Reject | relayed decline letter, or flag cleared by hand (N14A) | flag cleared, decline line (KTD8), Next step Triage; on an outside idea without a valid approval the re-triage then asks the outside-idea question again (5th 1A) | first job |
| Reject | owner's own comment after the stamp | flag cleared, Next step Triage; the re-triage reads his words: a drop of Reject writes a decline line (his decline, KTD8, KTD9), a kept Reject asks again and cites his comment (9A); on an unapproved outside idea a drop leads to the outside-idea question (5th 1A) | first job |
| Outside idea | relayed approve letter | flag cleared, approval line with the title-and-body digest (5th 6A), Next step Triage | first job |
| Outside idea | relayed "close as not planned" | relayed answer first, then closed as not planned (8A, 75-R1) | questioner (PR2); a session in PR1 |
| Outside idea | flag cleared by hand | not approved: non-approval line, the Reject block replaces the outside-idea block (new stamp), flag set again, Next step Reject last (10A); the idea reaches no step. When a kept Reject decline still has the current digest (a second non-approval, 6th 1A): the non-approval-again line, Next step Reject last, no block and no flag; nothing more is asked. Either way the questioner withdraws the series and sends "#N: neschváleno (příznak zrušen ručně)" (6th 4A) | triage; the line: questioner |
| Outside idea | owner's own comment after the stamp | flag cleared, Next step Triage; no approval: the re-triage asks the outside-idea question again citing his comment, or the Reject question when it proposes Reject (5th 2A) | first job |
| Outside idea | approved, then the title or body changed | outside-idea block again (fresh stamp), flag, Next step Triage, before any further step; script-only, every round (5th 6A) | triage |
| Outside idea | approved, a step is about to take it and the digest no longer matches | the step does not start and sets Next step Triage; triage's next round re-parks it as in the row above (6th 6A) | the step (66-R7) |
| Step question | every question answered | flag cleared; Next step unchanged; the step resumes | questioner |
| Step question | own comment after the stamp | flag cleared; Next step unchanged | questioner |
| Step question | flag cleared by hand | series ended, messages withdrawn | questioner |

Closing line (5th 7A): when a Reject or outside-idea series ends in Telegram, the questioner writes the outcome instead of the usual "Díky": "Zavřeno jako neplánované: <link>" (only after the close succeeded), "Ponecháno, jde do nové triage" (decline), "Schváleno do flow" (approval); A series ended on GitHub is withdrawn as before (114-R4); when the owner cleared the flag of an outside-idea question by hand, the withdrawal is followed by one silent line "#N: neschváleno (příznak zrušen ručně)" (6th 4A).

### Assumptions

These are bets made without dialogue. Each one is checked by the unit named.

- A1. The read shapes for issue fields (`repository.issueFields` and the single-select value fragment of `issueFieldValues`) are confirmed with one read-only query before U3 (plan-and-build.md:83-88). The mutations are the doc's verified ones.
- A2. A helper module kept as a real file next to the cron script is accepted. The scheduler rejects only symlinks that point outside (AGENTS.md). U12 step 5 checks this.
- A3. Open leaves with Next step Reject in any phase and without a block also get the block and the flag during migration. 69-R5 says every Reject carries the flag until settled.
- A4. When the model proposes Reject again after a kept decline with the same digest, the script asks nothing and sets Next step Brainstorm with the reason in the record (owner's answer 11A).
- A5. The questioner has its own spend limits (owner's answer 17A), calibrated in U22 (plan-and-build.md:106-114). They do not share triage's limits (issue-triage.py:107-113). Over the daily cap it does nothing more that day and says so once in the cron output. The day counts as used up once the next sort or translation would pass the cap; `state.json` carries that mark for the plugin (5th 5A, KTD15).
  - Daily cap: 2 USD.
  - Per call: wording 0.10, translation 0.05, sorting 0.02, explain 0.50, new-issue text 0.10 USD.
- A6. The reaction payload has no actor (plugins/platforms/telegram/adapter.py:2612-2641), and the gateway authorizes the reactor before hooks run (gateway/run_adapters.py:1690-1696). So 👍 counts only in the home-channel private chat, whose chat id is the owner's user id, and that id is re-checked against the allow-list.
- A7. The plugin is turned on through the `plugins.enabled` opt-in (hermes_cli/plugins.py) and a gateway restart, with the owner's consent. `tools/deploy.sh` only copies files.
- A8. The questioner's cron job is registered with the Hermes CLI from `hermes/cron/questioner.json`, the way `hermes/cron/issue-triage.json` was. `jobs.json` is never edited by hand.
- A9. An edited Telegram message is never an answer; the first text counts (14A).
- A10. A repository without the field: KTD6 (12A).
- A11 and A12 are no longer assumptions: the owner decided both on 04.12.2026. A11 -> 1B: every outside Bug needs his approval, whoever filed it and however (U5, U10). A12 -> 2B: a saved forward is sorted by haiku the next day before any draft (U18, U20). See Resolved Questions.

### Risks and Dependencies

- **Gateway latency.** The haiku sort runs inside the hook. Mitigations:
  - a 20 s cap;
  - sorting only while something waits for the owner (16A), plus every forward (5th 4A), and nothing on a used-up day (5th 5A);
  - a failure asks back instead of guessing (15A).
  An exception in the hook is only logged and dispatch goes on (gateway/run_inbound_hooks.py:96-98), so the plugin catches everything itself.
- **Two writers on one issue** (triage and the questioner). Both write Next step last, read settlement through the same functions (66-R8) and are idempotent.
- **The live migration** is protected by a snapshot, dry runs, the paused cron, `restore` and a revert PR (runbook).
- **Public repositories.** Filed issues get a preview and nothing is filed without ✅ (19A); a forwarded text is filed only as an `(outside author)` idea that triage asks about (5th 3A, 4A); there is no daily cap (21C), so the preview is the only guard against a sorting error, and a repeated ✅ on the same preview files once (G4). Translations and issue texts are neutralised. Telegram HTML is escaped, links defused and previews off (G3).
- **Secrets.** Only three `.env` keys are read, and none is ever printed. The safety tests (tests/test_triage_safety.py:58-135) reject any module path outside the test data.
- **Telegram limits.** Deleting works only within 48 h, so older messages fall back to a one-line "superseded" edit. Callback data is capped at 64 bytes and messages at 4096 characters.
- **Accepted risk.** Relayed comments fire the step-record trigger of change detection (issue-triage.py:3099-3117), so priority mode runs once per series. It never reads relayed text as urgency words (100-R2).
- **Dependencies.** PR2 waits for PR1's merge and the migration (P9A). #110 later imports flow_contract (N21A). #90 follows #70.

### Deferred

- To other issues: #110, #90, several solvers, #101, #67 and #50 (doc :122).
- To implementation, each settled by the unit with one read-only look:
  - the exact issue-field fragments (A1);
  - that the `cq:` prefix collides with no prefix handled by core's `_handle_callback_query` (plugins/platforms/telegram/adapter.py:2715);
  - the Hermes CLI commands for enabling the plugin and registering the cron job (A7, A8);
  - the cap calibration (A5).

---

## Implementation Units

| U | Title | PR | Member | Key files | Depends on | Model / effort | Minutes |
|---|---|---|---|---|---|---|---|
| U1 | Shared park contract module | PR1 | #66, #69, #100 | `flow_contract.py` (new), `tests/test_flow_contract.py` (new) | none | opus high | 185 |
| U2 | Deploy and drift guard for the module | PR1 | #66 | `tools/deploy.sh`, `tests/test_deploy.py`, `AGENTS.md` | U1 | opus high | 40 |
| U3 | Triage reads and writes the flag | PR1 | #69 | `issue-triage.py`, `tests/harness.py`, `tests/test_issue_field.py` (new) | U1 | opus high | 120 |
| U4 | Phases, Next step options, umbrellas, labels | PR1 | #69, #65 | `issue-triage.py`, six test files, `README.md` | U3 | opus high | 150 |
| U5 | Reject and outside-idea parks with N16A guards | PR1 | #69 | `issue-triage.py`, `tests/test_parks.py` (new) | U1, U3, U4 | opus max | 180 |
| U6 | Settlement of triage's questions, Triage re-triage | PR1 | #69, #66 | `issue-triage.py`, `tests/test_parks.py` | U5 | opus max | 125 |
| U7 | Duplicate memory on the flag | PR1 | #69 | `issue-triage.py`, `tests/test_duplicates.py` | U4, U6 | opus max | 140 |
| U8 | Triage reads relayed answers of the owner | PR1 | #100 | `issue-triage.py`, `tests/test_prompts.py`, `tests/test_priority.py` | U1 | opus high | 50 |
| U9 | Migration tool | PR1 | #69 | `tools/migrate-status-model.py` (new), `tests/test_migration.py` (new) | U1, U4, U5 | opus high | 145 |
| U10 | PR1 documents | PR1 | #69, #66, #75, #65 | `SKILL.md`, `flow.md`, `owner-questions-telegram.md`, `README.md`, `tests/test_doc_terms.py` (new) | U4, U5, U6, U7, U8 | opus high | 155 |
| U11 | PR1 gates and pull request | PR1 | all PR1 | none | U1-U10 | Hermes session | 150 |
| U12 | PR1 deploy and live migration | PR1 | #69 | live copies, both boards | U11 | Hermes session | 90 |
| U13 | Questioner core: selection, order, state | PR2 | #111 | `questioner.py` (new), `tests/test_questioner.py` (new) | U12 | opus high | 240 |
| U14 | Wording and Telegram rendering | PR2 | #112 | `questioner.py`, `tests/test_questioner_render.py` (new) | U13 | opus high | 220 |
| U15 | Series runner, Bot API, summary, re-ask | PR2 | #111 | `questioner.py`, `tests/test_questioner_series.py` (new) | U13, U14 | opus high | 245 |
| U16 | Answer recording and withdrawal | PR2 | #114 | `questioner.py`, `tests/test_questioner_answers.py` (new) | U13, U15 | opus max | 225 |
| U17 | Closing after a confirmed Reject | PR2 | #114 | `questioner.py`, `tests/test_questioner_answers.py` | U16 | opus high | 60 |
| U18 | Gateway plugin | PR2 | #113 | `hermes/plugins/codesigliere-questioner/` (new), `tests/test_questioner_plugin.py` (new) | U15, U16 | opus max | 290 |
| U19 | Explain more and follow-up questions | PR2 | #113 | `questioner.py`, `tests/test_questioner_render.py` | U14, U18 | opus high | 70 |
| U20 | New issue from free text | PR2 | #113 | `questioner.py`, `tests/test_questioner_new_issue.py` (new) | U18 | opus high | 155 |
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
- **Requirements:** 66-R1, 66-R2, 66-R3, 66-R4 (the functions), 66-R7 (the predicate and the take check, 6th 6A), 66-R8, 69-R2 (field writers), 69-R5 and 69-R6 (script-built blocks), 100-R1 (skeleton), 114-R1 (skeleton).
- **Dependencies:** none
- **Files:** `skills/roadmap-issue-flow/scripts/flow_contract.py` (new), `skills/roadmap-issue-flow/scripts/issue-triage.py` (the loader), `tests/test_flow_contract.py` (new), `tests/harness.py` (loads the module and registers it in `sys.modules`).
- **Approach:**
  1. Stdlib only, no I/O at import, no path constants (KTD1). The safety scan (tests/test_triage_safety.py:58-135) then has nothing to redirect.
     - Loader: issue-triage.py loads the module from `os.path.dirname(os.path.abspath(__file__))`, as KTD1 describes. The live script will find the live module (U2). The harness, which loads the script from the repo (tests/harness.py:32-35), finds the repo copy. Every later unit that calls the module from the triage script depends on this unit only.
  2. `parse_decision(body) -> (questions, errors)` implements the KTD2 grammar. Each error names the line and the broken rule: a number gap, a letter gap, fewer than two options, zero or several recommended options, or an empty text.
  3. `render_decision(questions, now, old_stamp=None)` is the inverse and writes the decision stamp (KTD2, G1); `decision_stamp(body, comment)` reads it, with the `lastEditedAt`/`createdAt` fallback for unstamped blocks; `question_fingerprint(q)` and `decision_fingerprint(questions)` hash the normalised texts, letters and titles (whitespace does not count).
  4. `reject_block()` and `outside_idea_block()` build the fixed English texts with `Kind:` lines.
     - Reject: (a) close as not planned, (b) keep the issue (decline the Reject).
     - Outside idea: (a) approve for the flow, (b) close as not planned.
     - The recommended option is (a) in both (7A): ⭐ and 👍 go to "close as not planned" on a Reject and to "approve for the flow" on an outside idea.
  5. `render_relayed(series)` and `parse_relayed(body)` handle the KTD10 skeleton. `parse_relayed` returns `None` when the skeleton does not parse, so callers can label the comment "unverified form" (N19A).
  6. `newest_step_record(comments, owner, marks)` returns, among the comments from the owner's account that carry a step marker and a `## Decision`, the one with the newest decision stamp time (KTD2; fallback `lastEditedAt`, then `createdAt`), not the newest by position. `answers_after(record, comments, owner)` returns the relayed series that point to that record and name its current decision fingerprint, and the owner's own comments created after the stamp time (G1). The owner predicate is today's `owner_comment` (issue-triage.py:3082-3086), moved here and re-exported. That predicate excludes every comment that starts with a marker, so relayed comments are never "own comments" by it.
  7. `settlement(decision, answers, own_comments, flag, park_complete)` returns `Open`, `Answered(letters)`, `OwnComment(id)`, `HandCleared` or `Unparsable` (66-R4, KTD7).
     - A relayed comment from the owner's account, created after the decision's stamp time (KTD2), whose skeleton does not parse or does not point to the record settles the series like his own comment: `OwnComment`. N19A says it is still his decision. Relayed answers written by hand before the skeleton existed, like those on ev3-cockpit#43 and #59 (doc :23), are read this way.
  8. `is_waiting(item)` is true when the flag is set and the item is not an umbrella. Step agents and the dispatcher use it for 66-R7.
     - `text_digest(title, body)` is the KTD8 digest (sha256, 32 hex: the code review found 12 too short against an outside author who searches for a colliding text; owner's decision of 04.12.2026); triage's kept lines and the take check both use it.
     - `approval_holds(record_body, title, body)` reads the newest kept approval line of a triage record and compares its digest with the current text.
     - `take_check(item, record_body, title, body)` returns `ok` or the reason not to start: flagged, umbrella, sub-issues, or `approval-stale` for an approved outside idea whose digest no longer matches (66-R7, 6th 6A). On `approval-stale` the step sets Next step Triage and stops (U10 says so); triage's next round re-parks (U6).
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
    - own comment created after the stamp time;
    - own comment before it (ignored);
    - a record rewritten in place with a new decision: a relayed answer to the old fingerprint and an own comment created before the new stamp are ignored (G1);
    - a record rewritten with an unchanged decision while it is Open keeps its stamp, and an answer given in between still counts (G1);
    - a script-built block written again after its predecessor was settled gets a fresh stamp, so the old own comment does not settle it (no loop);
    - a relayed series naming an older stamp is ignored;
    - a fresh Reject block in a triage comment older than an answered brainstorm record is the newest record;
    - an unstamped agent block uses the comment's last edit time;
    - empty flag with `park_complete` (HandCleared) and without it (Open);
    - a relayed comment from another account (ignored);
    - a skeleton-less relayed comment from the owner created after the stamp time (`OwnComment`).
  - The flag writers send the verified mutation shapes and raise on an error payload.
  - 6th 6A: `take_check` refuses a flagged issue, an umbrella and an approved outside idea whose body changed after the approval (`approval-stale`), and accepts one whose digest matches; `text_digest` changes with the title and with the body.
  - The triage script loaded by the harness uses the repo copy of the module.
- **Verification:** the AGENTS.md checks. Then make `settlement` ignore `park_complete` and see a test fail; make `answers_after` ignore the stamp and see a G1 test fail.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 185 min (#66 140, #69 25, #100 20); +20 over plan B for the decision stamp (G1); +10 for the review's stamp freshness and newest record by stamp (5th 9A); +5 for the sixth round's 6A (digest, approval reading and take check in the module, part of the owner's ~10 for #66).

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
  7. Transition tolerance (KTD19, G5): no extra code beyond dropping the old names from the constants; one test pins it.
- **Tests that must fail first:**
  - Discovery refuses a board without Analyzed, Planned or Triage, and accepts one without Needs decision, Reject proposed or Decide.
  - An umbrella with Backlog and Planned children is Backlog. One with all children Done is Planned.
  - A hand-set flag on an umbrella is cleared and reported.
  - The model's Decide and Triage are refused.
  - Good-first-issue is not added while the flag is set.
  - No `question` contradiction appears.
  - KTD19: a board that still has the old options is accepted; a leaf in Needs decision or Reject proposed ranks as Backlog for its umbrella and is not written; an umbrella in Needs decision whose children are in Backlog becomes Backlog in one round; an item with Next step Decide gets no mode and no write.
- **Verification:** the AGENTS.md checks. A grep of the script and the tests finds no old Status name and no Decide as a step, except the KTD19 test fixture and the migration tool's old-option table in U9.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 150 min (#69 135, #65 15). The tolerance is one test, inside the figure.

### U5. Reject and outside-idea parks with the N16A guards

- **Goal:** triage's own questions park on the issue (record with a script-built block, then the flag, then Next step last), and a settled decision is never asked again, except the outside-idea re-asks the fifth round names (1A, 2A, 6A).
- **Requirements:** 69-R5 (park and N16A; 5th 1A), 69-R6 (5th 1A, 2A, 3A, 6A; 6th 1A, 5A; 1B), 69-R8 (flag row), 69-R3 (no flag where the field is missing), 66-R1, 66-R2.
- **Dependencies:** U1, U3, U4
- **Files:** issue-triage.py (`OUTSIDE_IDEA_NOTE` :1191-1192, `render_full` :1213-1234, `publish` :1573-1589, `apply_full` :2336-2406, `save_state` and `load_state` for `park_pending`), `tests/test_triage_rounds.py` (:39-90), `tests/test_parks.py` (new).
- **Approach:**
  1. In `apply_full`, the Status moves at :2361-2365 go.
     - Next step Reject from the model, including a probable duplicate: Status stays; the record gets `reject_block()`; then the flag; Next step Reject last.
     - An outside idea (the condition at :2359, widened by 5th 3A: an untrusted author, or a body matching `OUTSIDE_SOURCE_RE` (:166) on an issue without a parent (`parent` is already read, :455); the Reject part is unchanged; the type check `r["type"] != "Bug"` goes entirely, so every outside Bug gets the question, filed by an outside account or carrying the Source line, 6th 5A, 1B; related #22, #28): Status stays Backlog; the record gets `outside_idea_block()`; then the flag; Next step Triage last.
  2. The block is the record's last section (KTD3). The Decisions table gets a row: `Flag | Waiting (set by triage)`, or the KTD6 "not set" row.
  3. Writes follow KTD4. If the flag write fails, Next step is not written and a `park_pending` entry is saved. The next round retries the flag first.
  4. The N16A guards run before the model's result is applied, in the script:
     - **Reject:** if the newest triage record's Reject block is settled as declined, or a kept decline line (KTD8) has the current digest, the Reject path is not taken. The model's context shows the line. If the model still says Reject, the script sets Next step Brainstorm and writes the reason in the record ("the owner declined the Reject; the brainstorm analyses the issue", 11A). No flag.
     - **Outside idea:** only an approval (a block settled as approved, or a kept approval line) whose digest equals the current title and body (5th 6A) skips the outside-idea path; then the model's Next step applies and the line is carried forward. Without such an approval the idea gets no step (5th 1A): when the model says Reject and no kept decline matches, the Reject path runs (citing the owner's own comment when the round followed one, 9A, 5th 2A); otherwise the outside-idea block is written with a fresh stamp, citing the owner's own comment when the round followed one (5th 2A), and the 11A Brainstorm is never used for an unapproved idea (5th 1A). A kept non-approval line (10A) is carried forward; it does not stop the question by itself, because U6 turns a hand-clear straight into the Reject question, so this path is reached only after a declined Reject (1A) or an own comment (2A). A kept non-approval-again line (6th 1A, written by U6) leaves the issue alone: it has Next step Reject, no flag and no Open block, so no mode writes to it; should the owner set Next step Triage himself, the re-triage takes this path and asks the outside-idea question again (5th 1A).
  5. Before the flag is set, the record's block is checked with `flow_contract.parse_decision` (66-R2). A failure is a script error: it is reported and no flag is set.
  6. `OUTSIDE_IDEA_NOTE` stops naming Needs decision. Its new text says the idea waits for the owner's approval (flag `Question`).
  7. Catch-up (KTD6, 12A): in a repository whose field has appeared, an Open block whose flag row says "not set" gets the flag.
  8. Every block is written through `render_decision`, so it carries the decision stamp (G1). A rewrite of the record with the same block keeps the stamp.
- **Tests that must fail first:**
  - The rewritten write-order test (tests/test_triage_rounds.py:39-90) expects record, estimates comment, ledger, Estimate, Priority, flag, then Next step last. Reject and outside ideas get no Status write.
  - A failed flag mutation leaves Next step unwritten, and the next round completes the park.
  - A declined Reject with an unchanged title and body is not proposed again; a model Reject then yields Next step Brainstorm with the reason row (11A). After a body edit it is proposed again.
  - An approved outside idea is not asked again while its digest matches (5th 6A).
  - 5th 3A: an issue by the owner's account without a parent whose body has a Source line ending in `(outside author)` gets the outside-idea block and the flag; a sub-issue with the same line does not.
  - 5th 1A: an outside idea with a kept non-approval and a kept decline but no approval gets the outside-idea block with a fresh stamp for a model Reject and for a model step alike, never Brainstorm.
  - 5th 2A: a round that follows the owner's own comment on an outside idea writes no approval line and asks again, citing the comment.
  - 6th 5A, 1B: a Bug by the owner's account without a parent whose body has the `(outside author)` Source line, and a Bug filed by an outside account itself, both get the outside-idea block and the flag; a Bug by the owner's account without the Source line keeps its path. Both outside cases fail today on the type check at :2359.
  - In a repository without the field the record has the "not set" row, no flag is written, and a later round with the field sets the flag.
- **Verification:** the AGENTS.md checks. Drop the Reject guard and see a test fail.
- **Model / effort:** depth 3, risk 3 → opus max.
- **Estimate:** 180 min (#69 180); +15 for the fifth round: 1A (no step for an unapproved idea) 5, 2A (re-ask citing the comment, reusing 9A's citation) 5, 3A (Source line without a parent) 5; +5 for the sixth round's 5A with 1B (the type check dropped from the condition, one test of both outside cases; 1B costs nothing over the Source-line reading).

### U6. Settlement of triage's own questions and the Triage re-triage

- **Goal:** triage notices when the owner has settled its Reject or outside-idea question and moves the issue on. Next step Triage runs exactly one full re-triage.
- **Requirements:** 66-R4 (triage's part, P4A), 66-R5, 69-R4 (Triage), 69-R5 (N14A; a decline leads to Triage; 6th 1A), 69-R6 (5th 1A, 2A, 6A; 6th 1A).
- **Dependencies:** U5
- **Files:** issue-triage.py (`wanted_mode` :478-491, `fingerprint` :3099-3117, round order in `main` :3571-3579), `tests/test_parks.py`.
- **Approach:**
  1. `fingerprint` includes the flag value, so a hand-clear triggers a look. Relayed and own comments already change it.
  2. A new round step, `observe_parks`, runs after the umbrellas and before change detection. It looks at open leaves whose newest triage record holds a script-built block on a complete park (KTD4), and applies the outcome table of the design section:
     - **Reject.** A confirmation does nothing in PR1 (a session closes on the owner's word until PR2). A decline or a hand-clear clears the flag, writes the decline line and sets Next step Triage. An own comment clears the flag and sets Next step Triage (P4A); the full re-triage then reads it (9A): when it drops Reject, the script writes the decline line citing the comment (KTD8); when it keeps Reject, the new Reject block's context cites the comment and the question is asked again. On an outside idea without a valid approval the re-triage after any decline asks the outside-idea question again (5th 1A, U5).
     - **Outside idea.** An approval clears the flag, writes the approval line with the digest of the title and body (5th 6A) and sets Next step Triage. A hand-clear means "not approved" (10A): the non-approval line, the Reject block in place of the outside-idea block (new stamp), the flag set again and Next step Reject last; the idea goes to no other step. When a kept decline line still has the current digest (a second non-approval, 6th 1A), it writes the non-approval-again line (KTD8) and the record's Next step row Reject instead, sets no block and no flag, and writes Next step Reject last; nothing more is asked. A "close as not planned" answer does nothing in PR1 (a session closes on the owner's word); in PR2 the questioner closes it (U17, 8A). An own comment clears the flag and sets Next step Triage; it writes no approval line, and the re-triage asks again (5th 2A, U5).
     - **Changed approved idea (5th 6A).** For an open leaf whose newest triage record carries a valid approval line, `observe_parks` compares its digest with the current title and body in every round, script only (no model, so the daily outside-text limit `OUTSIDE_TEXT_HOURS`, :127, does not delay it). On a mismatch it PATCHes the record (the approval line marked superseded, the outside-idea block with a fresh stamp, the Next step row Triage), sets the flag and writes Next step Triage last.
     - Writes run in this order (KTD8): record PATCH (the kept line and the record's Next step row set to the value about to be written), flag clear, Next step last.
  3. `wanted_mode` handles Next step Triage as KTD5 says. Migrated Decide issues have no block, so they go to full mode at once, spread over days by the daily limit (N1A).
  4. Triage never clears a flag on a step's own question. That is the questioner's job (66-R4).
- **Tests that must fail first:**
  - One test per triage row of the outcome table, including 9A (a re-triage drop after an own comment writes the decline line; a kept Reject cites the comment) and 10A (a hand-cleared outside idea ends as Next step Reject with a flagged Reject block and never in Triage).
  - A hand-clear while `park_pending` is set is not a decline.
  - Next step Triage with the flag set is skipped.
  - With a settled block, Triage runs full mode once, and the next round does nothing.
  - An own comment created before the decision's stamp time is ignored.
  - After a settling write the record's Next step row equals the board, so the park counts as complete and `left_reject` does not fire.
  - 5th 1A: a hand-cleared outside idea, then a declined Reject (relayed decline, hand-clear, or a re-triage drop after an own comment), ends with a flagged outside-idea block with a fresh stamp, never in a step.
  - 5th 6A: an approval line carries the digest; an approved idea whose body changes is parked with the outside-idea question in the next round without a model call; an unchanged one is left alone.
  - 6th 1A: a hand-clear of the re-asked outside-idea question while a kept decline has the current digest ends with Next step Reject, the non-approval-again line, no block and no flag, and the following rounds write nothing on it; without a matching decline the same hand-clear gives the 10A Reject block and the flag.
  - 6th 6A: an issue a step set to Next step Triage after `approval-stale` is re-parked with the outside-idea question in the next round.
- **Verification:** the AGENTS.md checks. Remove the park-complete check and see a test fail.
- **Model / effort:** depth 3, risk 3 → opus max.
- **Estimate:** 125 min (#69 75, #66 50); +10 for the fifth round's 6A (digest on the approval line, the every-round check and the re-park); +5 for the sixth round's 1A (the second non-approval branch and its test).

### U7. Duplicate memory on the flag

- **Goal:** the #39 duplicate machinery reads "taken out of Reject" from the owner's evidence instead of from the Status.
- **Requirements:** 69-R5 (N15A, P5A).
- **Dependencies:** U4, U6
- **Files:** issue-triage.py (`left_reject` :1642-1645, `own_rejections` :1655-1667, `flag_in_record` :2107-2150, `finish_flag` :2158-2172, `unflag_status` :2175-2183, `finish_flags` :2186-2223, `observe_flags` :2260-2307, `load_state` :3293-3335), `tests/test_duplicates.py`.
- **Approach:**
  1. `flag_in_record` no longer moves the Status (:2134-2136). The duplicate Reject parks as in U5. The pending entry becomes `{originals, held, flagged}` (:2137-2138) and is still saved before the record (:2143-2144).
  2. `left_reject(s, record)` returns true only on the owner's evidence (N15A):
     - (a) the board's Next step is not Reject while the newest triage record's row says Reject, a change neither triage nor the questioner wrote (both set the row before the board on settlement, KTD8);
     - (b) U6 found his decline: a relayed decline, or a re-triage that dropped Reject after his own comment (9A);
     - (c) he cleared the flag of a duplicate Reject by hand (P5A).
  3. `unflag_status` becomes `unflag`. When triage itself drops Reject, it clears the flag it set, and the pair stays only marked. The unflag condition at :2203-2205 follows.
  4. `load_state` (:3317-3321) validates the new shape and drops old-shape entries with a notice (KTD9).
- **Tests that must fail first:**
  - The existing duplicate tests, restated in flag terms.
  - A hand-cleared duplicate Reject rejects the pair.
  - Triage's own drop of Reject does not.
  - The owner moving Next step away from Reject does.
  - The questioner's Next step Triage after the owner's own comment does not (KTD8, 9A).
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
- **Requirements:** 69-R9, 69-R1, 69-R5 (every Reject carries the block and the flag, A3), 69-R6 (outside-idea blocks of 4(c)).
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
     - Per-item write order: record PATCH (the block with a fresh stamp, and the record's Next step row set to the value `move` writes on the board: Reject for 4(b) and 4(g), Triage for 4(c); KTD4), flag, Status, Next step last. Every value it writes goes into the move report, which `restore` uses.
     - Each item gets a report line.
     - It is idempotent: a second run finds nothing.
  6. `remove` drops Status Needs decision and Reject proposed, and Next step Decide, passing the whole option list with ids. It refuses while any item still holds one of them.
  7. `diff` compares the snapshot with now: every item still has a Status, and only expected changes appear. Its table goes to the owner.
  8. `restore` carries out the runbook's rollback recipe. It treats an item as one unit: it reverts the item's Status, Next step, flag and record body only while every value `move` wrote on it still holds (the move report; the flag while its newest change in the issue's timeline is the move's own write), and otherwise lists the whole item for a manual check and touches nothing on it (owner's decision on the code review of PR1, 04.12.2026); every other difference (a phase moved by a step, a Next step from a re-triage, the owner's own edit, a flag the new script set) is listed in the restore report for the owner and not overwritten.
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
  - `restore` returns the fixture to the snapshot, and leaves and reports an item changed after `move`.
  - After `move` every parked item is a complete park (KTD4).
  - A dry run writes nothing.
- **Verification:** the AGENTS.md checks. Live dry runs come in U12.
- **Model / effort:** depth 2, risk 3 → opus high.
- **Estimate:** 145 min (#69 145); +15 for the review's partial restore (5th 9A).

### U10. PR1 documents

- **Goal:** the skill, the flow, the README and the questioner reference describe the flag model, the park contract, the new Next step options and the 75-R1 exception.
- **Requirements:** 69-R10 (PR1 part; 6th 5A, 6A), 69-R4 (light brainstorm, `## Decided`), 69-R6 (the fifth and sixth rounds' outside-idea rules), 66-R1, 66-R3, 66-R5, 66-R6, 66-R7 (with the approval check, 6th 6A), 75-R1 (rule text), 65-R1, 65-R2.
- **Dependencies:** U4, U5, U6, U7, U8
- **Files:**
  - `skills/roadmap-issue-flow/SKILL.md`: Statuses :29-36 ("outside Bugs go through the flow", :35), Next step :45, umbrellas :47, Step 3 :53, owner questions :61, owner's decision :62, Human-in-the-loop :66, flow direction :68-75, hard rule :80, the outside author's take check :87, Using ce-* steps 4-5 :136-242, Environment facts :260-261;
  - `references/flow.md`: steps 3-6 :16-38, the take check :49, loops :84-88;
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
  3. Resuming and taking work (66-R3, 66-R5, 66-R7): flagged issues and umbrellas are skipped, and "no sub-issues" is re-checked before an issue is taken. Before taking an approved outside idea the step runs `flow_contract.take_check`; on `approval-stale` it does not start and sets Next step Triage, which replaces today's "checks the body did not change since the gate (else back to Backlog)" (SKILL.md:87, flow.md:49) (6th 6A). In the brainstorm rules (66-R6), the resumed brainstorm works the answers in, not the questioner.
  4. The hard rule (SKILL.md:80, and flow.md) gets the exception of 75-R1: the questioner may close an issue as not planned after a Reject confirmed over Telegram by an allow-listed sender, or after an outside idea answered "close as not planned" the same way (8A); only after the relayed answer is written, and only for Next step Reject or for the script-built outside-idea question.
  5. The park-contract section tells a parking step to write its block with the contract's helper, so the block carries the decision stamp (KTD2, G1); an unstamped block still works with the fallback.
  6. Outside ideas in SKILL.md and flow.md: the outside-idea condition including the `(outside author)` Source line without a parent (5th 3A); approval only with the title-and-body digest, re-asked after a change (5th 6A); the owner's own comment approves nothing (5th 2A); a declined Reject of an unapproved idea asks the outside-idea question again (5th 1A); an idea not approved a second time stays in Next step Reject without the flag until the owner closes it by hand (6th 1A); the "outside Bugs go through the flow" exception (SKILL.md:35, flow.md:16) is removed: every outside Bug needs the owner's approval, whoever filed it and however (6th 5A, 1B). #22 and #28 ask about this rule; they stay outside the bundle, and whether PR1's text settles them is the owner's call. Inside the figure; the 6A take rule of step 3 is the +5 below.
  7. owner-questions-telegram.md: every mention of Needs decision as a Status (header, "Which issues wait", the Context example, the summary count) becomes the flag.
  8. The script docstring describes the flag, Triage and the parks.
- **Tests that must fail first:** `tests/test_doc_terms.py` scans SKILL.md, `references/*.md`, README.md, AGENTS.md and the script docstring. It fails on Needs decision or Reject proposed used as a Status, Ready or In progress as current names, or Decide as a step. It also fails on the phrase "outside Bugs go through the flow" (1B). A short allow-list keeps clearly historical mentions ("removed 03.12.2026"). This keeps 69-R10 checked in CI from now on.
- **Verification:** the term test is green; ce-doc-review runs in U11.
- **Model / effort:** depth 1, risk 2 (the text of a hard rule) → opus high.
- **Estimate:** 155 min (#69 65, #66 50, #75 25, #65 15); +5 for the sixth round's 6A (the take rule naming the approval check in SKILL.md and flow.md, part of the owner's ~10 for #66).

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
- **Requirements:** 111-R1, 111-R2 (state, lock, send record, the day's spend and its used-up mark, 5th 5A), 111-R4 (order, waiting-since), 111-R5, 66-R2 (unparsable blocks are not asked), 66-R8 (imports the contract).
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
  6. Send record per question: issue, question fingerprint (`flow_contract.question_fingerprint`, KTD2), letters, Telegram message id, state (pending, sent, answered, superseded, withdrawn), waiting-since, and the Telegram time it was sent or edited in. Per series also the relayed comment's id (KTD10).
  7. The inbox event schema and the consumer loop of KTD12 (lock, in-order read of `inbox/`, move to `done/` after success, dispatch by kind, re-list until empty). Later units add handlers only.
  8. Spend (A5, 5th 5A): the day's model spend lives in `state.json`; the plugin's sorts report their cost as inbox events. Once the next sort or translation would pass the daily cap, the state carries a used-up mark for that day, which the plugin reads (KTD15); the next day clears it.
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
  - An event written while a `--process` holder runs is handled by that holder before it exits (KTD12).
  - An event moves to `done/` only after its handler succeeded.
  - The state is written atomically.
  - The safety scan covers the new paths.
  - Patching `flow_contract.settlement` changes both triage's and the questioner's result (66-R8).
  - `load_config` accepts `language` and still rejects other unknown keys.
  - 5th 5A: a sort cost event adds to the day's spend; the used-up mark is set when the next sort or translation no longer fits and is gone the next day.
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 240 min (#111 240); +15 for the review's inbox binding and re-listing (5th 9A); +5 for the fifth round's 5A (spend and used-up mark in the shared state).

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
     - Every text from an issue or a model has its URLs removed and its @mentions broken (G3, KTD13), then is escaped.
     - Links are built only from validated keys. Every send and edit carries the preview switch.
     - The message is capped below 4096 characters.
  4. Script-built Reject and outside-idea questions use the fixed texts. The only outside text is the issue title, escaped (112-R2).
  5. Buttons: the options, `⏸ Později` and `❔ Vysvětli víc`, with callback data per KTD17, including the fingerprint prefix (G2).
- **Tests that must fail first:**
  - A fixture renders with its HTML escaped, and an `<a href>` injected into a title stays inert.
  - A letter mismatch is refused.
  - ⭐ lands on the parsed letter when the model recommends another.
  - A Reject question makes no model call and shows only the escaped title.
  - Callback data stays within 64 bytes and carries the question's fingerprint prefix.
  - A bare `https://` URL, a `www.` domain or an `@name` in issue or model text leaves no linkable text; every sendMessage and editMessageText payload has `link_preview_options.is_disabled` (G3).
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 2, risk 3 → opus high.
- **Estimate:** 220 min (#112 220); +20 over plan B for link defusing and previews (G3) and the fingerprint in the callback data (G2).

### U15. Series runner, Bot API, daily summary and re-ask

- **Goal:** one series in the chat at a time, each question sent once and moved along by edits, plus the living daily summary and the re-ask.
- **Requirements:** 111-R1 (unparsable decisions in the summary, N20A), 111-R2 (cron mode), 111-R3 (ideas not approved a second time in the summary, 6th 1A), 111-R4 (one series at a time), 111-R5, 111-R6, 112-R1 (living message and summary; the outcome closing line, 5th 7A; a new silent message after a 👍, 5th 8A), 113-R1 (👍 on every question, 5th 8A).
- **Dependencies:** U13, U14
- **Files:** `questioner.py`, `tests/test_questioner_series.py` (new).
- **Approach:**
  1. The Bot API client follows KTD13. HTML parse mode, `disable_notification` for the summary, and a fake client in tests.
  2. A cron round:
     - processes leftover inbox events (P2A);
     - when no series is open, picks the first waiting issue by the order, words its first question and sends it as a new message, which notifies the owner;
     - processes the inbox again.
     `--dry-run` prints what it would send or write and touches nothing.
  3. `advance(series, via, outcome=None)`: edits the living message into the next pending question, or after the last one into the closing line without buttons, never touched again (owner-questions-telegram.md:65-76). U15 tests it with a series whose answers are set directly in the state; U16 calls it after recording.
     - After an answer by 👍 (`via="reaction"`) with a question still pending, the living message is deleted and the next question is sent as a new message with `disable_notification`; its id replaces the old one in the send record, so 👍 and replies bind to it. Where the delete is refused (48 h), the old message is edited into a one-line "zodpovězeno" and the new message is sent all the same. After a button or text, and for the closing line, it edits as before (5th 8A).
     - The closing line is "Všechny otázky jsou zodpovězené. Díky." unless U16 or U17 pass an outcome for a Reject or outside-idea series: "Zavřeno jako neplánované: <link>", "Ponecháno, jde do nové triage" or "Schváleno do flow" (5th 7A); fixed texts, the link built from the validated key (KTD13).
  4. `⏸ Později` moves the question behind the rest of the series.
  5. A changed fingerprint deletes the old copy, or edits it into a one-line "superseded" after 48 h, and sends the new one (111-R3).
  6. Daily summary: in the first round after 08:00 Europe/Prague (`zoneinfo`, P13A), delete yesterday's summary and send one silent line with the counts and the unparsable issues, plus one `🔁 Zeptej se znovu` button. Send nothing when nothing waits (owner-questions-telegram.md:98-119).
     - Ideas not approved a second time (6th 1A): open leaves with Next step Reject, no flag and a kept non-approval-again line (KTD8) whose digest still matches are listed by number as "nápad zvenku neschválen, čeká na ruční zavření"; while any is listed the summary is sent, also when no question waits.
  7. A re-ask, by the `🔁` button or by text sorted as a re-ask (U18), deletes or supersedes earlier copies, then asks the pending questions one at a time, most important first. "Ask me about #39" asks only that issue's questions.
  8. #73 (111-R6): a review step's `## Decision` is an ordinary series. A test with a ce-doc-review record shows that no special path exists.
- **Tests that must fail first:**
  - The 50-issue simulation: at most one living message with buttons and one summary at any time, in the 111-R4 order.
  - A question is sent once across rounds.
  - A fingerprint change supersedes the old copy.
  - The summary time rule around 08:00 Prague, including a date when daylight saving time changes.
  - A re-ask deletes the earlier copies.
  - A Bot API error loses no state.
  - 5th 8A: after a 👍 answer the next question is a new silent message and the old one is gone; a 👍 on it is accepted; after a button the message is edited; past 48 h the old message is edited into "zodpovězeno".
  - 5th 7A: each outcome gives its closing line; a step-question series keeps "Díky".
  - 6th 1A: an idea not approved a second time is listed in the summary, also on a day when nothing else waits; once closed it is gone from the next summary.
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 245 min (#111 245); +10 for the fifth round's 8A (delete and new silent message after a 👍, with the 48 h fallback); +5 for the sixth round's 1A (the summary list of ideas not approved a second time). The outcome texts of 7A are a parameter of `advance`, priced in U16.

### U16. Answer recording and withdrawal

- **Goal:** every answer becomes one relayed record on the issue, translated into the project's language. The flag is cleared after the last answer. An answer on GitHub or a hand-clear withdraws the Telegram messages.
- **Requirements:** 114-R1, 114-R2, 114-R3, 114-R4 (the "neschváleno" line, 6th 4A), 114-R5 (decline; the outcome line, 5th 7A), 112-R1 (5th 7A), 66-R4 (the questioner's part, P4A), 112-R2 (answer-side prompts), 111-R2 (`--process`), 113-R2 (re-check before writing).
- **Dependencies:** U13, U15
- **Files:** `questioner.py` (`--process` handlers and recording), `tests/test_questioner_answers.py` (new).
- **Approach:**
  1. Handlers for the answer events in U13's consumer loop. An event counts only if its on-screen question (KTD12) is still the open one; otherwise ask back. The first recorded answer of a question wins; a later one writes nothing and its button gets "already answered". After a recorded answer, U15's `advance` moves the living message on. The settlement check of each open series on GitHub runs in every cron round (step 7).
  2. Before any GitHub write, every event's sender id is re-checked against `TELEGRAM_ALLOWED_USERS` (114-R2, 113-R2).
  3. A button or 👍 is recorded by the script from the parsed option's letter and title, with no model call. A button counts only when its fingerprint prefix matches the question in the issue's current newest decision; otherwise it is answered "superseded" and nothing is written (G2). Every answer names the decision fingerprint it answers (KTD10, G1).
  4. Free text (a reply, or text sorted as an answer):
     - one sonnet medium call returns JSON `{translation, letter | "unclear"}` in the repository's `language`;
     - only a letter of the parsed Decision is accepted. Anything else asks back and records nothing;
     - the translation is neutralised (issue-triage.py:1098-1111);
     - for Reject, outside-idea and outside-thread questions, the prompt holds only the script-built texts and the owner's message (112-R2);
     - no echo is sent (P6B), and the original text is not kept (N11A).
  5. One relayed comment per series uses the KTD10 skeleton and is PATCHed per answer through the comment id kept in the send record, never through `upsert_comment` (KTD10). A missing id is found by `parse_relayed` (record link and full stamp) before any POST, so a crash after the POST never posts a second comment and a second series never overwrites the first.
  6. After the last answer the flag is cleared (114-R3). A Reject decline or an outside approval also writes Next step Triage last (66-R4), and `advance` gets the outcome "Ponecháno, jde do nové triage" or "Schváleno do flow" (5th 7A). A Reject confirmation goes to U17.
     - On a used-up day (5th 5A) a translation that no longer fits the cap is not called: the event gets the fixed sentence of KTD15 and records nothing (the plugin normally answers it first; this covers a day that ran out after the event was stored).
  7. Every cron round checks each open series on GitHub. The owner's own comment created after the decision's stamp time (P4A, KTD2), or a flag cleared by hand, ends the series:
     - its messages are deleted or superseded (114-R4);
     - after his comment, the flag is cleared, and for a Reject or outside-idea question the triage record is PATCHed first and Next step Triage set last (KTD8);
     - after a hand-clear of a script-built outside-idea question (`Kind: outside-idea`), whose series had a message in the chat, one silent message without buttons follows the withdrawal: "#N: neschváleno (příznak zrušen ručně)", #N linked from the validated key (6th 4A). Triage's 10A or 6th 1A settlement does the rest.
- **Tests that must fail first:**
  - A button, 👍 and free text all produce the same skeleton line.
  - `unclear` records nothing and asks back.
  - A forged letter is refused.
  - A press with a stale fingerprint prefix writes nothing and is answered "superseded" (G2).
  - An event from a sender outside the allow-list writes nothing.
  - A canary in a Reject issue's body is absent from the translation prompt.
  - The flag is cleared only after the last answer.
  - An own comment and a hand-clear each withdraw the messages.
  - A button press, a reply and a free-text "ano" accepted for Q1 after Q1 was already answered by an earlier event are not recorded on Q2 (KTD12).
  - A second series on the same issue gets its own relayed comment; the first one is unchanged.
  - A crash after the POST and before saving the id: the next run PATCHes the same comment.
  - A recorded answer edits the living message into the next question.
  - 5th 7A: a decline and an approval end the series with their outcome line.
  - 6th 4A: a hand-cleared outside-idea question withdraws its messages and sends the one "neschváleno" line; a hand-cleared Reject or step question sends no line.
  - 5th 5A: a stored reply whose translation no longer fits the cap gets the fixed sentence and records nothing; a button on that day is recorded.
- **Verification:** the AGENTS.md checks. Remove the allow-list re-check and see a test fail.
- **Model / effort:** depth 3, risk 3 → opus max.
- **Estimate:** 225 min (#114 225); +15 for the review's relayed comment by id and on-screen binding (5th 9A); +5 for the fifth round's 7A (outcomes handed to the closing line, U17 included); +5 for the sixth round's 4A (the "neschváleno" line and its test). The 5A guard reuses A5's cap check, inside the figure.

### U17. Closing after a confirmed Reject

- **Goal:** a Reject confirmed over Telegram, or an outside idea answered "close as not planned" (8A), closes the issue as not planned, and only after the relayed answer is written.
- **Requirements:** 114-R5, 75-R1 (code), 69-R6 (8A).
- **Dependencies:** U16
- **Files:** `questioner.py`, `tests/test_questioner_answers.py`.
- **Approach:**
  1. The conditions: an allow-listed sender, and either the parsed confirm letter of a script-built Reject block with Next step Reject on the board, or the parsed "close as not planned" letter of a script-built outside-idea block with Next step Triage on the board (8A); by button, 👍 (Reject only: 👍 goes to the recommended option, which on an outside idea is "approve") or free text (P3B).
  2. The order:
     - write the relayed answer and read it back;
     - close the issue as not planned, with a comment linking the answer;
     - clear the flag, then edit the living message into "Zavřeno jako neplánované: <link>" (5th 7A; closing line only after the close succeeded).
  3. A close that fails or is refused (Next step changed) keeps the flag and the recorded answer; every cron round retries it, and after three failed rounds the issue is named in the daily summary next to the unparsable decisions (114-R5).
  4. A decline takes U16's path.
- **Tests that must fail first:**
  - A confirmation closes the issue only after the record exists, and the order is checked.
  - A failed record write closes nothing.
  - If Next step changed meanwhile, nothing is closed, the flag stays and the next round retries.
  - A close failing three rounds is named in the daily summary.
  - A decline never closes.
  - An outside idea answered "close as not planned" closes in the same order; one answered "approve" never closes (8A).
- **Verification:** the AGENTS.md checks. Close before writing the record and see the order test fail.
- **Model / effort:** depth 2, risk 3 → opus high.
- **Estimate:** 60 min (#114 60); +10 for the review's close retry (5th 9A). The 8A case adds one condition and one test, inside the figure; the 7A outcome line is priced in U16.

### U18. Gateway plugin

- **Goal:** the Hermes gateway quickly hands the questioner the owner's presses, 👍, replies and sorted free text, and passes everything else to Hermes unchanged.
- **Requirements:** 113-R1 (forwards always, 5th 4A; the used-up day, 5th 5A; a forward stored for the next day, 6th 2A; the `Přesto založit` press, 2B; explain-more refused, 6th 3A), 113-R2, 113-R3 (forwards to U20 also with nothing waiting, 5th 4A), 114-R2, 111-R2 (store, then start the background process; the used-up mark, 5th 5A), 112-R2 (sorting prompt).
- **Dependencies:** U13, U15, U16
- **Files:** `hermes/plugins/codesigliere-questioner/plugin.yaml` (new), `hermes/plugins/codesigliere-questioner/__init__.py` (new), `tests/test_questioner_plugin.py` (new), `.github/workflows/ci.yml` and `AGENTS.md` Checks (py_compile also covers `hermes/plugins/*/*.py`).
- **Approach:**
  1. `register(ctx)` wires the three entry points of KTD14.
  2. **Presses:**
     - `answerCallbackQuery` at once (a short notice on the button; "already answered" for an answered question, "superseded" for a stale fingerprint, "limit modelů na dnešek vyčerpán" for `❔ Vysvětli víc` on a used-up day, which writes no inbox file, 6th 3A; not a chat message, so no echo in the P6B sense);
     - `from_user.id` checked against the allow-list;
     - one inbox file;
     - `cq:new:<id>:f` (`Přesto založit`, 2B) is a press like ✅ and ✖: one inbox file; when the saved forward is no longer in `state.json` (past its 7 days) the button notice "vypršelo" and no inbox file;
     - `questioner.py --process` spawned detached (`start_new_session`) and never awaited.
  3. **👍** (`event_type == "reaction"`) counts only on the living message in the home-channel private chat (A6). It accepts the recommended option, so on a Reject it confirms the close (7A).
  4. **Messages** (`pre_gateway_dispatch`, an `async def` callback per KTD15, which runs before auth and is not time-bounded by Hermes):
     - not Telegram, not the home chat, or a sender outside the allow-list → return `None`, so normal dispatch and Hermes's own auth take over;
     - the day's cap marked used up in `state.json` (5th 5A, KTD15) → nothing is sorted: a reply to a send-record message gets the fixed sentence (silent, as a reply) and `skip`, nothing recorded; other free text → `None`; a forward → an inbox file marked deferred, the silent line "Uloženo na zítra" as a reply, and `skip` (6th 2A; U20 sorts it the next day, 2B);
     - an event with `edit_revision` set → never sorted or stored (14A, KTD15);
     - a reply to a send-record message id (`reply_to_message_id`, gateway/platforms/event.py:99) → inbox file with the on-screen question and `skip`; a reply written before the question it replies to was edited in counts as unclear (113-R1);
     - other text while something waits for the owner (16A) → the haiku sort (KTD15). Its prompt holds only the on-screen question's text and the owner's message. When nothing waits, return `None` at once: Hermes gets the text, and a new issue from such text is filed by Hermes under the skill's filing rule; forwards are the exception (the forward row below);
     - an answer, a follow-up or a new issue → inbox file and `skip`;
     - general chat → `None`;
     - unclear, or a sort failure or timeout → ask back and `skip`; nothing goes to Hermes (15A);
     - text older than the on-screen question, or written after a newer questioner message than the living message (a preview, an explanation, an ask-back), counts as unclear (113-R1);
     - every ask-back is the script-built Czech line of 113-R1, sent silently as a reply to the owner's message, without buttons;
     - a 👍 answer is followed by the next question as a new message (U15, 5th 8A), so the reaction handler binds to the living message id in `state.json`, which changes after each 👍;
     - text sorted as a re-ask ("ask me again", "ask me about #39"; owner-questions-telegram.md:110-117) → inbox file and `skip`. `--process` runs U15's re-ask, limited to that issue when a number is named;
     - a forwarded message (`event.raw_message.forward_origin` set; `raw_message` is the python-telegram-bot `Message`, plugins/platforms/telegram/adapter.py:6434) is never an answer (13A): whether or not something waits (5th 4A, the exception to 16A) it is sorted only as "new issue or not"; a new issue goes to U20 with the Source line marked `(outside author)` and `skip`, anything else returns `None`; a sort failure asks back like any other (15A);
     - an edited message is never an answer (14A): it reaches the hook with `edit_revision` set (first row above) and also as the `message_edited` platform event (plugins/platforms/telegram/adapter.py:2604-2605, :2643-2670), which the plugin ignores; the first text counts and a correction is a new message.
  5. The plugin never logs message text. Any exception is logged as a warning, and the hook returns `None`.
- **Tests that must fail first:** each routing row above, with fake update and event objects.
  - A press from a sender outside the allow-list writes nothing.
  - A reaction in another chat is ignored.
  - A sort timeout asks back.
  - A late "ano" sent after the question changed counts as unclear.
  - With nothing waiting, free text is not sorted and passes to Hermes (16A).
  - 5th 4A: with nothing waiting, a forwarded idea is sorted and reaches U20 marked `(outside author)`; a forwarded non-issue passes to Hermes.
  - 5th 5A: on a used-up day a reply gets the fixed sentence and no inbox file, other text passes to Hermes unsorted, a press and a 👍 still reach the inbox.
  - 5th 8A: a 👍 on the new message of the second question is accepted.
  - 6th 2A: on a used-up day a forward gets "Uloženo na zítra", one deferred inbox file and no sort.
  - 6th 3A: on a used-up day a `❔ Vysvětli víc` press gets the button notice and writes no inbox file; an option press still reaches the inbox.
  - 2B: a `Přesto založit` press reaches the inbox; a press after the saved forward was dropped gets "vypršelo" and writes nothing.
  - A forwarded "ano" is never recorded as an answer; a forwarded idea reaches U20 marked `(outside author)` (13A).
  - An edit of an answered message, and an edited reply, change nothing and reach no inbox (14A).
  - The hook is a coroutine and the sort runs as an asyncio subprocess that is killed after 20 s (KTD15).
  - A reply written before its question was edited in, and text written after a preview, count as unclear.
  - The callback pattern matches only `cq:`.
- **Verification:** the AGENTS.md checks, including py_compile of the plugin.
- **Model / effort:** depth 3, risk 3 → opus max.
- **Estimate:** 290 min (#113 290); +10 for the review's async hook and edits (5th 9A); +15 for the fifth round: 4A (forwards also with nothing waiting) 5, 5A (the used-up routing and fixed sentence) 10; +5 for the sixth round: 2A (the deferred forward and its line) and 3A (the button notice), two routing branches on the 5A mark. 2B's press is one more letter on the existing `cq:new` route, inside the figure.

### U19. Explain more and follow-up questions

- **Goal:** `❔ Vysvětli víc` and a follow-up text get a deeper explanation without blocking the gateway.
- **Requirements:** 112-R1 (opus medium with the whole step record, P12B), 113-R1 (follow-up), 112-R2 (outside threads get script-built text only), 111-R2 (explain-more on a used-up day, 6th 3A).
- **Dependencies:** U14, U18
- **Files:** `questioner.py`, `tests/test_questioner_render.py`.
- **Approach:**
  1. The plugin only acknowledges the press.
  2. `--process` runs opus medium (KTD16) with the whole trusted step record and the question. For Reject and outside-idea questions it uses only the script-built texts.
  3. The answer goes through the same defusing and escaping as U14 (G3) and is sent with previews off as a reply to the living message, and the living message stays.
  4. A follow-up text ("reword", "dig deeper") takes the same path, with the owner's text as the question.
  5. On a used-up day the plugin refuses the press (U18, 6th 3A). A press stored before the day ran out is stopped by A5's cap check before the opus call, and one silent line "limit modelů na dnešek vyčerpán" replies to the living message. Inside the figure.
- **Tests that must fail first:**
  - An outside-thread prompt holds no issue text.
  - The explanation is escaped, and a URL, `www.` domain, bare domain or `@name` in the model output leaves no linkable text (G3).
  - The cost cap is passed to the call.
  - 6th 3A: a stored press on a day that ran out makes no model call and gets the one-line notice.
  - The acknowledgement does not wait for the model.
- **Verification:** the AGENTS.md checks.
- **Model / effort:** depth 2, risk 2 → opus high.
- **Estimate:** 70 min (#113 70).

### U20. New issue from free text

- **Goal:** free text sorted as "new issue" becomes a Backlog issue on the right project, safely.
- **Requirements:** 113-R3 (5th 4A, 5A; 6th 2A; 2B), 111-R2 (the next day's sort in the day's spend, 2B), 112-R2 and 112-R3 (the start of a forward's text in the "nevypadá jako issue" line, 2B), 113-R2, 69-R6 (an issue filed from a forward is an outside idea for triage, 5th 3A, built in U5).
- **Dependencies:** U18
- **Files:** `questioner.py`, `tests/test_questioner_new_issue.py` (new).
- **Approach:** the owner's answers 18A-22A and 13A.
  1. The sender is re-checked against the allow-list.
  2. The repository: the model picks a key from the closed list of configured repositories (`hermes/triage-config.json`); the script refuses any other value, and the preview shows the choice (18A).
  3. The title and body come from sonnet medium in the repository's language (default English, KTD18), neutralised with URLs and @mentions defused (20A, G3). The body has `## What`, `## Why` and a script-built `Source:` line (Telegram, dd.mm.yyyy, the allow-listed sender id, the filing key; `(outside author)` for a forwarded message, 13A).
  4. A preview with `✅ Založit` / `✖ Zahodit` (callback `cq:new:<id>:y|n`) comes before filing; nothing is filed without ✅, and ✖ drops the request (19A). The repository, title and body are stored when the preview is sent and shown in full (split over messages, never cut); ✅ files exactly the stored values with no new model call, also on a resume. After ✅ the preview becomes "Založeno" with the link, after ✖ "Zahozeno".
  5. There is no daily cap (21C); the preview is the guard. There is no duplicate search at filing; the next triage round's duplicate check (#39) finds duplicates (22A).
  6. **Filing key (G4).** The request gets a 12-hex key when it is stored; its state goes `received` → `previewed` → `filing` → `filed`. Before `createIssue` the script reads the repository's newest issues by the owner's account (REST `issues?creator=<login>&state=all&sort=created&direction=desc`, first page; not search, whose index lags) and looks for the key in the `Source:` line; a hit means the create already happened, so it resumes with the project step. Every cron round and every `--process` run re-runs requests left in `filing` this way. A second ✅ on the same preview finds the state `filing` or `filed` and creates nothing.
  7. Filing follows the skill's rule: create the issue, set the issue type, add the project item, set Product and Status Backlog. No Next step, Priority, Estimate or flag is set. An issue filed from a forward has no parent and the `(outside author)` Source line, so triage asks the outside-idea question (5th 3A, U5).
  8. Forwards reach this path also when nothing waits (5th 4A, U18). On a used-up day (5th 5A) no new request is drafted (the sonnet call does not run); a preview already shown is filed on ✅ from its stored values, which needs no model call.
  9. **Deferred forwards (6th 2A).** A forward stored on a used-up day stays in `state.json` (`deferred`, with its date and the forward text; under `~/.hermes/data`, never on GitHub) until the first cron round of a day without the used-up mark. That round first sorts it with haiku as "new issue or not" (2B), reusing the plugin's forward-sort prompt and schema (a pure function) through a KTD16 call; the sort counts in that day's spend (A5), and on a day still used up nothing is sorted.
     - A new issue is drafted like any forward marked `(outside author)` and gets the preview; ✖ drops it.
     - Not an issue: one silent line "Včerejší přeposlaná zpráva („<začátek textu>…“) nevypadá jako issue" with the button `Přesto založit` (`cq:new:<id>:f`, KTD17). The start of the text is the first ~60 characters of the forward, cut on a word, defused and escaped like a title (G3, 112-R2, 112-R3). A press drafts it and shows the ordinary preview, filed only on ✅ (19A).
     - Without a press the entry is deleted from `state.json` by the first round 7 days after it was saved; the line is edited to drop its button.
     - A failed or timed-out sort keeps the entry and is retried by the next round, within the same 7 days; a failed draft is retried the same way. Nothing of a saved forward goes to Hermes.
- **Tests that must fail first:**
  - A repository name the model invents is refused.
  - A body that forges `## Decision` or a marker is neutralised.
  - Nothing is filed without ✅; ✖ files nothing (19A).
  - A crash after `createIssue` and before the project item: the next cron round (not a second ✅) finds the key through the issue list and adds only the project item; one issue exists (G4).
  - ✅ files the stored text even when the model would now write another; the preview is edited into "Založeno" with the link.
  - Two ✅ presses file one issue (G4).
  - A forwarded idea's body carries `(outside author)` in its Source line (13A).
  - A sender outside the allow-list files nothing.
  - The filed issue has Product and Backlog and no Next step.
  - 5th 5A: on a used-up day no request is drafted, and ✅ on a preview shown earlier still files it.
  - 6th 2A, 2B: a deferred forward is sorted in the first round of a day without the used-up mark and not before; sorted as an issue it is drafted, shows a preview with the `(outside author)` Source line and is filed only on ✅, surviving a crash in between.
  - 2B: sorted as not an issue it gets no draft but the one line with `Přesto založit`, whose start of text is cut, defused and escaped; a press drafts it and shows the preview; without a press the entry is gone after 7 days; a failed sort is retried the next round; the sort's cost is in the day's spend.
- **Verification:** the AGENTS.md checks, then the phone test in U23.
- **Model / effort:** depth 2, risk 3 → opus high.
- **Estimate:** 165 min (#113 165); +10 for 2B (the next day's sort and its spend, the not-an-issue line with its button and defused start of text, the press into the draft and preview, the 7-day drop, their tests); +10 over plan B for the filing key (G4); +10 for the review's stored preview and issue-list lookup (5th 9A); +5 for the sixth round's 2A (the deferred queue and the next day's draft). Dropping the cap (21C) saves a counter and a test, about 5 min, left inside the figure; the fifth round's 4A and 5A cases here are one condition and one test each, inside the figure.

### U21. Deploy, cron job and PR2 documents

- **Goal:** everything PR2 adds becomes a deployed live copy, and the documents describe the questioner as built.
- **Requirements:** 111-R2 (deployed by `tools/deploy.sh`; the used-up day documented, 5th 5A, 6th 2A, 3A), 113-R1 (deployed by `tools/deploy.sh`; forwards, 5th 4A), 112-R1 (5th 7A, 8A documented), 69-R10 (PR2 part), 113-R3 (the documented path and the 22A exception), 111-R6 (no separate scope confirmation).
- **Dependencies:** U15, U16, U17, U18, U19, U20
- **Files:** `tools/deploy.sh`, `tests/test_deploy.py`, `hermes/cron/questioner.json` (new), `AGENTS.md` (live-copy table), `skills/roadmap-issue-flow/references/owner-questions-telegram.md` (:90-93, :121-138, :140-153), `skills/roadmap-issue-flow/SKILL.md` (:40 duplicate check first, for 22A; :61, :67).
- **Approach:**
  1. `tools/deploy.sh` installs `questioner.py` next to the triage script and the plugin directory to `~/.hermes/plugins/codesigliere-questioner/`, both with drift checks.
  2. The cron JSON copies `hermes/cron/issue-triage.json`: every 15 minutes, no agent, deliver to origin.
  3. The documents now say:
     - records hold the translated meaning, not the owner's verbatim words;
     - there is no echo;
     - free text counts for every kind of question;
     - new issues are filed from free text after a preview, with no daily cap; SKILL.md's "Duplicate check first" filing rule (:40) names this path as its one exception (22A);
     - free text is sorted only while something waits; edited messages never answer (14A, 16A);
     - review findings arrive as an ordinary series;
     - forwarded messages never answer and can only be filed as an `(outside author)` idea (13A), also when nothing waits, the one exception to "sorted only while something waits" (5th 4A); such an issue gets the outside-idea question (5th 3A);
     - a used-up day keeps buttons and 👍, answers a reply with the fixed sentence, passes other text to Hermes and drafts no new issue (5th 5A);
     - after a 👍 the next question comes as a new silent message (5th 8A); a Reject or outside-idea series ends with its outcome (5th 7A);
     - on a used-up day a forward is saved for tomorrow and explain-more is refused on the button (6th 2A, 3A); the saved forward is sorted the next day, and a non-issue gets one line with `Přesto založit`, dropped within 7 days without a press (2B); a hand-cleared outside idea gets the "neschváleno" line, and an idea not approved a second time is listed in the daily summary (6th 4A, 1A).
     These lines are inside the figure.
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
- **Requirements:** 113-R1 (live), 111-R2 (live), 113-R3 (live), and the doc's success criteria.
- **Dependencies:** U22
- **Files:** none in the repo. Live: `~/.hermes/scripts/`, `~/.hermes/plugins/`, the cron job, the gateway.
- **Approach:**
  1. After the owner's merge:
     - run `tools/deploy.sh`;
     - enable the plugin and restart the gateway with the owner's consent (A7; owner-questions-telegram.md:162-171);
     - register the cron job (A8).
  2. The phone test:
     - a step parks a throwaway issue, and the first question arrives within 15 minutes, exactly once;
     - answers by button, 👍, reply and free text each show up in the relayed comment; a 👍 on the second question of a series also counts (5th 8A);
     - the flag is cleared and the closing line appears;
     - a Reject confirmation closes a throwaway issue (the owner's go-ahead), and the closing line names the outcome with the link (5th 7A);
     - a declined Reject gets Next step Triage;
     - clearing the flag of a throwaway outside idea's question by hand withdraws it and sends "#N: neschváleno (příznak zrušen ručně)" (6th 4A);
     - with a second throwaway issue left waiting (so free text is sorted, 16A), "new issue" free text produces a preview; ✖ files nothing; ✅ gives a Backlog issue, which the next triage round picks up;
     - with nothing waiting, the same kind of text goes to Hermes unsorted (16A), while a forwarded idea produces a preview (5th 4A); after ✅ the next triage round gives it the outside-idea question (5th 3A).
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
   - (a) Needs decision, with relayed answers created after the newest step record's decision stamp time (or, unstamped, its last edit; KTD2), with or without the skeleton (ev3-cockpit#43 and #59, whose answers were relayed by hand; U1 step 7) → Backlog, Next step kept (Brainstorm), no flag (N2A).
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
   - the module loads next to the script (A2);
   - `diff` exits 0: while an item's move is unfinished (a failed write; `move` names those items when it stops), it fails, and `move --apply` must be run again first, because the new script would read such a park as the owner's hand-clear.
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
- From step 6 on, the new script runs while the old and new options coexist. It never writes an old option, and after step 4 only the umbrellas listed in 4(e) still hold one, until the first round recomputes them (KTD19).
- Should the new script run while an item still holds an old option (steps 3-4), KTD19 keeps it harmless: such items rank as Backlog, are never written and get no mode for Decide (G5).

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
  - `restore` reverts only what `rename` and `move` wrote and is still unchanged, an item as one unit (all of its move writes still in place, or nothing of it); everything changed since is listed for the owner (U9 step 8), so a late rollback does not undo the re-triages, steps or his own edits, nor bring back a Reject or a question he settled.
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
  - The phone test passed every criterion in the doc (:128-133).
  - #111, #112, #113, #114 and #73 are closed by the merge. #70 stays for the owner.

---

## Estimates

Minutes on the owner's indicative scale. The owner accepted the merged figures (fourth round 3A, 4A), then the plan review's technical fixes on top (fifth round 9A: PR1 1485, PR2 1870, bundle 3355), "plus a few minutes" for the fifth-round answers 1A-8A ("Round 5"), and the sixth-round answers 1A-6A, priced below (6A with the owner's own ~10 min for #66), then the answers 1B and 2B to the assumptions A11 and A12.
- "Analysis" is the requirements document's figure before 3A; "Plan B" the unmerged plan's; "3A" the merged figure accepted in the fourth round; "9A" adds the review's fixes; "Round 5" adds the fifth-round answers.
- "Final" is the sum of this plan's unit shares, including each PR's gates and live work; the doc carries the same figures. A member changes only where a unit of it gets real work; the reason is in the last column.

| Member | Analysis | Plan B | 3A | 9A | Round 5 | Final | What the sixth round and 1B/2B add, and why |
|---|---|---|---|---|---|---|---|
| #69 | 640 | 1015 | 1015 | 1030 | 1055 | 1065 | +10. U6 +5: 1A (a second non-approval with a matching decline ends in Next step Reject without the flag, a new branch of the hand-clear settlement with its test). U5 +5: 5A (the type Bug exception dropped, one condition and a test); 1B drops the type part entirely, the same condition and test: +0. The 1A and 5A document lines are inside U10's figure. (Round 5: U5 +15, U6 +10; 9A: U9 +15) |
| #66 | 320 | 275 | 295 | 305 | 305 | 315 | +10, the owner's ~10 for 6A. U1 +5: `text_digest`, `approval_holds` and `take_check` in the contract module with tests. U10 +5: the take rule in SKILL.md and flow.md names the check and its "return to triage" |
| #65 | 40 | 35 | 35 | 35 | 35 | 35 | +0 |
| #75 | 30 | 30 | 30 | 30 | 30 | 30 | +0: the closing conditions of 75-R1 are unchanged; an idea not approved a second time is closed by the owner by hand, not by the questioner |
| #100 | 90 | 85 | 85 | 85 | 85 | 85 | +0 |
| **PR1** | 1120 | 1440 | 1460 | 1485 | 1510 | **1530** | +20 |
| #111 | 570 | 590 | 590 | 605 | 620 | 625 | +5 in U15: 1A (the daily summary finds and lists ideas not approved a second time and is sent while any is listed). (Round 5: U13 +5, U15 +10) |
| #112 | 320 | 230 | 250 | 250 | 250 | 250 | +0: the "neschváleno" line (4A) is a fixed script text sent by U16, not a rendering change |
| #113 | 620 | 630 | 640 | 660 | 675 | 695 | +20. 2B +10 in U20: the next day's haiku sort of a saved forward, the "nevypadá jako issue" line with `Přesto založit`, the press into the preview, the 7-day drop; the press route in U18 is inside its figure. Sixth round +10: U18 +5: 2A (a forward on a used-up day stored as a deferred event with "Uloženo na zítra") and 3A (the button notice for explain-more), two branches on the 5A mark. U20 +5: 2A (the deferred queue and the next day's draft and preview). U19's 3A guard reuses A5's cap check, inside its figure. (Round 5: U18 +15) |
| #114 | 290 | 330 | 330 | 355 | 360 | 365 | +5 in U16: 4A (the "neschváleno" line after a hand-cleared outside-idea question, with its test). (Round 5: U16 +5) |
| #70 (umbrella = #111 + #112 + #113 + #114) | 1800 | 1780 | 1810 | 1870 | 1905 | 1935 | |
| **PR2** | 1815 | 1780 | 1810 | 1870 | 1905 | **1935** | +30 (sixth round +20, 2B +10). The analysis' PR2 included #73's 15 |
| **Bundle (PR1 + PR2)** | 2935 | 3220 | 3270 | 3355 | 3415 | **3465** | +50 against Round 5 (sixth round +40, 1B +0, 2B +10) |

Unit shares behind "Final" (each unit's minutes equal the sum of its shares): U1 185 (#66 140, #69 25, #100 20), U2 40 (#66), U3 120 (#69), U4 150 (#69 135, #65 15), U5 180 (#69), U6 125 (#69 75, #66 50), U7 140 (#69), U8 50 (#100), U9 145 (#69), U10 155 (#69 65, #66 50, #75 25, #65 15), U11 150 (#69 90, #66 35, #100 15, #75 5, #65 5), U12 90 (#69); PR1 = 1530. U13 240 (#111), U14 220 (#112), U15 245 (#111), U16 225 (#114), U17 60 (#114), U18 290 (#113), U19 70 (#113), U20 165 (#113), U21 150 (#111 60, #113 50, #114 40), U22 180 (#111 50, #112 30, #113 60, #114 40), U23 90 (#113 60, #111 30); PR2 = 1935.

The plan review's fixes behind 9A (`plan-review-2.md`): decision-stamp freshness and newest record by stamp (U1), partial restore (U9), inbox binding to the on-screen question and re-listing (U13), async hook and edits (U18), stored preview and issue-list lookup (U20), relayed comment by id and on-screen binding (U16), close retry (U17).

How #73 is counted, stated once: #73 is absorbed into #111. Its Estimate field stays 5 under the absorption rule (SKILL.md:203-210; 4A). Its only work, the `Closes #73` note, is inside #111's share of U22, and the 5 is added to no total above. #90 stays outside at its 240.

The board is updated with these final figures (fourth round 5A): the estimate line of the Plan step, the Estimate fields, the `plan` comment on #70, and the members moved on.

---

## Resolved Questions

Plan B's Open Questions were asked in the fourth round (`questions-4.md` of the brainstorm's host cache, with the comparison of plans A and B) and answered by the owner on 03.12.2026 ([relayed on #70](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7392882827)). Where each went:

| Plan B | Round 4 | Answer | Where |
|---|---|---|---|
| OQ1 repository of a filed issue | 18 | A: the model picks from the configured list, the script refuses anything else, the preview shows it | U20 |
| OQ2 language and model of the issue text | 20 | A: the repository's language, sonnet medium | KTD16, U20 |
| OQ3 confirm before filing | 19 | A: preview `✅ Založit` / `✖ Zahodit` | U20, U23 |
| OQ4 daily cap on filed issues | 21 | **C: no cap**; the preview is the guard | U20, Risks |
| OQ5 duplicate check at filing | 22 | A: none; triage's #39 check; SKILL.md names the exception | U20, U21 |
| OQ6 ⭐ and 👍 on script-built questions | 7 | A: Reject "close", outside idea "approve" | U1, U5, U14, U18 |
| OQ7 outside idea answered "close" | 8 | A: closed like a confirmed Reject, hard-rule exception widened | U6, U10, U17 |
| OQ8 owner's own comment after a Reject | 9 | A: read by the re-triage; a drop = his decline; a kept Reject asks again citing him | U6, U7, KTD8 |
| OQ9 hand-cleared outside idea | 10 | **A of round 4 = not approved** (plan B recommended approval): Next step Reject with a question | KTD8, U6 |
| OQ10 forwarded messages | 13 | A: never an answer; only a new issue marked `(outside author)` | U18, U20, U21 |
| OQ11 sort failure | 15 | A: unclear, ask back, nothing to Hermes | KTD15, U18 |
| OQ12 when to sort | 16 | A: only while something waits | KTD15, U18 |
| OQ13 repository without the field | 12 | A: write the question, skip only the flag, catch up later | KTD6, U5 |
| OQ14 Reject re-proposed after a decline | 11 | A: Next step Brainstorm with the reason | A4, U5 |
| OQ15 edited messages | 14 | A: never an answer | A9, U18 |
| A5 questioner spend caps | 17 | A: own caps, 2 USD a day and per call | A5, KTD16, U22 |

Also answered: 1A (this merge), 2A (ce-doc-review of this plan, report only), 3A and 4A (Estimates), 5A (board update after the review), 6B (the analysis gets a full ce-doc-review again).

Fifth round (`questions-5.md` of the brainstorm's host cache, from this plan's review `plan-review-2.md` and the analysis' third review `analysis-review-3.md`), answered by the owner on 04.12.2026 ([relayed on #70](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7403436488)), every recommended option:

| Round 5 | Answer | Doc | Where |
|---|---|---|---|
| 1 | A: an unapproved outside idea whose Reject is declined gets the outside-idea question again (fresh stamp); no step until approved | 69-R5, 69-R6 | KTD8, outcome table, U5, U6, U10 |
| 2 | A: the owner's own comment on an outside idea approves nothing; the re-triage asks again citing it, or asks the Reject question | 69-R6 | KTD8, outcome table, U5, U6, U10 |
| 3 | A: an issue with a Source line `(outside author)` and no parent is an outside idea, also when filed with the owner's token | 69-R6, 113-R3 | U5, U10, U20, U23 |
| 4 | A: the plugin always recognises forwards and offers them as new issues, also when nothing waits (exception to 16A) | 113-R1, 113-R3 | KTD15, U18, U20, U21, U23 |
| 5 | A: a used-up day keeps buttons and 👍, answers a reply with a fixed sentence, passes other text to Hermes, drafts no new issue | 111-R2, 113-R1, 113-R3 | A5, KTD15, U13, U16, U18, U20, U21 |
| 6 | A: an approval carries a digest of the title and body; a change asks again before the next step | 69-R6 | KTD8, outcome table, U5, U6, U10 |
| 7 | A: Reject and outside-idea series end with the outcome written by the script | 112-R1, 114-R5 | outcome table, U15, U16, U17, U21, U23 |
| 8 | A: after a 👍 the next question comes as a new silent message | 112-R1, 113-R1 | U15, U18, U21, U23 |
| 9 | A: estimates take the review's fixes, plus the minutes of 1A-8A | Estimate | Estimates |

Sixth round (the six points the fifth round left open, listed at a6f800a), answered by the owner on 04.12.2026 ([relayed on #70](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7403870230)), every recommended option:

| Round 6 | Answer | Doc | Where |
|---|---|---|---|
| 1 | A: an outside idea not approved a second time (hand-clear while a declined Reject with the same text exists) stays in Backlog with Next step Reject, no flag, no further question; the daily summary lists it as waiting for the owner to close it by hand | 69-R5, 69-R6, 111-R3 | KTD8, outcome table, U5, U6, U15, U10, U21 |
| 2 | A: a forward on a used-up day is stored, "Uloženo na zítra" at once, handled the next day as a possible new issue (how: 2B below) | 111-R2, 113-R1, 113-R3 | KTD15, U18, U20, U21 |
| 3 | A: `❔ Vysvětli víc` on a used-up day is refused with a notice on the button | 111-R2, 113-R1 | KTD15, U18, U19, U21 |
| 4 | A: a hand-cleared outside-idea question: messages withdrawn, one line "#N: neschváleno (příznak zrušen ručně)" | 69-R6, 112-R1, 114-R4, 114-R5 | outcome table, U16, U21, U23 |
| 5 | A: an issue with the `(outside author)` Source line needs approval also as a Bug (reach: 1B below) | 69-R6, 69-R10 | U5, U10 |
| 6 | A: every step checks the approval digest of an approved outside idea before taking it; a mismatch returns it to triage (~+10 for #66) | 66-R7, 69-R6, 69-R10 | KTD8, outcome table, U1, U6, U10 |

Plan assumptions A11 and A12 (two readings of sixth-round 5A and 2A, stated at 38d89ce), decided by the owner on 04.12.2026 ([relayed on #70](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7404281271); the "not an issue" case [relayed separately](https://github.com/99LevelsUp/codesigliere/issues/70#issuecomment-7404334939)):

| Assumption | Answer | Doc | Where |
|---|---|---|---|
| A11 | B: every outside Bug needs the owner's approval, whoever filed it and however; the outside-idea condition (:2359) loses its type check; today's exception for outside Bugs ends (related #22, #28) | 69-R6, 69-R10 | U5, U10, Success Criteria, Estimates (+0) |
| A12 | B: a forward saved on a used-up day is first sorted by haiku the next day; only an issue goes to the new-issue preview; "not an issue" -> one line "Včerejší přeposlaná zpráva („<začátek textu>…“) nevypadá jako issue" with `Přesto založit`; without a press the saved message is dropped within 7 days | 111-R2, 113-R1, 113-R3 | KTD15, KTD17, U18, U20, U21, Success Criteria, Estimates (#113 +10) |

## Open Questions

None. The six points the fifth round left open are answered in the sixth round, and the two assumptions A11 and A12 by the owner's 1B and 2B (above).
