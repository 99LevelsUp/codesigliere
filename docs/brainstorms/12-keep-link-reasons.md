# Requirements: keep the reasons of earlier related links (codesigliere#12)

Brainstorm 30.11.2026 (Codesigliere, ce-brainstorm, Lightweight, asynchronous; opus high). The owner's answers of 30.11.2026, relayed from Telegram, are included (https://github.com/99LevelsUp/codesigliere/issues/12#issuecomment-7291442932). The analysis rests on four sources: the issue body (the owner's words), the triage record and the bundle note (agent records: leads, not decisions), #39's final requirements, and the repository at main e4a46fa. Every claim about today's code was read at the cited lines. The claims added with the answers (the R23 change) were also checked against e4a46fa. The document was reviewed (ce-doc-review, 30.11.2026; 3 P1, 3 P2, 9 P3, all applied; no owner questions). The claims the review changed were checked against main at e4a46fa. The Ready gate is the next step. Bundle codesigliere#46: #46, #35, #39, #58, #8 (absorbed into #39) and #12.

### Summary

The `### Related issues` section of the triage record is merged per issue key instead of rebuilt:
- a line that already exists for a key is kept word for word;
- new picks are added after the existing lines, with their reasons;
- current GitHub links that have no line yet get a "(linked earlier)" line;
- lines for links that no longer exist on GitHub are dropped. Lines the script cannot read and lines for keys outside the configured repositories are kept.

The merge runs in relations mode, even when a run linked nothing new. It also runs in a full re-triage, which today rewrites the whole record (owner, Q1). A caller can replace the line for a given key. #39's R13 needs this for its "probable duplicate" line.

The reasons of a run interrupted between linking and writing are saved before linking. The next run writes them (owner, Q2), also when it finds no new candidates.

Reasons already lost in today's records can come back through #39's one-time relations re-check (R23). During that pass, the model is also asked for the reasons of links that have none (owner, Q3). This covers only open issues, and only where the model sees a connection. This widens #39's R23. The change is stated here as R11 and priced on #12. The bundle's plan applies it to #39's document.

#12 stays in bundle #46. Its commit lands before the commits for #39's R13 and R23.

### Problem frame

What the code does today (main e4a46fa, `skills/roadmap-issue-flow/scripts/issue-triage.py`):
- **Lines are always rebuilt.** `related_lines(picks, already)` (`:775-778`) builds a line with a reason only for the current run's picks. Every key in `already` gets a bare `(linked earlier)` line. `already` is always `issue["related"]`, the issue's current GitHub `relatesTo` links (`:341`, `:414`). It holds only keys in the configured repositories (`node_key`, `:261-265`). The list is capped at 100 (`related_complete`, `:415`).
- **Relations mode replaces the whole section.** `update_related_section` (`:906-915`) replaces the section body matched by `RELATED_SECTION_RE` (`:745`) with `bullets(lines)` and PATCHes the triage comment. It does not compare against the existing lines. It skips the write in only two cases: the body is unchanged (`:912-913`), or no section exists (`:908-910`).
- **Earlier links can never get a reason again.** `pick_related` (`:918-926`) drops keys that are already linked (`:923`), and `find_candidates` leaves them out of the candidate list (`:465`). Once a key's line has been reduced to "(linked earlier)", no later run can give it a reason. The context file lists them only as "Already linked as related" (`:555`).
- **Relations mode loses an interrupted run's reasons.** `apply_relations` (`:1100-1113`) links first (`:1102`), then writes the section (`:1109`), then the ledger (`:1112`). Suppose the section write fails after links were made:
  - `handle_result` counts the failure and leaves the issue unchecked (`:1497-1499`). An outage during the write is logged without counting and also leaves the issue unchecked (`:1494-1496`). The next round runs relations mode again (`:373`).
  - The linked keys are now excluded (`:465`, `:923`). There are three possible outcomes:
    - If no other candidates remain, the issue is marked checked without any write (`:1452-1455`). `apply_relations` is reached only through the model work list (`:1456`).
    - If candidates remain and the model picks none, `linked` is empty. The early return at `:1103-1104` fires, and the issue is marked checked (`:1501-1502`).
    - If the model picks another candidate, the section is rebuilt. The interrupted keys appear in it as bare "(linked earlier)" lines, because the fresh load lists them (`:1480`, `:1105`).
  - So the links reach the section only if a later run links something else, or at a full re-triage (`:1092`). The model's reasons for them are always lost, because they existed only in that run's output. The ledger line holds the output (`record=r`, `:1491`; `:1053-1056`), but it is written only after the section write.
- **Full mode drops the reasons too.** A re-triage rewrites the whole triage comment through `render_full` with `related_lines(linked, issue["related"])` (`:1092`), so every earlier link loses its reason. The issue's own triage record shows this: the "Triage (again)" run of 30.11.2026 left 3 lines with reasons and 9 "(linked earlier)" lines.
  - A full run interrupted between linking (`:1086`) and the comment (`:1096`) has the same gap as relations mode. Estimate and Next step stay empty, so the next round runs full mode again (`:371-372`), and the keys it already linked come back as "(linked earlier)".
- **The closing record does not overwrite the reasons.** It is a separate comment (`apply_closed`, `:1116-1125`), and the triage comment stays as it is (`SKILL.md:51`).
- **Dry runs show the rebuilt section, not a merged one.** In relations mode, the dry run saves `bullets(related_lines(linked, issue["related"]))` (`:1105-1107`). That is the new picks with their reasons plus a bare "(linked earlier)" line for every earlier link, which is the section as today's code would rewrite it. When nothing new was linked, it saves nothing (`:1103-1104`).
- **Tests already have what this needs.** No test covers this path. The test file already uses `mock.patch.object` around a dry `apply_full`: it stubs `repo_labels` (`tests/test_triage_config.py:319-333`). The fix therefore does not need #35's fake-gh harness.
- **Linked issues carry no title or text in the run.** `issue["related"]` holds only keys (`:414`). To ask the model about a linked issue, the script has to look it up. `find_candidates` already does this for mentioned issues: it uses `BRIEF_Q` (`:348-349`, `:506-515`) and withholds an outside author's text (`:475-477`, `:544`). It decides "outside" only from the author association (`:475`). It does not check the outside Source line (`OUTSIDE_SOURCE_RE`, `:89`), which `load_issue` checks for the issue's own thread (`:406`).

Why it matters: the brainstorm reads the reasons when it decides bundles (owner, issue body). #39's R23 clears `relations_checked` once and sends every open triaged issue through relations mode. With today's code, every issue that gets a new link would lose its earlier reasons. That includes #39's own "probable duplicate" line from R13. So R23 waits for this fix.

A correction to the triage record: it calls the note of 30.11.2026 an "owner comment". That note is an agent record ("Recorded by Codesigliere", the re-triage of #39 applying #39's brainstorm proposal). Bundle membership and "needs its own brainstorm" therefore come from an agent proposal, not from the owner's own words. #39's final document lists the bundling of #12 among the agent inferences the owner may still overrule.

### Requirements

#### The merge
- R1. The section is merged per issue key, not rebuilt. A line's key is read from the reference at its start: the `ref(key)` form (`:275-277`) with the zero-width space removed.
  - An existing line for a key is kept word for word.
  - New picks are added after the existing lines, with their reasons, in the format `related_lines` uses today.
  - Keys that GitHub links but that have no line yet get a "(linked earlier)" line.
  - The `- none` placeholder (`bullets`, `:771-772`) disappears once there is at least one line.

  (owner, issue body: "keep the existing bullet lines for keys already in the section and append only new ones")
- R2. A line whose key GitHub no longer links is dropped. "Linked" means `issue["related"]` plus the links made in this run. The section is a snapshot of the GitHub links (`SKILL.md:48`). There are three exceptions:
  - When the issue's link list is incomplete (`related_complete` false, `:415`), no existing line is dropped.
  - A line that does not start with a reference the script can read is kept as it is.
  - A line whose key's repository is not a configured repository is kept as it is. `issue["related"]` holds only keys in the configured repositories (`node_key`, `:261-265`; `:414`), so such a key can never count as linked. Without this exception, lines under the old name would be dropped with their reasons after a repository rename (`SKILL.md:101`). The renamed link then also gets a line under the new name.
- R3. The merge accepts explicit replacements: a caller can replace the line of a given key. Without a replacement, the existing line wins. Two callers use this:
  - #39's R13 puts its script-built "probable duplicate, see the flag above" line in place of an earlier line for the original;
  - R7 and R11 put a line with a reason in place of a "(linked earlier)" line.

#### Relations mode
- R4. `apply_relations` runs the merge whenever the merged section differs from the current one, including when this run linked nothing new. The early return at `:1103-1104` is removed. An unchanged body is still not written (`:912-913`). A ledger line is written when the run changed links or the section.
  - An issue with a saved R7 entry does not take the no-candidates shortcut at `:1452-1455`. When it has no candidates, the script runs the merge without a model call: no picks, the saved reasons through R3. It marks the issue checked only after the write succeeds or when nothing needs to change.
  - Other issues without candidates keep that shortcut, so their section is not merged in that round. R11 adds an exception for R23's pass.
- R5. A dry run of relations mode reads the triage comment and writes nothing. It saves the whole merged section as it would be posted, not today's rebuilt section (`:1105-1107`). It also saves the section when the run linked nothing new but the merge changes the section. Today nothing is saved in that case (`:1103-1104`).

#### Full mode and interrupted runs
- R6. A full re-triage that rewrites an existing triage comment carries the earlier lines over by the same merge (R1-R3). (owner, Q1)
  - It reads the previous triage comment before the first render, which validates the record before any write (`:1079`). A failed read therefore stops the run before any write.
  - A first triage, with no triage comment yet, is unchanged.
- R7. Before linking, the script saves the keys and reasons it is about to link in its state (`state.json`, written atomically by `save_state`, `:1243-1249`). (owner, Q2)
  - The entry is on disk before the run's first `addRelatesTo` (`:935-936`). It is not deferred to the per-batch save (`:1505`), because a run killed between linking and writing would otherwise lose it (`SKILL.md:100`; `RUN_BUDGET_S`, `:75`). Where exactly the entry lives is a planning detail.
  - The next run of either mode writes those reasons, through R3, for keys that GitHub links but whose line has no reason yet. In relations mode, this also happens without candidates (R4).
  - An entry is cleared after a successful section or comment write for that issue.
  - A dry run saves nothing (`SKILL.md:51`).
  - If `state.json` is missing (`:1227-1228`) or unreadable (`:1229-1231`), R1's "(linked earlier)" line applies.
- R8. Lines already reduced to "(linked earlier)" in today's records are not restored from the ledger or by a separate pass. They can get reasons only through #39's one-time re-check, as R11 requires. (owner, Q3)
  - A line gets a reason only where the model sees a connection and the key falls within R11's per-issue cap. Every other line stays "(linked earlier)".
  - Closed issues' records are not covered, because R23 sends only open triaged issues through relations mode.

#### Documents and tests
- R9. Document changes:
  - `SKILL.md:51` says relations mode "only links and rewrites the related section". It changes to say that relations mode links and merges new links into the related section, keeping earlier lines.
  - The full-mode description in the same line mentions R6.
  - The pitfall at `SKILL.md:88` (outside candidates' text is withheld) also names the linked issues that R11 lists, including those whose body carries the outside Source line.
  - #39's R21 adds R11 to its description of the relations re-check (R23) in `SKILL.md`.
- R10. New `unittest` tests in `tests/test_triage_config.py` stub `find_comment` and `gh`. They use the same `mock.patch.object` pattern as `:319-333`, which stubs only `repo_labels` for a dry `apply_full`. Each test is seen failing before the change, and the module's path constants are redirected as `SKILL.md:96` requires.

#### Change to #39
- R11. #39's R23 (the one-time clearing of `relations_checked` and the relations re-check of every open triaged issue) must also ask the model for the reasons of links that have none. (owner, Q3: "přes kontrolu z 39", through #39's check)
  - **What counts as a link without a reason.** After R1-R3 and R7, a key counts when GitHub links it (`issue["related"]`) and its line in the merged section is a bare "(linked earlier)" line. These lines are never asked about or replaced:
    - lines with a reason;
    - #39's script-built R13 line;
    - lines the script cannot read;
    - lines for keys outside the configured repositories (R2).
  - **When.** Only in R23's pass. An ordinary relations run outside the pass does not ask.
    - In state terms: an issue's relations run belongs to the pass when R23 is enabled and the state holds no "reasons asked" mark for the issue under the current search version. "Enabled" means the state records the current search version (#39's R23). The mark sits next to `relations_checked` and is keyed to the same search version.
    - The mark is set when the run finishes without error, whether the section was written or nothing needed to change. Keys cut by the cap therefore wait for the next change of the search. A failed run leaves the mark unset.
    - A missing or unreadable `state.json` (`:1227-1231`) drops the marks and the version record. #39's R23 treats that as the same re-check, so every issue's next relations run asks again. (agent inference: one rule for both re-checks. The asking costs only for issues that still have bare lines, within the daily cap.)
    - In R23's pass, an issue with links without a reason gets a model call even when it has no new candidates. Today such an issue is marked checked without a call (`:1452-1455`).
    - An issue with no new candidates, no links without a reason and no saved R7 entry (R4) keeps that shortcut.
  - **What the model gets.** The relations prompt (`prompt_relations`, `:661-665`) gains a separate list, "linked without a reason", next to the candidates. It also gains one rule: give one sentence for each listed key saying what connects the issues, and return nothing for a key when no connection is visible.
    - The script looks each listed key up the same way it looks up mentioned issues (`BRIEF_Q`, `:348-349`, `:506-515`). Each entry carries key, state, title and at most 300 characters of body.
    - Some issues carry no text, only "outside author; text withheld" (`:475-477`, `:544`; `SKILL.md:88`): an issue by an outside author, and an issue whose body carries the outside Source line (`OUTSIDE_SOURCE_RE`, `:89`; `SKILL.md:45`, `:87`). #39's R7 counts the second kind as outside too.
    - A per-issue cap on listed keys is set in planning. When the cap cuts keys, the remaining lines stay "(linked earlier)".
  - **Isolation.** These are relations-mode calls inside #39's isolation rules. They are not #39's duplicate-pair calls (R7 there):
    - No outside author's body reaches a trusted batch. #39's R7 keeps today's withholding for trusted triage batches.
    - Outside threads are still judged alone (`make_batches`, `:1316-1318`; `SKILL.md:87`).
    - The call keeps the read-only sandbox (`:708-712`). The listed text sits inside the untrusted-data fence, defanged (`:521-523`, `:560-569`).
    - No duplicate verdict is asked for or taken from these answers.
  - **Validation.** The reasons come back in their own schema field of `FIELDS_RELATIONS` (`:693`). The script accepts a reason only for a key on the issue's own list, and the first entry wins. It never links anything because of this field: links still come only from `pick_related` (`:918-926`).
    - Each reason is neutralised as today (`neutralise(reason, 400)`, `:777`) and written through R3 as a line in `related_lines` format.
    - An empty or missing reason leaves the "(linked earlier)" line.
    - The reasons never add or remove a link. Removing links stays with the re-triage after brainstorm (`SKILL.md:69`).
  - **Cost.** Every such call counts toward the daily limit (`DAILY_USD_LIMIT`, `:78`). In an outside thread, it also counts toward the outside share (`DAILY_USD_OUTSIDE`, `:79`; `:1380-1387`).
    - It runs under the per-call cap (`MODEL_CALL_USD`, `:77`, `:712`) and the worst-case check before each wave (`SKILL.md:89`; `:1521-1526`).
    - It spreads over cron rounds within R23's pacing (`SKILL.md:85`, `:102`).
    - A failed call is charged (`:716`, `:726`, `:729`) and handled like a failed relations call today (`:1526-1541`): a failed batch is retried one issue at a time, a single issue's failure is counted, and an outage stops the run.
    - A call skipped for the cap is not made (`:1438-1439`, `:1526`).
    - In every case, nothing is written and the issue stays unchecked for the next round.
  - **Dry run.** R23's dry run shows the merged section with the asked reasons in place (R5).
  - **What it changes in #39's document.** The bundle's plan adds R11 to #39's R23 and R21 and to #39's R23 success criterion. It also corrects three statements of #39 that become false:
    - R23: "Issues without candidates are marked as checked without a model call (`:1452-1455`)". In R23's pass, an issue with links without a reason gets a call. An issue with a saved R7 entry gets the merge without a call (R4).
    - R23: "Relations mode only links and rewrites the related section (`SKILL.md:51`)". After R9, relations mode links and merges. In R23's pass, it also asks for missing reasons.
    - Scope boundaries: "Relations, closed and umbrella modes keep their behaviour." Relations mode changes by R4, R5, R7 and R11. Closed and umbrella modes keep their behaviour.
  - **Which side prices it.** #12 prices it: the work comes from #12's Q3, and this document's Estimate includes it. #39's Estimate (755 min) stays as it is. Its R23 line (15 min) prices only the clearing and the shared searches. It already says that the fix R23 waits for is priced on #12. The corrections to #39's document add no minutes to #39.

### Key decisions

- **Q1: relations mode and full re-triage both merge.** (session-settled: user-approved, 30.11.2026: Q1 (a), "obojí", both.) The planned re-triage after every brainstorm (`SKILL.md:69`) and every reset (`SKILL.md:50`) go through full mode. Without the merge, they would drop the reasons. The closing record stays a separate comment. Governs R6, R9.
- **Q2: the reasons of an interrupted run are saved before linking and written on the next run.** (session-settled: user-approved, 30.11.2026: Q2 (b), as recommended.) This fixes the loss the issue body names, at no model cost. Governs R7.
- **Q3: reasons already lost come back through #39's one-time re-check.** (session-settled: user-directed, 30.11.2026: Q3 (c), "přes kontrolu z 39", through #39's check. The recommendation was (a).) This widens #39's R23 with R11. There is no ledger restore and no separate bulk write: the reasons land in the section writes R23 makes anyway. They come back only where the model sees a connection, and only for open issues (R8). Governs R8, R11.
- **Merge per key and keep existing lines.** These are the owner's words in the issue body. Governs R1, R4.
- **Lines for unlinked keys are dropped. Nothing is dropped when the link list is incomplete, and lines for keys outside the configured repositories are kept.** (agent inference from `SKILL.md:48`: the GitHub links are authoritative and the section is a snapshot of them.)
  - A line for a link that no longer exists would claim a link that is not there.
  - When the list is capped at 100, the script cannot tell a removed link from an unseen one, so it keeps everything.
  - The script never sees links outside the configured repositories (`:261-265`, `:414`), so it cannot tell whether they still exist. Dropping them would also lose reasons after a repository rename (`SKILL.md:101`).
  - The triage record listed this as an owner question. The evidence settles it, so it was not asked.

  Governs R2.
- **The early return goes.** (agent inference from `:1100-1113` and `:1449-1502`.) With the return in place, a run whose model picks nothing new writes no section. The links of an interrupted run then reach the section only when a later run links something else or at a full re-triage, and the reasons saved by R7 would never be written in that case. Governs R4.
- **An issue with saved reasons does not take the no-candidates shortcut.** (agent inference from `:1452-1456`: `apply_relations` is reached only through the model work list.) When the interrupted run linked every candidate it had, the next round finds none. It would mark the issue checked without a write, so neither the saved reasons nor the links would reach the section, and R2's drops would not happen. The merge needs no model, so the script runs it without a call. Governs R4, R7.
- **Replacement hook.** (agent inference from #39's R13 and from R7 and R11.) If existing lines always won, R13's line and the recovered reasons could never replace a "(linked earlier)" line. The hook keeps "keep by default" while letting a caller override one key. Governs R3.
- **R11 rides on relations mode, not on #39's pair calls.** (agent inference.) Today's relations batches already meet the isolation rules (withholding, outside threads alone), and #39's R7 keeps them. A reason is a sentence about a link that already exists, not a verdict that changes anything. A separate call per key would multiply calls for no gain in safety. The model is asked only about listed keys, and nothing is ever linked from that field. So model output decides no write except the reason text. Governs R11.
- **R11's pass is defined in state terms, and a lost `state.json` asks again.** (agent inference from #39's R23, which treats a lost `state.json` as the same re-check.) A per-issue mark keyed to R23's search version keeps the asking to one pass per change of the search. Governs R11.
- **Linked issues with the outside Source line are treated as outside.** (agent inference from `SKILL.md:45`, `:87` and #39's R7.) Ideation's sub-issues of an outside issue stay outside, whoever posted them. Today's candidates miss this check (`:475`). That gap is older than this issue and goes into a new issue (`SKILL.md:62`). Governs R11.
- **R11 is priced on #12.** (agent inference.) The work comes from #12's Q3. #39's final Estimate already says that what R23 needs from #12 is priced on #12, so pricing it on #39 as well would count it twice. Governs R11, Estimate.
- **No new test harness.** (agent inference: the `mock.patch.object` pattern already stubs functions around a dry `apply_full` in `tests/test_triage_config.py:319-333`.) This corrects the triage record's estimate, which assumed a harness had to be built. The fix does not wait for #35's fake-gh harness. Governs R10.
- **Kept lines keep the state they were written with ("open"), and it is not refreshed.** (agent inference: the section is a snapshot, and the brainstorm reads the live links anyway, `references/flow.md:27`.) Refreshing the state would need a lookup per kept line.
- **Bundle: #12 belongs in bundle codesigliere#46 (#46, #35, #39, #58, #8 absorbed into #39). No change proposed.** (agent inference; the brainstorm decides bundles, `SKILL.md:48-49`.)
  - #39's R23 may clear `relations_checked` only once this fix is merged, and R11 now lives inside R23.
  - #39's R13 writes into the same related section through `related_lines`, and it needs R3's hook. Fixing #12 in a separate PR would mean editing `related_lines` and `apply_relations` twice.
  - Order inside the bundle: #12's own commit (R1-R10) comes before the commits for R13 and R23. R11 goes into the R23 commit, or right after it. That gives R23's success criterion ("a dry-run relations run … keeps them") something to run against.
  - A separate PR for #12 alone would unblock R23 sooner. But R23 also waits for #39's recall measurement (R22), so that buys nothing.
- **Related but outside the bundle.** (from the draft's reading of those issues; none of it is in the repository.)
  - #7 (a failed link is never retried): its fix keeps such issues unchecked. R7's saved reasons then also serve the retried link.
  - #9 has the same class of problem (a re-run after a partial write), but in the estimate history, which is different code.
  - #18 aims to cut reads of the comment list. R6 adds one more read in full mode. The read should reuse whatever #18 builds.

### Scope boundaries

- The closing record is unchanged. It is a separate comment, and the triage comment keeps its reasons (`SKILL.md:51`, `:1116-1125`; owner, Q1 (a), not (c)).
- How candidates and picks are chosen stays as it is (`:465`, `:918-926`). The keys R11 asks about are not candidates, and the model is never asked to link them.
- Candidates whose body carries the outside Source line are given to the model with their text today (`:475-477` checks only the author association). This issue does not fix that gap. It goes into a new issue (`SKILL.md:62`).
- The only new model work is R11's reasons inside #39's R23 pass (owner, Q3). There is no ledger restore and no separate backfill pass. Closed issues' records are not covered (R8).
- Retrying failed links stays #7's scope. Issues with more than 100 links stay #6's scope.
- The state text in kept lines is not refreshed.
- Write order, comment markers and the record layout stay as they are (`SKILL.md:92`). R7's save is local state, not a GitHub write.
- The rest of #39's R23 (the clearing, the search version, the shared searches) is #39's scope.

### Success criteria

- New tests run in CI (`.github/workflows/ci.yml:23`), and each was seen failing first. Each of these mutations turns a test red:
  - rebuilding the section instead of merging (R1);
  - dropping lines for keys still linked, or keeping lines for unlinked keys when the link list is complete (R2);
  - dropping lines when the link list is incomplete (R2);
  - dropping a line whose key lies outside the configured repositories (R2);
  - ignoring a caller's replacement (R3);
  - putting the early return back (R4);
  - taking the no-candidates shortcut for an issue with a saved R7 entry (R4, R7);
  - not carrying the lines over in full mode (R6);
  - not writing saved reasons after an interrupted run (R7);
  - accepting a reason for a key that is not on the issue's list, or linking because of the reasons field (R11);
  - replacing a line that already has a reason or the R13 line (R11);
  - giving the text of a linked issue whose body carries the outside Source line (R11);
  - asking for reasons outside R23's pass, or skipping the call in R23's pass for an issue without new candidates but with links without a reason (R11).
- A relations dry run on an issue whose section holds lines with reasons and a "(linked earlier)" line keeps them all and adds the new pick after them. #39's R23 relies on this check and extends it with a "probable duplicate" line.
- A relations run that links nothing new but finds a GitHub link missing from the section adds it. A run that finds nothing to change writes nothing.
- A full `--dry-run --only` re-triage of an issue with lines that have reasons shows those lines unchanged in the rendered record.
- A simulated interrupted run (links made, section write raises) is followed by a run that writes the saved reasons, also when no candidates remain.
- A dry run of R23's pass on #12 itself turns its bare "(linked earlier)" lines into lines with reasons where the model sees a connection. #12 has 9 such lines today. #12's closing re-triage runs today's code and may rebuild the section, so the count may differ when R23 runs. In the same run:
  - no link is added or removed because of them;
  - no trusted batch's context file contains an outside linked issue's body;
  - the run stays within the daily cap.

### Estimate

New estimate: 260 min. Earlier rows: Triage 120 (27.11.2026), Triage (again) 150 (30.11.2026). The draft of 30.11.2026 gave 195. The final version before ce-doc-review gave 255.

Basis:
- Finishing the brainstorm (ce-doc-review, applying findings, updating the issue body, filing the issue for the candidates' Source-line gap, the gate): about 30.
- Plan, inside the bundle's plan: about 10. It includes writing R11 into #39's R23, R21 and success criterion, and correcting the three #39 statements R11 names.
- Merge helper (R1-R3): about 25.
- Relations mode wiring, removing the early return, the dry-run preview (R4, R5): about 15.
- Full-mode carry-over (R6): about 20.
- Saved reasons for interrupted runs (R7), including the merge without a model call for an issue with a saved entry: about 35 (was 30).
- Reasons for links without one in R23's pass (R11): about 25. It covers:
  - finding the bare lines;
  - the lookup with withholding, including the outside Source line;
  - the context-file list and the prompt rule;
  - the schema field and its validation;
  - writing through R3;
  - the pass mark keyed to the search version;
  - the model call for issues without new candidates.
- Tests written to fail first, plus the mutation checks: about 50 (35 for R1-R7, 15 for R11). They use the existing `mock.patch.object` pattern, with no harness.
- Documents (R9): about 10.
- This issue's share of the bundle's gates (ce-simplify-code, ce-code-review with the security lens for R11's prompt and validation), plus fixes: about 20.
- PR, CI and live dry runs (relations, full re-triage, one R23-pass issue): about 20.

What changed against 255 (document review of 30.11.2026):
- +5: an issue with a saved R7 entry no longer takes the no-candidates shortcut. The script merges without a model call. This includes the mutation test.
- ±0 for the other findings. They fit into the existing lines:
  - they correct claims about today's code (the interrupted-run paths, the dry-run preview, the failure paths);
  - they keep lines for keys outside the configured repositories;
  - they withhold the text of linked issues with the outside Source line;
  - they define R23's pass in state terms;
  - they add three corrections to #39's document to the plan.

What changed against the draft's 195:
- Q1 (a): ±0, because the draft assumed it.
- Q2 (b): ±0, because the draft assumed it.
- Q3 (c): +60. The draft guessed about +40 for this work, as part of #39's R23. That work moved to #12: R11 is priced here, and #39's Estimate stays unchanged. The guess also left out several costs:
  - the lookup of linked issues' titles and texts;
  - sending issues without new candidates to the model during R23;
  - R11's tests;
  - its share of the gates, documents, plan and dry runs.
- Document review: +5 (above).

R11's model cost is money within the daily cap, not minutes. Its run over many cron rounds is calendar time, not work (`EFFORT_RULES`, `issue-triage.py:634`). The growth over triage comes from the full-mode carry-over, the saved reasons and R11. The harness that triage priced is not needed.

### Open questions

None. The owner's answers settle Q1-Q3, and the document review raised no owner questions. Key decisions mark the agent inferences the owner may still overrule. These are the notable ones:
- R11 rides on relations mode instead of #39's pair calls;
- R11 is priced on #12, with #39's Estimate unchanged;
- a lost `state.json` makes R23's pass ask for reasons again;
- the bundle membership and commit order;
- lines for unlinked keys are dropped, except when the link list is incomplete or the key lies outside the configured repositories (R2).

The Source-line gap in today's candidates is not a question for #12. It goes into a new issue.
