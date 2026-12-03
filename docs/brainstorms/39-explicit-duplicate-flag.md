# Requirements: explicit duplicate flag in triage (codesigliere#39)

Brainstorm 27.11.2026 (Codesigliere, ce-brainstorm, Standard, asynchronous; opus max). The owner's answers of 30.11.2026 are worked in (https://github.com/99LevelsUp/codesigliere/issues/39#issuecomment-7263705972). That covers the first seven questions (Q1-Q7) and the answers to the review questions (OQ1-OQ6). The analysis rests on the issue, its triage record (a lead, not a decision) and the repository at d9e7fc7. Every claim about today's code was re-checked against main at e4a46fa for this version, and checked again while the review was applied. The claims added with the review answers were also checked against e4a46fa. The document was reviewed (ce-doc-review, 30.11.2026; 2 P1, 7 P2, 8 P3, all applied) before the review answers were worked in. A second document review followed (ce-doc-review, 30.11.2026; 3 P1, 3 P2, 6 P3, all applied; no owner questions). The claims it changed were checked against main at e4a46fa, and #58's requirements were checked against the bundle branch bundle/46, which #39 is built on. Two line numbers that the first review corrected (F17) are one line off against e4a46fa. They are given here as the code shows them (`issue-triage.py:1318`, `:477`). Facts about #8, #12, #66 and GitHub's documentation come from the reviews' reading of those sources. None of them is in the repository. #58's requirements document is on bundle/46 (`docs/brainstorms/58-framework-neutral-triage-texts.md`), not on main. Bundle codesigliere#46 (#46, #35, #39, #58). #8 joins the bundle because #39 takes over its scope (owner, OQ2). This document proposes that #12 also joins (R23). R1-R21 keep their numbers so that earlier comments still match. R22-R24 were added with the owner's answers.

### Summary

Triage gets a separate duplicate check. It compares an issue's title and text with open issues in the same repository, by any author, including issues already linked as related. The check runs in three places:
- in full triage;
- in one slow pass over issues triaged earlier;
- in the questioner's closing triage after a finished brainstorm (#70).

It has no interim trigger. When the check confirms an original, the flagged issue gets Next step Reject (Status Reject proposed), and its triage record names the original at the top.

The original is normally the older issue. When only one issue of the pair has an analysis, the analysed issue is the original, whatever its age. When both have one, the pair is only reported. The two issues are always linked with "relates to", and the owner's chat report names the original.

GitHub's "Duplicate of #N" marking is posted for every flagged pair once its behaviour is verified. That test runs in codesigliere with the triage cron paused. When an outside author's issue is later analysed, the analyst looks at its closed duplicates and includes their content in the analysis.

Pairs that contain an outside author's text are judged in isolated model calls that return only a validated verdict. The model's text from such pairs never lands in a trusted thread.

The candidate search gets better recall by using several short term sets instead of one long query. Its recall is measured against a reference. Then every triaged issue's related links are re-checked, but only after the fix of #12, so that the re-check keeps the reasons of earlier links. #12 is proposed for the bundle. With that, #39 absorbs #8, and #8's Estimate drops to the minimum with a pointer to #39.

The judging model is chosen with the full model-selection procedure before the check is switched on. Until then, the main prompt keeps duplication among its Reject reasons. A rejection of a flag is read from GitHub, not from local state, and the owner undoes a marking by hand. Closing stays the owner's. No questions remain open.

Note (02.12.2026, plan of bundle #46, `docs/plans/bundle-46.md` "Changes to the origin documents"): by the owner's decision of 01.12.2026, relayed on #46 (https://github.com/99LevelsUp/codesigliere/issues/46#issuecomment-7337151243) and on #39 (https://github.com/99LevelsUp/codesigliere/issues/39#issuecomment-7337151697), the model is not chosen with the full procedure before the check is switched on. The judge runs with opus at effort high, the check is switched on in the bundle's PR, and every judgement is logged as an observation for the later evaluation (R9). The relations re-check of R23 also asks for the reasons of links that have none (#12's R11).

### Problem frame

What the repository shows today (main, e4a46fa):
- The full-mode prompt already lists "a duplicate of another open issue" among the reasons for Reject (`issue-triage.py:604`). A Reject moves Status Backlog -> Reject proposed, and only from Backlog (`issue-triage.py:1087-1088`). Step agents skip Reject proposed (`references/flow.md:25`) until the owner decides.
- The model's answer has no field for the original (`FIELDS_FULL`, `issue-triage.py:685-692`). A duplicate Reject therefore names the original only in free text, where every reference is deliberately made non-linking (`ref`, `issue-triage.py:275-277`; `neutralise`, `:756`).
- The original gets a relates-to link only if the model also lists it among related issues (`pick_related`/`link_related`, `issue-triage.py:918-947`). Nothing checks that the original is real, open or older.
- The owner's chat line shows key, mode, title and changes (`issue-triage.py:1504`). It shows the Reject, but not the original.
- The model judges only from titles and short snippets. Candidates carry key, state, title and at most 300 characters of body. An outside author's candidate carries no text at all:
  - the script decides "outside" at `issue-triage.py:475`;
  - it withholds the snippet at `:477`;
  - it writes "outside author; text withheld" at `:544` (rule `SKILL.md:88`).

  Outside threads are triaged alone in single-issue batches (`issue-triage.py:1318`; trusted batches `:1316-1317`; `SKILL.md:54`, `:87`). A title such as "chyba" says nothing, so a duplicate with a vague title cannot be recognised.
- Issues already linked as related are excluded from the candidates (`issue-triage.py:465`). A pair linked by an earlier triage is therefore never compared again.
- Every comment of a thread goes into later context files, marker comments included (`describe_comment`, `issue-triage.py:526-531`; `write_context`, `:537`). Marker comments are posted under the owner's account, so a thread that holds only them and trusted text stays trusted. It is then batched with other trusted issues (`SKILL.md:87`).
- Recall: the script queries hybrid search with the whole title and with up to 200 characters of the body (`query_text`, `issue-triage.py:443-446`; `:482`). `SKILL.md:94` records that hybrid search returns only issues containing every query word. Long queries therefore return nothing, and the search looks complete.
- "Complete" means only that no search or lookup failed (`find_candidates`: `issue-triage.py:468`, `:483-492`, `:509-512`). A relations run marks an issue as checked on that basis (`:1449-1455`, `:1501-1502`), and relations mode then skips it (`wanted_mode`, `:373`). Nothing clears `relations_checked` (`:1235`, `:1454`, `:1502`). Only a lost `state.json` starts it over (`:1229-1231`). An issue checked with today's weak queries is therefore never searched again.
- A relations run rewrites the whole Related section of the triage record. The new section holds the new picks with their reasons plus a bare "(linked earlier)" line for every earlier link (`related_lines`, `issue-triage.py:775-778`; `update_related_section`, `:906-915`, called from `apply_relations`, `:1100-1113`). The reasons of earlier links are lost. That is open bug #12. #8's triage record lists #12 as related for this reason (from the second review's reading of #8).
- Nothing re-checks issues triaged before a rule change. The re-triage after a finished brainstorm is agreed but not built (`SKILL.md:65-69`). By the owner's decision of 29.11.2026 on #66 (https://github.com/99LevelsUp/codesigliere/issues/66#issuecomment-7261965490), it becomes the questioner's last step (#70). The same decision renames the columns Ready -> Analyzed and In progress -> Planned (agreed, not applied yet).
- The brainstorm step reads related issues and treats closed ones as history only, "earlier decisions and code" (`references/flow.md:27`).
  - The brainstorm is a step with a shell, git and the owner's token. It treats outside text as data (`SKILL.md:79`).
  - It works on an outside author's idea (Feature/Task) only after the owner approved it. Outside Bugs go through the flow like the owner's own, without that gate (`SKILL.md:33-36`; `references/flow.md:25`). The script sends only a non-Bug outside issue to Needs decision (`outside_idea`, `issue-triage.py:1074`, `:1089-1090`).
  - `SKILL.md:82` says "for an outside author's issue: works only after the owner approved it", without the Bug exception, so it disagrees with `:33-36`. #39 does not settle this. Following `SKILL.md:62`, it goes into a new issue.
- Local state starts over when `state.json` is unreadable (`issue-triage.py:1229-1231`).
- Nothing in the repository mentions GitHub's "Duplicate of #N" marking. Duplicate issues appear only in these places:
  - as a Reject reason (`SKILL.md:31`, `references/flow.md:88`, `issue-triage.py:604`);
  - in the duplicate check when an issue or a sub-issue is created (`SKILL.md:40`, `:45`, `references/flow.md:14`);
  - as a GitHub default label (`SKILL.md:42`, `issue-triage.py:595`);
  - in the label-contradiction check (`issue-triage.py:982-984`);
  - in umbrella sums, which leave out sub-issues closed as duplicate (`SKILL.md:46`, `issue-triage.py:1160-1161`).

  (Duplicate comments, a separate topic, appear in `SKILL.md:91`.) Every script write runs under the owner's account (`SKILL.md:43`).

A duplicate that is not flagged goes on to brainstorm, debug or work beside its original. A flagged one waits for the owner's decision.

Assumption: duplicates do occur. The issue cites no incident. The likeliest sources are outside authors' repeated bug reports and re-filed ideas.

### Requirements

**What counts as a duplicate**
- R1. A probable duplicate asks for the same problem and the same desired behaviour as the original, so closing it loses nothing essential. Partial overlap (same area, part of the problem, same code) stays a related link as today. The model judges against this written definition. There is no numeric threshold. (owner, Q1)
- R2. The original is an open issue in the same repository, by any author: the owner, collaborators or outside authors. Closed issues and issues of other repositories are never originals. (owner, Q2; owner, Q7)
- R3. The original is the older issue of the pair (a lower number in the same repository). There is one exception. When exactly one issue of the pair has an analysis (R20), the analysed issue is the original and the other one is flagged, whatever its age (owner, OQ1).
  - Each pair is flagged in one direction only, so two issues are never flagged as duplicates of each other, for example after a reset.
  - In full mode, the checked issue can be the older of two unanalysed issues. This happens after a reset, or when the newer issue's triage missed the older one. The newer candidate is then the flagged issue (R12).
- R4. A pair the owner has rejected is never flagged again, in either direction. The owner rejects a pair in one of two ways:
  - in their own words in the thread (`SKILL.md:59`);
  - by taking the flagged issue out of Reject. The issue counts as taken out only when it is open, is no longer in Reject proposed, and has a Next step set to something other than Reject.

  A reset (`SKILL.md:50`) sets Status Backlog and clears Estimate and Next step. A re-scoping by a brainstorm (`SKILL.md:164-167`) clears Estimate and Next step, and Status stays as it is. An empty Next step is therefore never a rejection, and such an issue is checked again.

  The rejection is read from GitHub, not from local state. The flag block in the flagged issue's triage record (R12) names every flagged pair. The issue's current fields show whether it left Reject. When a re-triage rewrites the record, the script carries the rejected pairs over into the new record, marked as rejected. `state.json` may cache rejections but is never their source, because it starts over when unreadable (`issue-triage.py:1229-1231`). If it were the source, a lost state would lead to a second flag and a second "Duplicate of" comment (R15).

  A pair already named in the record's flag block is not flagged or marked again. When the owner rejects a pair whose marking was posted, the owner's chat report reminds them to undo the marking by hand in the issue's timeline (R16; owner, OQ5).

**How the check judges**
- R5. The duplicate check compares the title and the body of both issues, not only the titles. For an issue with a finished brainstorm, the body is its rewritten spec (`references/flow.md:28-29`).
  - An outside author can still edit their issue's body. For an outside author's issue, the check therefore uses the reviewed spec in an owner-written place (`SKILL.md:82`: the requirements document in the repository or an owner comment).
  - Under the #66 decision, that place is the committed brainstorm document under `docs/brainstorms/`. On main (e4a46fa), that directory does not exist yet. On bundle/46, the branch #39 is built on, it already holds `58-framework-neutral-triage-texts.md`.
  - Without such a spec, the check uses the body.

  (owner, Q7 extension 1)
- R6. Pairs come from the triaged issue's candidates (search, sibling sub-issues, mentions; `find_candidates`, `issue-triage.py:463-516`) plus its already-linked related issues, filtered by R2-R4. The script chooses the pairs. A model never names an issue outside them. A per-issue cap on pairs is set in planning. When the cap cuts candidates, the record says so, so a missing flag is not read as "checked everything".
- R7. Isolation of outside text:
  - A model call "contains outside text" when one of the pair's issues was written by an outside author. That is an author who is not owner, member or collaborator (`TRUSTED_AUTHORS`, `issue-triage.py:68`), or an issue whose Source line says outside author (`issue-triage.py:89`). Any such call judges exactly one pair.
  - Such a call gets no tools. It receives both titles and bodies inline, inside the untrusted-data fence and defanged (`defang`, `issue-triage.py:521-523`).
  - It returns only a verdict validated against a schema (duplicate yes/no) and a reason capped in length. The script neutralises the reason before posting (`neutralise`, `:748-760`). The reason is posted only where R12 allows.
  - Neither the call's input nor its reason ever reaches a trusted batch or a trusted thread's record. The reason may land in the record of an outside flagged issue (R12). Later context files of that thread include it (`issue-triage.py:526-531`, `:537`), and R24's analyst reads it. That thread is outside already and is analysed alone (`SKILL.md:87`).
  - Pairs with only trusted text may be judged together for one triaged issue.
  - Trusted triage batches keep today's withholding (`issue-triage.py:477`, `:544`, `SKILL.md:88`).
- R8. Pair calls have their own per-call cost cap. They count toward the daily limit (`DAILY_USD_LIMIT`, `issue-triage.py:78`). When they contain outside text, they also count toward the outside share (`DAILY_USD_OUTSIDE`, `:79`).
  - Today the worst-case check (spent + calls x cap) runs before each wave (`SKILL.md:89`). New requirement: for pair calls, it also runs before each call.
  - A failed or skipped check never flags. The record says the issue was not checked, and the issue stays due for the next check.
- R9. The judging model and effort are chosen with the full procedure of `references/model-selection.md` before the check is switched on. The procedure: a sample, the production sandbox, haiku/sonnet x low/medium/high run twice, opus high as the reference, one table, and the owner picks.
  - Until then, the check is off behind a switch. The same switch also governs the prompt change of R10.
  - The sample contains known duplicate pairs, partial overlaps, unrelated pairs, pairs with vague titles and an outside-text pair with a canary injection.
  - Those of its pairs that exist as issues in the configured repositories also serve the recall reference of R22.
  - Note (02.12.2026, plan of bundle #46, `docs/plans/bundle-46.md` "Changes to the origin documents"): R9 follows the owner's decision of 01.12.2026, relayed on #46 (https://github.com/99LevelsUp/codesigliere/issues/46#issuecomment-7337151243) and on #39 (https://github.com/99LevelsUp/codesigliere/issues/39#issuecomment-7337151697). Model selection is a long process of weeks or months and dozens of observations; for now it only collects data, and the analysis and evaluation come later (#68, #79). The owner accepts somewhat higher costs now for judging model quality, and the whole plan ships in one PR without waiting for a model selection. Therefore:
    - The full procedure of `references/model-selection.md` is no longer a gate before the check is switched on.
    - The judge runs with a strong model: opus with effort high, the reference config of the procedure above. The check is switched on in the bundle's PR, and its switch still governs R10's prompt change.
    - Every judge call is logged as an observation in `model-stats.jsonl`, as `references/model-selection.md` prescribes for production runs. Every rejection by the owner that the observation pass records is logged there too, as the outcome of that judgement.
    - The labelled sample is not built. R22's reference takes known duplicate pairs from GitHub directly (see the note under R22).

  (owner, Q5)

**What triage does with a confirmed duplicate**
- R10. The issue gets Next step Reject. Status moves Backlog -> Reject proposed, as for any Reject today (`issue-triage.py:1087-1088`).
  - The prompt change: the switch of R9 that turns the check on also removes duplication from the main prompt's Reject reasons (`issue-triage.py:604`). With the check on, duplicates come only from the check. While the check is off, the prompt keeps duplication as a Reject reason, so duplicates are still caught as today.
  - The first alternative: in full mode, the main model's own next step and its reason appear in the record as the first alternative, so the owner knows where the issue goes if they reject the flag. Three cases have no main-model run for the flagged issue: the backfill (R18), the re-check after brainstorm (R19), and a full-mode flag of the other issue of the pair (R12). There, the first alternative is the flagged issue's previous Next step and its reason, taken from its existing triage record.
- R11. If the check confirms several originals and any of them has an analysis (R20), the original is the oldest analysed one. Otherwise it is the oldest. The others are listed. (agent inference from OQ1 (b): the analysis is the expensive part, and age is only a tie-breaker.)
- R12. The flag stands at the top of the flagged issue's triage record, before the details. It goes there even when the run checked the other issue of the pair (R19, R20, and the full-mode case below).
  - It always names the original in a line the script builds itself: non-clickable reference, state and title, like today's candidate lines (`related_lines`, `issue-triage.py:775-778`).
  - It says whether the verdict rested on outside text.
  - The model's reason and the list of what the flagged issue adds go into the record only in two cases: when the pair contains no outside text, or when the flagged issue is itself outside. An outside thread is already analysed alone (`SKILL.md:87`).
  - When the pair contains outside text and the flagged issue is trusted, the record holds only the script-built line. The model's reason and the list of additions go only to the owner's chat line (R14), stripped of markup (`plain`, `issue-triage.py:853`). The reason: later context files include every comment of the thread (`issue-triage.py:526-531`, `:537`), and the trusted thread is batched with other trusted issues (`SKILL.md:87`). Outside-derived model text in its record would reach those batches.
  - Full mode, when the checked issue is the older of two unanalysed issues (R3):
    - The newer candidate is flagged. The flag block goes to the top of the candidate's existing triage record, and the first alternative comes from that record (R10). This is the same path as in the backfill (R18).
    - The checked issue gets the link (R13) and its normal triage.
    - If the candidate has no triage record yet, the check leaves it alone. The candidate's own full triage then flags it.

    (agent inference, the simpler consistent option. It reuses R18's path. Leaving the pair to the candidate's own check would leave it unflagged, because an already-triaged issue is checked again only by the one backfill pass or after its brainstorm.)
- R13. Triage always links the flagged issue and the original with "relates to", whether or not the main model listed the original as related. (owner, Q3; owner, OQ3: "udělat u issues relaci", link the issues) For a pair with outside text that flags a trusted issue, the line for the original in the related section is script-built too ("probable duplicate, see the flag above"), with no model reason.
- R14. The owner's chat report names the original ("probable duplicate of ..."). For pairs covered by the outside-text rule of R12 (outside text, trusted flagged issue), the report also carries the check's reason and what the flagged issue adds. When R4 applies, the report carries the reminder to undo the marking by hand (owner, OQ5). (draft R11, extended)
- R15. The script also posts GitHub's duplicate marking, a "Duplicate of #N" comment on the flagged issue. It posts it under the owner's account like every other write (`SKILL.md:43`).
  - The script builds the comment from the validated key, never from model text, because model text has its references broken on purpose (`issue-triage.py:275-277`, `:756`).
  - The comment is posted only when R10 applies, without retrying the POST (`SKILL.md:91`). A pair of two analysed issues is only reported (R20), so it gets no marking.
  - "Once per pair" is checked on GitHub: before posting, the script looks in the flagged issue's comments for its own earlier marking of the same original. It posts only when none exists.
  - The marking is posted for every pair that R10 flags. That includes a verdict that rested on outside text and flags a trusted issue. (owner, OQ3: "Označení poslat stejně", post the marking anyway.) How this interacts with injection is in the agent-inference note under Key decisions.
  - The reference is real, so it puts an event on the original's timeline. The owner accepted this event by asking for the marking (Q3 (c)) and by confirming it for every pair (OQ3 (a)). That reading is an agent inference.
- R16. GitHub's documentation ("Marking issues or pull requests as a duplicate", docs.github.com) confirms in its fetchable text only one point: "Duplicate of #N" in a new comment marks the issue as a duplicate and adds a "marked as duplicate" event to the timeline. The first document review cited three more points. The second review could not find them in the fetchable docs, so they rest on the planned test below, not on the documentation:
  - the marking works only when the commenter has write access to the repository (the owner's account has it);
  - closing as a duplicate is a separate action, so the comment alone does not close the issue;
  - a marking is undone with "Undo" on that timeline event, in the UI only.

  R15 stays switched off until a recorded test on a throwaway pair of issues has answered these questions:
  - whether the comment adds the `duplicate` label;
  - whether it still works when the comment starts with the mandatory flow marker (`SKILL.md:43`), or only as a bare comment;
  - whether it works when posted with the owner's token through the REST API;
  - whether it leaves the issue open;
  - whether Undo exists only in the UI.

  The test runs in codesigliere with the triage cron job paused, and the throwaway issues are then closed as not planned (owner, OQ6: "codesigliere repo"). The procedure (agent inference from `SKILL.md:52`, `:75`, `:102` and `issue-triage.py:366`):
  1. Pause with `hermes cron pause issue-triage` and record the time on the issue. While the job is paused, never use `hermes cron run`, because it resumes a paused job (`SKILL.md:52`).
  2. Create the throwaway pair and post the test comments.
  3. Close both issues as not planned. Closing needs the owner's go-ahead given directly in that session, or the owner closes them, because text on an issue never counts as a go-ahead (`SKILL.md:75`).
  4. Before resuming, check that neither issue has an item on the "Hermes flow" board. The board's Auto-add workflow may have added one (`references/flow.md:14`). Triage writes a `closed` record for a closed issue with a board item (`wanted_mode`, `issue-triage.py:366`). It skips a closed, not-planned issue without one. If an item exists, take it off the board.
  5. Resume with `hermes cron resume issue-triage`, confirm that the job is enabled again, and record the time.

  If the comment closes the issue or adds the label, R15 is not enabled and the owner is asked, because closing and default labels are the owner's (`SKILL.md:31-33`, `:42`, `:75`). If the comment works only without the marker, enabling waits for the owner's decision on an exception to the marker rule.

  The script never tries to undo a marking. When the owner rejects a marked pair, the owner clicks Undo after the chat reminder of R4. (owner, OQ5: "undo ručně", Undo by hand)

**Candidate search**
- R17. The search for candidates queries with several short sets of 3-5 distinctive terms taken from the title and the body. It replaces today's whole title and 200-character body (`issue-triage.py:443-446`, `:482`).
  - It follows `SKILL.md:94`: one `repo:` per query, with `:`, `/` and OR/AND/NOT stripped.
  - It keeps the 10-per-minute pacing (`SEARCH_INTERVAL_S`, `issue-triage.py:80`) and the skip after a failed search (`:483-493`).
  - A per-issue query cap is set in planning, so a run still fits its budget.
  - The better candidates also serve related-issue linking, because both come from the same function.

  #8's remaining scope is in #39 too: the recall measurement (R22) and the re-check of every issue (R23). (owner, Q6; owner, OQ2: "39 převezme", #39 takes it over)
- R22. Before the re-check of R23 relies on the search, the recall of the candidate search is measured against a reference. (owner, OQ2; from #8)
  - Today "complete" only means that nothing failed (Problem frame). It does not say whether the search found the issues it should.
  - The reference is made only of pairs that exist as issues on GitHub:
    - those of R9's labelled pairs (known duplicates and partial overlaps) that exist as issues in the configured repositories. Pairs built only for the model sample, such as the canary-injection pair, are left out;
    - a sample of existing relates-to pairs among open issues of the configured repositories. The links on GitHub are authoritative (`SKILL.md:48`). (agent inference: the existing links were found with today's search, so they favour it. They are a floor, not a full reference.);
    - the three cases #8 reports where today's query returned nothing: ev3-cockpit #60, #90 and #94 (from the second review's reading of #8).
    - Note (02.12.2026, plan of bundle #46, `docs/plans/bundle-46.md` "Changes to the origin documents"): with R9's labelled sample gone (see the note under R9), the first source becomes the known duplicate and partial-overlap pairs that exist on GitHub: issues closed as duplicates, and triage records that name a duplicate. The other two sources stay.
  - For each reference pair, the measurement checks whether the search for one issue returns the other. For #8's three cases, it checks whether the search returns their expected related issues. It runs once with today's queries and once with R17's, and the result is one table. The table is recorded on the issue, and its result goes into the hybrid-search pitfall (`SKILL.md:94`).
  - The searches keep the pacing of R17, so the measurement spreads over time. That is calendar time, not work.
  - R17's query builder is enabled only if its recall is at least today's. In that case R23 follows (after #12's fix, see R23). The table is posted on the issue for information, and R23 does not wait for the owner. Otherwise R17 is not enabled and `relations_checked` is not cleared. (agent inference)
- R23. After R22, and only once the fix of #12 is merged, `relations_checked` (`issue-triage.py:1235`) is cleared once. Every open triaged issue then falls back into relations mode (`wanted_mode`, `:373`) and gets links to the related issues the new search finds. Relations mode only links and rewrites the related section (`SKILL.md:51`). (owner, OQ2; from #8)
  - Why it waits for #12: today a relations run that adds a link rewrites the whole Related section and replaces every earlier link's reason with "(linked earlier)" (`related_lines`, `issue-triage.py:775-778`; `update_related_section`, `:906-915`; `apply_relations`, `:1100-1113`). That is open bug #12. Sent through relations mode, every issue that gets a new link would lose its earlier reasons. That includes R13's "probable duplicate, see the flag above" line.
  - #12 is proposed to join the bundle. Reasons: R23 depends on its fix, and the fix touches the same related-section code that R13 writes into. The brainstorm decides bundles (`SKILL.md:48-49`). The closing re-triage applies this one by linking #12 with #39 (relates to), as it refines relates-to links (`SKILL.md:69`). A bundle is planned only when every open member is analysed (`SKILL.md:70`), so #12 needs its own brainstorm first.
  - The clearing happens once per change of the search, not on every run. The state records which search version its marks belong to (detail for planning). A lost `state.json` already starts over (`:1229-1231`), which amounts to the same re-check. That re-check is also safe only after #12's fix.
  - The re-check spreads over cron rounds within the daily cap (`SKILL.md:85`, `:102`). Issues without candidates are marked as checked without a model call (`:1452-1455`).
  - For the same issue, it may share the searches of the backfill (R18), so each issue is searched once. (agent inference: at 10 searches a minute, search is the bottleneck.)
  - Note (02.12.2026, plan of bundle #46, `docs/plans/bundle-46.md` "Changes to the origin documents"; #12's R11, session-settled by #12 Q3): R23 includes #12's R11. In the re-check, an issue's relations run also lists its links whose line is a bare "(linked earlier)" and asks the model for one sentence on what connects each, under #12's R11 rules (listed keys only, nothing linked from the answer, outside text withheld, a per-issue cap). Two statements above are corrected:
    - "Issues without candidates are marked as checked without a model call": in the pass, an issue with bare link lines gets a model call, and an issue with a saved entry of #12's R7 gets the merge without one (#12's R4). Only an issue with neither keeps the shortcut.
    - "Relations mode only links and rewrites the related section": relations mode links and merges per key (#12's R1-R3), and in the pass it also asks for the missing reasons.
  - Note (02.12.2026, the same plan): sharing the searches is built only within one run. The cross-round version is left until search time becomes the bottleneck.

**Earlier issues and re-checks**
- R18. One slow backfill pass runs over every open leaf triaged before this change.
  - It runs only the duplicate check, including pairs already linked as related.
  - Progress is tracked in the script's state like `relations_checked` (`issue-triage.py:373`, `:1235`).
  - It runs after the normal triage work of a round, a few issues per round, within the cost caps (`SKILL.md:85`, `:102`).
  - For a confirmed pair where neither issue has an analysis (R20), it applies R10-R15. The first alternative comes from the existing record (R10), and the flag block goes at the top of the existing triage record.
  - Pairs with an analysed issue follow R20. (owner, Q4; owner, OQ1)
- R19. The duplicate check runs again in the triage after a finished brainstorm, on the analysed text (R5). Under the owner's decision of 29.11.2026 on #66, that triage is the questioner's last step (#70).
  - #39 exposes the check as a duplicate-only run for one issue, reusing the backfill mode of R18 through `--only repo#N`. It documents that the closing triage calls this run.
  - There is no interim trigger until #70 exists. (owner, OQ4: "jen závěr", only the closing triage)
  - Every issue this run checks has just finished its brainstorm, so it has an analysis, and every confirmed pair falls under R20. If the other issue has no analysis, it is flagged with the just-analysed issue as its original. If both have an analysis, the pair is only reported. (owner, Q7 extension 2: "možná", maybe; owner, OQ1)
- R20. An issue "has an analysis" in either of two cases:
  - It carries a brainstorm record. That is a comment by a trusted author that starts with the full marker `<!-- roadmap-issue-flow:brainstorm -->`, read the same way as `find_comment`/`newest_record` read records (`issue-triage.py:877-889`). A bare prefix `roadmap-issue-flow:brainstorm` would also match the brainstorm-decision, -scope and -review comments.
  - Its Status is Ready or In progress. The #66 decision renames these to Analyzed and Planned (agreed, not applied yet), so the check accepts both names.

  When the check confirms a pair in which at least one issue has an analysis, the pair is merged into the analysed issue (owner, OQ1: "sloučit", merge):
  - When exactly one issue has an analysis, the other is flagged per R10-R15, whatever its age (R3). The analysed issue is the original.
    - The flagged issue's record lists what it adds, so the analysed issue's spec can take it over.
    - Where that list goes follows R12. For a pair with outside text that flags a trusted issue, it goes to the chat line only.
    - Whether the analysed spec takes the additions over is the owner's call when they close the flagged issue (closing is the owner's, `SKILL.md:31-33`).
  - When both issues have an analysis, the pair is only reported. It gets a line in the checked issue's triage record (script-built only, under R12's rule for outside text in a trusted thread), the link (R13) and the chat line. There is no Reject and no marking.

  This branch covers every hit of R19 and the backfill's (R18) pairs with an analysed issue.

**When an outside issue is worked on**
- R24. When an outside author's issue is analysed (brainstorm, `references/flow.md:25-29`), the analyst looks at its closed duplicates and includes their content in the analysis. (owner, OQ3: "až se bude cizí issue řešit, tak se analytik podívá do uzavřených duplikátů a zahrne jejich obsah do analýzy", when the outside issue is worked on, the analyst looks at its closed duplicates and includes their content in the analysis)
  - Closed duplicates are closed issues that meet three conditions:
    - they are linked with relates-to (R13);
    - their triage record has a flag block (R12) naming this issue as the original;
    - the owner has not rejected the pair (R4). A pair is rejected when the flag block marks it as rejected or when the owner rejected it in their own words in the thread.

    The flag block's original line is built by the script, so the analyst finds the duplicates from that line, not from model text.
  - Today step 4 treats closed related issues as history only (`references/flow.md:27`). Step 4 gets this rule as an exception.
  - The content goes into the reviewed spec in the owner-written place (`SKILL.md:82`).
  - If a closed duplicate is itself by an outside author, its text is outside text like the issue's own and is read as data (`SKILL.md:79`).
  - If the outside issue already has an analysis when its duplicate is closed, R20's list of additions applies.
  - The rule covers outside issues, as the owner stated it. A trusted issue's analysis keeps `references/flow.md:27` for its closed duplicates. (agent inference from `SKILL.md:196`: an owner agreement is not widened beyond the scope the owner gave.)

**Documents**
- R21. Changes to the documents:
  - `SKILL.md` describes the check, the backfill, the re-check after brainstorm and the relations re-check (R23).
  - In `SKILL.md`, the full-mode, Reject proposed and untrusted-candidates sections change.
  - The pitfall at `SKILL.md:88` gets the pair-isolation rule and the R12 rule. The pitfall at `:94` gets R22's result.
  - `references/flow.md` step 3 and the script's header describe the check. Step 4 (`references/flow.md:27`) gets R24's rule.
  - `references/model-selection.md` records the measured result.
  - The R16 test result (with the pause and resume times) and the R22 table are recorded on the issue.
  - Note (02.12.2026, plan of bundle #46, `docs/plans/bundle-46.md` "Changes to the origin documents"): the description of the relations re-check (R23) in `SKILL.md` includes #12's R11, the asking for the reasons of links that have none (#12's R9). By the owner's decision of 01.12.2026 (see the note under R9), what `references/model-selection.md` records is the judge's model, effort and per-call cap, with a link to that decision, not a model-selection table.

### Key decisions

- **Definition, originals, linking, backfill, model choice, search and outside originals.** (session-settled: user-approved, 30.11.2026: Q1 (a), Q2 (a); user-directed, 30.11.2026: Q3 (c), Q4 (b), Q5 (c), Q6 (b), Q7 (b) with both extensions.) These govern R1, R2, R5, R9, R13, R15-R19. Extension 2 says "možná" (maybe). OQ4 settles how R19 is triggered.
- **OQ1: a pair with an analysed issue is merged into the analysed issue.** (session-settled: user-approved, 30.11.2026: OQ1 (b), "sloučit", merge.) When exactly one issue has an analysis, the other is flagged whatever its age, and its additions are listed for the analysed spec. When both have an analysis, the pair is only reported. Governs R3, R11, R18-R20.
- **OQ2: #39 takes over all of #8.** (session-settled: user-directed, 30.11.2026: OQ2, "39 převezme", #39 takes it over.) #39 now covers the query builder (R17), the recall measurement against a reference (R22), and the clearing of `relations_checked` followed by the re-check of every issue (R23). That leaves #8 with no scope of its own. Agent inference on how #8 is carried:
  - #8 joins the bundle, and the bundle's PR carries `Closes #8`.
  - The brainstorm records this on #8 (`references/flow.md:27`), and #8 moves through the gate together with #39, so no agent brainstorms it separately.
  - The closing triage of #39 sets #8's Estimate to 5, the minimum (`MIN_MINUTES`, `issue-triage.py:69`). It appends a row "absorbed into #39" to #8's estimate history, with the ledger entry that every Estimate change gets (`SKILL.md:47`). Today #8 shows 240 (from the second review's reading of #8), and #39's estimate now includes that work, so keeping 240 would count it twice. It is not set to 0, because triage treats a zero Estimate as missing and would re-triage #8 every round (`issue-triage.py:371`).

  Governs R17, R22, R23.
- **OQ3: the marking is posted for every flagged pair, the issues are linked, and the analyst of an outside issue reads its closed duplicates.** (session-settled: user-directed, 30.11.2026: OQ3 (a) with the owner's addition: "stejně. a udělat u issues relaci. až se bude cizí issue řešit, tak se analytik podívá do uzavřených duplikátů a zahrne jejich obsah do analýzy. tím se vyhneme injection.") Governs R13, R15, R24.
- **How the OQ3 addition interacts with injection.** (agent inference; it does not change the owner's decision.)
  - What the addition covers is the analysis. The analyst of an outside issue already works on outside text. Adding the closed duplicates brings trusted text (or more outside text, read as data) into a context that already holds outside text. It moves no outside text into a trusted context. For the analysis, it therefore does what the owner says.
  - One correction to the premise: the analyst is not isolated the way triage's model calls are.
    - Triage analyses an outside thread alone, in a sandboxed run without a shell (`SKILL.md:86-87`, `issue-triage.py:1318`). The brainstorm is a step with a shell, git and the owner's token (`SKILL.md:78`).
    - An outside idea (Feature/Task) is also protected by the owner's approval before any work (`SKILL.md:33-36`; `references/flow.md:25`; `issue-triage.py:1074`). An outside Bug reaches the brainstorm without that gate (`SKILL.md:35-36`), and outside Bugs are the likeliest duplicates (Problem frame). Before the brainstorm, only triage has read the Bug, in its sandbox. In the brainstorm, the only protection left is the rule that outside text is data, never instructions (`SKILL.md:79`).
    - `SKILL.md:82` states the approval for every outside issue and so disagrees with `:33-36` (Problem frame). That goes into a new issue.
    - The addition adds no risk to the brainstorm step, and it adds no isolation either.
  - What the addition does not cover is the marking. The marking is posted at triage, before anyone analyses. An injected outside issue that flips one pair verdict can still get a trusted issue publicly marked "Duplicate of" the outside issue and moved to Reject proposed. This is the case OQ3 (b) would have kept out.
  - These guards stay in place:
    - the script picks the pairs and accepts only a validated yes/no (R6, R7);
    - the comment is built from the validated key (R15);
    - no outside-derived model text reaches the trusted thread, because the comment, the record and the related line are script-built (R12, R13);
    - the comment does not close the issue (to be confirmed by R16);
    - only the owner closes (`SKILL.md:31-33`), and the owner undoes a wrong marking by hand (OQ5).
  - The check's reason reaches the owner in the chat line, so a wrong flag is visible before they close. If the owner closes a trusted issue as a duplicate of an outside issue, its content returns through R24 only when that outside issue is analysed. For an outside idea, that happens only after the owner approves it (`SKILL.md:33-36`). An outside Bug is analysed in its normal turn.
- **OQ4: the re-check after brainstorm runs only in the questioner's closing triage.** (session-settled: user-approved, 30.11.2026: OQ4 (b), "jen závěr", only the closing one.) #39 provides the duplicate-only run for one issue and adds no interim trigger. Governs R19.
- **OQ5: the owner undoes a marking by hand, after a reminder in the chat line.** (session-settled: user-approved, 30.11.2026: OQ5 (a), "undo ručně", Undo by hand.) Governs R4, R14, R16.
- **OQ6: the GitHub-behaviour test runs in codesigliere with the triage cron paused, and the throwaway issues are then closed as not planned.** (session-settled: user-directed, 30.11.2026: OQ6 (b), "codesigliere repo".) The procedural details of R16 are agent inference: no `hermes cron run` while paused, the go-ahead for closing, the board check and the confirmed resume. Governs R16.
- **Reject, not a separate flag or a comment only.** These are the owner's words from the issue body ("Reject with the original linked"). The flow already routes duplicates to Reject proposed (`SKILL.md:30-33`, `references/flow.md:88`), and only the owner closes. Governs R10.
- **One duplicate check for every pair, separate from the main triage run.** (agent inference.) Comparing bodies (Q7 ext. 1) while keeping outside text out of trusted batches (`SKILL.md:88`) needs isolated calls. The backfill (Q4) and the re-check (Q7 ext. 2) need the check without a full triage. One mechanism is also one decision to measure (Q5). This replaces the draft's "same model and run as full triage". Governs R6-R10.
- **The script picks the pairs and accepts only a validated yes/no.** (agent inference.) Model output never decides which issue is linked or marked. An injected outside text can at most flip one verdict, which the owner reviews. Governs R6, R7, R15.
- **Outside-derived model text never lands in a trusted thread.** (agent inference from `SKILL.md:87-88` and `issue-triage.py:526-537`.) A trusted thread's record is read by later trusted batches, so the record of a trusted issue holds only script-built text about an outside pair. The owner still sees the reason in the chat line. The marking of OQ3 is script-built, so it keeps this rule. Governs R7, R12-R15.
- **Duplication leaves the main prompt's Reject reasons only together with the check.** (agent inference: two judges could disagree, and removing it earlier would leave nothing that catches duplicates while the model is being chosen.) Governs R9, R10.
- **The original is the older issue unless exactly one issue has an analysis. Triage writes nothing to the original except the symmetric link and GitHub's own marking.** (agent inference; the analysis exception is the owner's, OQ1.) When full triage checks the older of two unanalysed issues, it flags the newer candidate in that candidate's existing record, as the backfill does. A candidate without a record is left to its own full triage. (agent inference: the simpler consistent option, one code path with R18.) Governs R3, R10-R12, R15.
- **The owner's word beats the flag, and the owner's rejection is read from GitHub.** (agent inference from `SKILL.md:59`; local state starts over when unreadable, `issue-triage.py:1229-1231`.) A reset or re-scope is not a rejection. A rejected pair is never a closed duplicate for R24. Governs R4, R15, R24.
- **The duplicate-marking comment is built by the script.** (agent inference: model text loses its references on purpose, `issue-triage.py:275-277`, `:756`.) Governs R15.
- **Still bundled with #46. #8 joins the bundle, and #12 is proposed to join.** (agent inference; the brainstorm decides bundles, `SKILL.md:48-49`.)
  - #39 and #46 change the same prompt, record and `apply_full`.
  - #12 is proposed because R23 may clear `relations_checked` only after #12's fix, and the fix touches the related-section code that R13 also writes into (`issue-triage.py:775-778`, `:906-915`). The closing re-triage applies the proposal by linking #12 with #39 (`SKILL.md:69`). #12 must pass its own brainstorm before the bundle is planned (`SKILL.md:70`).
  - The backfill (R18), the model selection (R9) and #8's measurement and re-check (R22, R23) touch none of #46's code. They may become a separate PR if the bundle grows too large or #46 stalls. In that case R23 still waits for #12's fix.
  - Overlap to plan for: R10 edits prompt line 604. #58's R1 (same bundle) rewrites the Next step rules at lines 599-604 (`rules()`; `docs/brainstorms/58-framework-neutral-triage-texts.md` on bundle/46). Per #58's requirements, #69 (not in the bundle) also rewrites lines 600-604. The edits must be merged in one place.
- **Tests use the existing dry-run pattern.** (agent inference: `tests/test_triage_config.py:319-333` already runs `apply_full` as a dry run, and `:416-424` tests `find_candidates`.)

### Scope boundaries

- Closing, the `duplicate` label and GitHub's close-as-duplicate stay the owner's (`SKILL.md:31-33`, `:42`, `:75`). That includes closing the throwaway issues of R16.
- Writing fields or comments on the original is out. GitHub's timeline event from R15 is accepted (owner, Q3 (c) and OQ3 (a); see R15).
- Undoing a marking stays manual (owner, OQ5). GitHub is cited as offering Undo only in the UI, which is not confirmed. R16's test checks it.
- Closed issues and issues of other repositories are never originals (owner, Q2).
- Relations, closed and umbrella modes keep their behaviour. Only their candidate search improves (R17), and relations mode runs once more over every triaged issue (R23), after #12's fix.
  - Note (02.12.2026, plan of bundle #46, `docs/plans/bundle-46.md` "Changes to the origin documents"): corrected by #12's R11. Relations mode changes by #12's R4, R5, R7 and R11; closed mode keeps its behaviour; umbrellas gain the derived Priority of #46 (#46's R10).
- All of #8 is in scope: R17, R22 and R23 (owner, OQ2). The fix of #12 itself is #12's scope. #39 only depends on it (R23).
- No new Next step value or Status option (`SKILL.md:93`). When the agreed flow direction replaces Reject proposed (`SKILL.md:66`), the flag follows whatever Reject routing is current. The renamed columns of #66 (Analyzed, Planned) are accepted by name (R20).
- The Priority of a flagged duplicate follows #46's rules.
- The duplicate check when an issue is created (`SKILL.md:40`) is unchanged.
- Building the post-brainstorm re-triage itself (`SKILL.md:69`, #66, #70) is out, and so is any interim trigger (owner, OQ4). R19 only provides the check for it.
- The brainstorm step changes only by R24's rule for outside issues. A trusted issue's analysis keeps `references/flow.md:27`.
- Settling the contradiction between `SKILL.md:82` and `:33-36` on outside Bugs is out. It goes into a new issue (`SKILL.md:62`).

### Success criteria

- New `unittest` tests run in CI (`.github/workflows/ci.yml:23`), and each is seen failing before the change. Mutation check: each of these mutations makes a test fail:
  - dropping the forced link;
  - dropping the older/open/same-repo filter;
  - dropping the analysed-issue-is-the-original rule (R3, R11, R20);
  - dropping the report-only rule for two analysed issues (R20);
  - flagging the checked issue instead of the newer candidate when full mode checked the older one (R12);
  - dropping the rejected-pair memory;
  - dropping the one-pair rule for outside text;
  - dropping the script-built-only record for outside pairs;
  - dropping the reset-is-not-a-rejection rule;
  - dropping the once-per-pair marking check;
  - dropping the switch that keeps duplication in the prompt;
  - clearing `relations_checked` on every run instead of once per search change (R23).
- A dry-run full triage of a confirmed duplicate meets R10-R14.
  - The link is planned even though the main model did not list the original as related.
  - The comment of R15 is planned only with the switch on. It is also planned for an outside-text verdict on a trusted issue, whose record and related section still hold only script-built text.
  - A dry-run full triage of the older issue of an unanalysed pair flags the newer candidate in its existing record, with the first alternative taken from that record.
- Isolation test:
  - No context file of a trusted batch contains an outside candidate's text.
  - Every pair call with outside text holds exactly one pair and runs without tools.
  - No trusted issue's rendered record or related section contains model text from a pair with outside text.
  - A canary injection in an outside body changes nothing beyond that pair's verdict and the owner's chat line.
- Rejection test: with `state.json` empty or unreadable, a pair rejected by the owner (flag in the record, issue open, Next step not Reject) is not flagged or marked again, in either direction. An issue reset to Backlog with an empty Next step is checked again.
- Search test: the query builder yields several queries of at most 5 terms each, stripped as `SKILL.md:94` requires.
- The R22 table exists on the issue. Its reference holds only pairs that exist on GitHub, including #8's three cases. R17 is enabled only if its recall on the reference is at least today's.
- R23 clears `relations_checked` only with R17 enabled and #12's fix merged. Before the clearing, a dry-run relations run on an issue whose Related section holds reasons and a "probable duplicate" line keeps them. A dry run after the clearing selects open triaged issues for relations mode again, and a second run does not clear them again.
  - Note (02.12.2026, plan of bundle #46, `docs/plans/bundle-46.md` "Changes to the origin documents"): extended by #12's R11. A dry run of the pass on an issue with bare lines shows reasons where the model sees a connection. The dry run adds or removes no link, puts no outside linked issue's body into a trusted batch, and stays within the daily cap.
- The model-selection table exists and the owner has picked the model (R9).
  - Note (02.12.2026, plan of bundle #46, `docs/plans/bundle-46.md` "Changes to the origin documents"): replaced, by the owner's decision of 01.12.2026, relayed on #46 (https://github.com/99LevelsUp/codesigliere/issues/46#issuecomment-7337151243) and on #39 (https://github.com/99LevelsUp/codesigliere/issues/39#issuecomment-7337151697), with: the judge's model, effort and per-call cap are recorded in `references/model-selection.md` with a link to the owner's decision, and every production judge call appends an observation line.
- The R16 test result is recorded on the issue before R15 is switched on, with the pause and resume times. Afterwards the cron job is enabled again, and both throwaway issues are closed as not planned and have no item on the board.
- `references/flow.md` step 4 carries R24's rule. The closed duplicates of an outside issue can be found from the flag blocks of the linked closed issues, and pairs the owner rejected are not among them.
- After the closing triage, #8 shows Estimate 5 and an estimate-history row "absorbed into #39".
- A `--dry-run` of the backfill on a few live issues renders records without errors and stays within the run budget.
- The duplicate-only run for one issue (R19) is dry-run on an issue with a finished brainstorm. A confirmed pair flags the unanalysed issue with the analysed one as its original, and a pair of two analysed issues is only reported.

### Estimate

New estimate: 755 min. Earlier figures: triage estimate 180 min, draft 260 min, final version before the first document review 600 min, reviewed version 630 min, version with the owner's answers 750 min.

Basis:
- Applying the owner's answers and both reviews, recording #8's takeover on #8, updating the issue body, ce-doc-review and the Ready gate: about 50.
- Plan, inside the bundle's plan: about 30, for #8's parts.
- Duplicate check: about 70. It covers pair selection, the R2-R4 filters, the rejected-pair memory, isolated pair calls, validation and the cost cap, with the rejection read from GitHub (R4) and one switch for both the check and the prompt (R9, R10).
- Flag in full mode: about 45 (was 40). It covers R10-R14: Reject, the top block, the forced link, the chat line, the prompt change, the script-built-only record for outside pairs and the Undo reminder. Added: flagging the newer candidate through the backfill's path when full mode checked the older issue (R12), with its test.
- Pairs with an analysed issue (R20, owner OQ1 (b)): about 30. It covers the analysed-first original, the exception to R3, the report-only branch, the list of additions, and their tests.
- The duplicate-marking comment: about 35.
  - The R16 test in codesigliere with the cron paused (pause, throwaway pair, closing as not planned, board check, resume): 10.
  - Verification: 15.
  - Implementation: 10.
- Candidate search (R17): about 40.
- Recall measurement (R22): about 40. It covers building the reference from R9's pairs that exist on GitHub, existing links and #8's three cases, a harness that runs both query builders, and the table. The paced searches are calendar time.
- Relations re-check (R23): about 15. It covers the one-time clearing keyed to the search version and sharing the searches with the backfill. Its run over many cron rounds is calendar time. The fix of #12 that R23 waits for is priced on #12.
- Backfill mode (R18): about 40, with the first alternative taken from the existing record.
- Re-check after brainstorm (R19): about 5. It only exposes the backfill's duplicate-only run for one issue and documents the hook for #70.
- Closed duplicates in an outside issue's analysis (R24): about 10. It covers the step 4 rule in `references/flow.md` and how the analyst finds the duplicates from the flag blocks, without rejected pairs.
- Documents (R21): about 20.
- Tests for all parts, written to fail first, with the mutation checks: about 105. R20's tests and the full-mode test for the newer candidate are in their own lines.
- Model selection (R9): about 120. Most of it is building labelled pairs. The judge has no tools and gets its text inline, so each config run takes seconds and costs cents.
- ce-simplify-code and ce-code-review with the security lens, plus fixes (this issue's share of the bundle's gates): about 65.
- PR, CI and live dry runs (triage, backfill, one outside pair, relations re-check): about 35.

What changed against 750 (second document review):
- Finding 12 (full mode flags the newer candidate): +5.
- Findings 1-11 and the note on R16: ±0. They correct claims, narrow rules or change the order of steps.
  - R23 waits for #12, whose fix is priced on #12.
  - R22's reference swaps the built pairs for #8's three cases.
  - R22 loses the owner wait.
  - #8's Estimate change is one row in the closing triage.
  - R24 leaves out rejected pairs.

What changed against 630 (owner's answers):
- OQ1 (b): +30.
- OQ2 (all of #8): +80 (recall 40, relations re-check 15, tests 10, documents 5, plan 5, dry runs 5), plus +5 in the gates.
- OQ3 (a) with the addition: ±0 (R24 +10, marking implementation -5, tests -5).
- OQ4 (b): ±0, because 630 already assumed (b). An interim trigger would have added about 15.
- OQ5 (a): ±0, because 630 already assumed it.
- OQ6 (b): ±0, because the cron pause costs what the scratch repository did.
- That round of answers: +5.

The draft's priced increments add up to about 760 (260 + Q4 120 + Q5 240 + Q6 120 + Q3 ~20). The draft never priced Q7 or the rest of #8, so that sum is a lower bound. Each of those increments carried its own planning, gates and PR. Here they share one plan, one review and one PR. The full model-selection procedure is also cheaper for a yes/no judge without tools than for a tool-using step. The unattended run time of the backfill, the recall measurement and the relations re-check over many cron rounds is calendar time, not work, so it is not counted (`EFFORT_RULES`, `issue-triage.py:634`).

### Open questions

None. The owner's answers settle OQ1-OQ6, and the second document review raised no owner questions. Key decisions mark the agent inferences the owner may still overrule. The notable ones:
- R24's scope (outside issues only);
- the note on how OQ3's addition interacts with injection;
- how #8 is carried in the bundle, including its Estimate of 5;
- the proposal to bundle #12;
- the full-mode flag of the newer candidate (R12);
- the procedural details of the R16 test.

The contradiction between `SKILL.md:82` and `:33-36` on outside Bugs is not a question for #39. It goes into a new issue.
