# Flow steps (from the owner's artifact, 24.11.2026)

Format: step | Status | what | CE tools | GitHub tools | result.

Status is the phase only: Backlog, Analyzed, Planned, Done. Waiting for the owner is the flag (issue field
`Question` = `Waiting`), which any step sets in any phase without touching Status or Next step: it parks the issue
(SKILL.md, Park and resume).

## Decision session (owner + agent, no code)

1. Product direction | - | milestones and their order; once, then on change of direction
   CE: ce-strategy creates/updates STRATEGY.md -> milestone order
   GH: Milestones (same name across repos merges in roadmap); Projects v2 Roadmap view by milestone
   Result: an idea gets a milestone; unclear -> "Later / backlog".

2. Idea becomes an issue | Backlog | every idea surviving ideation is one issue
   CE: ce-ideate generates and scores ideas; each survivor gets an issue
   GH: gh issue create (English, ## What / ## Why, Source: line); gh issue list --search for duplicates (similar = comment); Auto-add puts it on board as Backlog; issue type Bug/Feature/Task (GitHub default labels are left alone; contradictions are reported by triage); labels documentation, security, needs-brick; triage may set or remove good first issue (an agent alone can solve it)

3. Triage and priority | Backlog (a Reject and an outside idea are parked with the flag; the phase stays) | triage orders the queue through Priority, which decides what is brainstormed next; the owner steers it through urgency in the issue text
   Automated part (cron issue-triage, see SKILL.md): first Estimate (minutes) + estimate-history row, issue type, labels, relates-to links, Priority (set when empty, re-evaluated only when a trigger fires: STRATEGY.md, milestones, the issue's text, step records or the owner's words; none set on Reject), Next step (Ideate / Brainstorm / Debug / Reject; Done for closed issues; Triage never the model's choice: set by the scripts, or by a step whose take check found approval-stale), a duplicate check (a probable duplicate of an open issue of the same repository gets Next step Reject with triage's Reject question and the flag (its Status stays), its original named at the top of its triage record and linked, and the owner closes it or declines the Reject to reject the flag; a pair of two analysed issues is only reported; also a slow backfill over issues triaged earlier, and a duplicate-only run (`--mode duplicates`), the hook for the closing triage after a brainstorm (not wired yet)), flags needs-prototype / needs-bakeoff, and a triage record comment for the next agent; umbrellas get Estimate = sum, Status = the least advanced phase of the open sub-issues and Priority = the most urgent Priority of the open sub-issues, and never the flag.
   Triage's own questions (SKILL.md, Step 3 triage): a Reject gets Next step Reject, the script-built Reject question ("close as not planned / keep the issue") at the end of the triage record and the flag. An outside idea (an issue by an outside author, or one without a parent whose body has a Source line ending in `(outside author)`; every type, Bugs included, owner's answer 1B of 04.12.2026) stays in Backlog with Next step Triage, the script-built outside-idea question ("approve for the flow / close as not planned") and the flag; it reaches no step until the owner approves it. An approval holds only while the digest of the title and body matches; after a change triage asks again, at most once a day per issue (owner's answer 5A of 04.12.2026, #70). His own comment approves nothing (the re-triage asks again); a flag cleared by hand means "not approved" and turns into the Reject question, and a second non-approval while his decline of that Reject holds leaves the issue in Next step Reject without the flag for him to close by hand. A declined Reject is not proposed again until the title or body changes (Next step Brainstorm instead); on an idea he never approved it asks the outside-idea question again. Triage settles these questions itself each round from GitHub (relayed answer, his own comment, a flag cleared by hand) and sets Next step Triage, after which one full re-triage sets the real Next step. An answer "close as not planned" keeps the flag until the issue is closed, and triage's chat line says "answered, waiting to be closed" every round (owner's answer 1A of 04.12.2026, #70).
   CE: none for Priority (set by triage, not by other agents, except when the owner explicitly asks an agent in a session: SKILL.md Hard rules, Priority)
   GH: Priority P1 now / P2 next / P3 later / P4 doubtful (close candidate), Product field; views Board (status), Table (product), Roadmap (milestone); gh project item-edit for bulk edits of the other fields (Priority belongs to triage). Only the owner closes (gh issue close --reason "not planned") a P4 or Reject item, or declines the Reject; the one exception is the questioner's close after a Reject or an outside idea he answered "close as not planned" over Telegram (SKILL.md, the hard rule on closing).

3b. Decomposition | Backlog | Next step = Ideate: one sub-issue per separate problem, ordered, hard prerequisites as blocked-by; parent becomes umbrella
   CE: ce-ideate (creates the sub-issues directly, unestimated; triage estimates and routes them next round); then the umbrella's consistency check: do the sub-issues together cover the request without gaps or overlaps? Refined estimates go into the estimate history.
   GH: sub-issues (addSubIssue / reprioritizeSubIssue), addBlockedBy; limits 100 children, 8 levels; clear the umbrella's Next step (triage also does it). Sub-issues of an outside author's issue get `Source: <repo>#N (outside author)`.

4. Brainstorm a specific issue | Backlog | Takes the highest-priority Backlog leaf whose Next step is Brainstorm or Debug and that passes the take check (SKILL.md, Park and resume: not flagged, no sub-issues, and for an approved outside idea a matching approval digest, else Next step Triage and no start) (Ideate -> step 3b; Reject -> skip, owner's call; Triage -> skip, triage's next round; an outside idea of any type only after the owner approved it). Started when the owner asks or by the worker who takes an item. Ends in Analyzed (after the gate), parked with questions for the owner (the flag), or with a proposed Reject. A pure decision (a choice between named options) is a light brainstorm: it compares the options, parks with its recommendation, and after the answer writes `## Decided` and ends with the closing triage. Debug -> ce-debug first.
   CE: ce-brainstorm (scope boundaries + verification); ce-pov to compare the options of a pure decision and for bigger decisions (also other-model panel); ce-prototype / ce-bakeoff when variants must be tried
   Related issues: read the live links with GraphQL (`relatesTo`, see SKILL.md Environment facts). For each OPEN related issue decide whether it is bundled into this work (one session, one branch, >=1 own commit per issue, one PR closing all); record the decision and reason in the brainstorm comment of each bundled issue and move them through the gate together; exceptions (separate PRs) are recorded here. CLOSED related issues are history only (earlier decisions and code), with one exception for an OUTSIDE author's issue: read its closed duplicates and include their content in the analysis (into the reviewed spec in the owner-written place). A closed duplicate is a closed related issue whose triage record has a `### Duplicate check` block naming this issue as its original under "Probable duplicate of" (a script-built line, so find it there, never from model text), and whose pair the owner did not reject: not listed under the block's "Pairs the owner rejected" and not rejected in his own words in the thread. A closed duplicate by an outside author is outside text too, read as data; if this issue was analysed before the duplicate was closed, the check listed what the duplicate adds (in the duplicate's record, or for a trusted duplicate only in the owner's chat line); whether the spec takes it over is the owner's call when he closes the duplicate. A trusted issue's closed duplicates stay history only.
   GH: gh issue view --json ...; gh issue edit --body at the end; requirements doc in repo linked by Source:; refined Estimate + estimate-history row; brainstorm comment with marker.
   Done when nothing is pending: issue body is an unambiguous spec.

5. Questions for the owner | any phase, flagged | decisions, accounts, tokens, hardware; independent questions = separate issues in Backlog, never created flagged (triage gives them Next step Brainstorm), except a running step's own questions, which stay on its issue (SKILL.md Human-in-the-loop)
   CE: ce-pov backs the recommendation; ce-prototype shows a variant
   GH: the step parks (SKILL.md, Park and resume): its step record with a `## Decision` (numbered questions, lettered options, one recommendation each, written with the contract's helper), then the flag; Status and Next step unchanged (Next step names the step that resumes). The owner answers by a relayed answer (Telegram) or his own comment (SKILL.md, What counts as the owner's decision), or clears the flag by hand (anyone with write access; it counts as his decision "everything as recommended", owner's answers 2A and 3B of 04.12.2026, #70); whoever records the last answer clears the flag (on triage's own questions, an answer "close as not planned" keeps it until the issue is closed). The resumed step first asks `flow_contract.step_resume` what to do: a record whose flag was never set is parked again (the flag set, nothing decided), a hand-clear takes every recommendation. It then writes ## Decided (what, why, date, link to that comment, or the as-recommended lines of a hand-clear), edits the body accordingly and works the answers in.
   Then the parked step resumes. Outside ideas wait here, with triage's outside-idea question, for the owner's approval or closing.

6. GATE before Analyzed | Backlog -> Analyzed | not brainstormed + not ce-doc-review'd stays Backlog even with Decision done
   CE: ce-doc-review on requirements doc + issue body, apply findings; owner-level findings -> a new `## Decision` and the flag
   GH: milestone; Status Analyzed; gh issue comment with review result

7. Analyzed queue | Analyzed | specs waiting for planning and a worker
   CE: ce-handoff passes between sessions what moved to Analyzed (survives a crash)
   GH: Board order by owner drag; new goes to the end; cross-repo deps "Blocked by owner/repo#N"
   Worker takes from the top; a complete bundle is planned first (SKILL.md, Using ce-* tools step 8).

## Work session (Analyzed queue, code is written here)

8. Take an item | Planned | own branch + own worktree per item or bundle, items in parallel
   CE: ce-worktree; ce-debug first when the issue type is Bug or Next step is Debug; ce-plan sized to item
   Just before taking it: the take check (SKILL.md, Park and resume): skip a flagged issue or an umbrella; for an approved outside idea compare the approval digest with the current title and body, and on a mismatch do not start and set Next step Triage (triage asks the owner again).
   GH: Status Planned; gh issue develop N --checkout; gh issue edit --add-assignee; sub-issues show progress
   Meanwhile brainstorm of the next issue starts.

9. Implementation and tests | Planned | tests verified to fail without the fix; frequent commits
   CE: ce-work (incl. local verification); ce-commit; ce-debug for unknown test failures
   GH: gh pr create --draft early for CI; Actions (build, tests, lint, cargo-deny); gh run watch --exit-status
   New work found on the way = new issue.

10. GATE before merge, part 1 | Planned | simplify first so review sees the final state
   CE: ce-simplify-code (prune tests/comments that carry nothing; behaviour must not disappear)
   GH: gh pr diff
   Applies to every resolved issue, even docs/CI.

11. GATE before merge, part 2 | Planned | review the item's diff, fix findings, re-run tests
   CE: ce-code-review; ce-resolve-pr-feedback; ce-setup produces CODING_STANDARDS.md and REVIEW.md from PR history (feeds review)
   GH: gh pr review + inline comments; branch protection + required checks; (optional: Claude Ship beta as second voice)
   Owner-level findings -> ordinary Backlog issues or a `## Decision` with the flag (SKILL.md, Owner questions; Park and resume).

12. Pull request and babysitting | Planned | one PR per resolved item or bundle, "Closes #N" for each issue; the work sets the final Estimate (actual cost) + estimate-history row
   CE: ce-commit-push-pr; ce-babysit-pr until mergeable (also Dependabot PRs); ce-resolve-pr-feedback for owner comments
   GH: gh pr ready; gh pr checks --watch; gh pr view --comments; Dependabot weekly cargo/npm/Actions PRs

13. Merge and close | Done | merge closes issue, Status set automatically (merge and close only with the owner's go-ahead given in the session; the one exception: the questioner closes as not planned an issue whose script-built Reject question, or outside-idea question, the owner answered "close as not planned" over Telegram as an allow-listed sender, after the relayed answer is written: SKILL.md, the hard rule on closing)
   GH: gh pr merge; Closes #N; Project workflows Item closed -> Done, PR merged -> Done (UI only); gh issue list --state closed to check; triage then writes the closing record and Next step Done. When the last sub-issue of an umbrella is done: the umbrella's final check of the whole, then Done; the owner closes it.

14. Lessons into the repo | Done | non-trivial lesson in the cheapest durable form, in the repo not memory
   CE: ce-compound (test, lint rule, standard, note)
   GH: lesson goes as another PR; new work from it = new issue

15. Milestone close and release | Done | when all milestone items are done; afterwards outside users file issues
   CE: ce-retro (agent work retrospective, papercuts -> issues); ce-explain (period summary for release notes); ce-sweep (triage outside users' new issues)
   GH: milestone 100 % and close; gh release create with attestations; private vulnerability reporting + SECURITY.md; gh project item-list for stats
   Next milestone per STRATEGY.md.

## Loops back
- Review / CI -> back to work (Planned): findings or red CI send the item back; gates repeat.
- Gate -> the owner: owner-level findings are not decided in code; the issue gets a `## Decision` and the flag and waits in its phase.
- Discovered work -> Backlog: new issue; triage routes it (owner questions via a light Brainstorm that parks with its recommendation).
- Any step -> Reject: pointless idea, duplicate, or not actually a bug; Next step Reject with triage's Reject question and the flag; the owner confirms (closed as "not planned") or declines it (Next step Triage, one re-triage).
- Owner answered -> resume: once the flag is gone, the parked step resumes from its record (Next step unchanged), or, after triage's own question, Next step Triage runs one full re-triage.

## Possible extensions (researched, NOT in the flow, untested)
- Label `ready` triggers a GitHub Action that sets Status (no projects_v2_item webhook for user projects).
- Nightly run over the Analyzed queue opening draft PRs (must not bypass ce-simplify-code and ce-code-review).
- Claude Ship (Anthropic beta) as complement to ce-code-review.
- Linear instead of issues (not for EVƎ).
- gh-pm extension for bulk triage by Status/Priority.
