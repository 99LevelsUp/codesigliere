# Requirements: Triage sets Priority (codesigliere#46)

Brainstorm (27.11.2026, Hermes, ce-brainstorm, Standard). Moved from the issue comment (https://github.com/99LevelsUp/codesigliere/issues/46#issuecomment-7217132381) to the repository on 30.11.2026 without content changes.

The owner answered questions in the Hermes session of 27.11.2026; his answers are recorded as decisions below. The draft went through two rounds of ce-doc-review (coherence, feasibility, scope guardian, security lens, adversarial); all findings are applied.

### Summary

Priority becomes a field that triage owns, like Next step and Estimate. Triage gives every open issue without a Priority a value P1-P4 and re-evaluates it when the project's strategy changes, when the issue passes a later step of the flow, or when its text changes. Triage follows the project's STRATEGY.md when there is one, otherwise the nature of the issue, and always takes into account what the owner wrote about urgency in the issue ("urgent", "not urgent"). The justification is a row of the triage record.

### Problem frame

The work queue is ordered by Priority, but issues without one have no place in it: today 54 open issues in hermes-flow. The owner does not want to set priorities by hand. When he wants something done first he starts that work himself, outside the agents, and the priority does not matter for it; when he wants to steer the queue he writes the urgency into the issue. The existing EVƎ priorities look owner-set but were set by an agent, so treating them as triage's own changes little.

### Requirements

- R1. Priority (P1 now, P2 next, P3 later, P4 doubtful) is owned by triage. Triage sets it on every open issue without one and may change it on re-evaluation (R4); there is no owner-protected value.
- R2. Basis, in this order, an earlier basis winning over a later one: (a) urgency the owner wrote in the issue body or in his own comments ("urgent", "not urgent" and the like). The owner's words are text by the owner's account (99LevelsUp) WITHOUT a roadmap-issue-flow marker: agents post their records under the same account, so marked comments never count, and neither does text by collaborators or outside authors; (b) the project's strategy: STRATEGY.md of any repository of the project, including the order of goals and milestones written there (in project 3 that is ev3-cockpit's, which covers EVƎ C as a track) and the milestone the issue is in; (c) without a strategy, the nature of the issue: a bug that hurts in use, work that blocks other issues, security, before nice-to-have ideas.
- R3. The triage record gets a Priority row: the value and which of the R2 bases led to it (the owner's words, which strategic decision, or which property of the issue). A changed value gets a new row naming what changed.
- R4. Re-evaluation of an issue's priority is triggered by: (a) a change of the strategy: a new commit touching STRATEGY.md in a repository of the project, or a change of the set of the project's milestones: all open issues of that project; (b) the issue passing a later step of the flow (a new or updated step record of ideation, brainstorm, decision), a change of its milestone, a change of its title or body, or a new comment in the owner's words (R2a): that issue only. Triage's own writes (its record, its fields) never trigger a re-evaluation.
- R4a. Change detection: triage keeps what it last saw in its state (like the related-issue check today): per repository the last commit touching STRATEGY.md, per project the set of milestones, per issue a fingerprint of title and body, its milestone, the newest step record and the newest comment in the owner's words, and when it last re-evaluated an outside thread (R8).
- R5. Stability: on re-evaluation the default is to keep the value. Triage changes it only when it can name what changed (one of the R4 triggers) and why that moves the issue's rank; the record row says so. This keeps a non-deterministic model from flipping values between rounds, and trivial edits that do not change the meaning lead to no change.
- R6. Continuous fill: in every round, any open issue without a Priority (except Next step Reject, R9) gets one, whatever else triage does with it (also issues that were triaged before and issues whose priority someone cleared). The initial backfill of the existing issues is this same mode working through the queue at the usual pace and cost limit.
- R7. Existing priorities (all open EVƎ issues) stay as they are and are re-evaluated only when an R4 trigger fires; there is no one-off re-evaluation of the whole queue.
- R8. Outside authors: an issue whose thread includes an outside author gets at most P2 while its Status is Needs decision (waiting for the owner's approval); the script clamps the value, not the model. Its text cannot raise its own priority (R2a counts only the owner's words). A text change by an outside author triggers re-evaluation at most once a day.
- R9. Next step Reject: no Priority is set; a value the issue already has is kept, because the owner decides the rejection.
- R10. Umbrellas: Priority = the most urgent Priority among their open sub-issues, recomputed every round like their Estimate and Status, without a model. When an issue becomes an umbrella (ideation), its own value is replaced by the derived one.
- R11. Priority writes and changes appear in the cron report like the other changes.
- R12. Every rule that says triage never touches Priority changes: SKILL.md (the hard rule "Prioritising is the OWNER's call. Propose, never set it on your own", the triage paragraph "Triage never touches Priority or milestone", the rule "Never merge, close, release or change priorities without the owner's go-ahead") and the script's docstring. The new rule: Priority is set and re-evaluated by triage; the owner steers it through urgency in the issue text. Milestones stay untouched. Fix the wrong line "Later is Priority P4" in SKILL.md: "later" is P3.
- R13. Priority becomes a required field of a configured project, with its four options.

### Key decisions

- Priority is owned by triage, like Next step; no owner-protected value (session-settled: user-directed — chosen over "set only where empty, the owner's value always wins": the owner starts urgent work himself outside the agents and steers the queue through text).
- The owner's urgency words in the issue are a basis for the priority and win over the strategy (session-settled: user-approved — proposed with the trade-off against "only taken into account beside the strategy", accepted: the words are more specific and newer than the strategy, and the owner changes the general direction by editing STRATEGY.md).
- Strategy first, the nature of the issue otherwise (session-settled: user-directed).
- Same model as the rest of triage, haiku with effort high, without a model test (session-settled: user-directed — chosen over measuring models first: the owner judged the decision no harder than the others).
- Re-evaluation triggers: a strategy change, a later step, a change of the issue text (session-settled: user-directed — chosen over strategy changes only and a weekly re-run).
- Existing priorities stay as the starting state (session-settled: user-directed — chosen over re-evaluating the whole queue at once and over clearing them: they were set by an agent, so little would change).
- Milestone order comes from STRATEGY.md, not from GitHub: milestones have no order field and none has a due date. (agent inference, from the document review)
- Keep-by-default on re-evaluation, outside authors capped at P2, no priority on Reject, umbrellas derived from their sub-issues. (agent inferences, presented to the owner without objection; the umbrella rule replaces the earlier "umbrellas are left to the owner", which assumed an owner-held priority)

### Scope boundaries

- Writing a STRATEGY.md for hermes-flow or ev3-c (a separate task, e.g. with ce-strategy). Until then hermes-flow priorities follow the owner's words and the nature of the issues, and are re-evaluated once a strategy exists (R4, trigger a).
- Closed issues get no priority.
- Triage does not set milestones.
- No quota or target distribution over P1-P4; a skew is handled when observed.

### Success criteria

- Every open issue in the configured projects except those with Next step Reject has a Priority after the backfill, and each value set or changed by triage has a record row with a reason a reader can check against the owner's words, the strategy or the issue.
- An issue whose owner wrote "urgent" ends up at P1 or P2, and one where he wrote "not urgent" at P3 or P4, whatever the strategy says.
- A strategy change leads to re-evaluated priorities in later rounds without a manual run. Until hermes-flow has a STRATEGY.md this is checked by tests with a simulated strategy change; in project 3 by the next real change of ev3-cockpit's STRATEGY.md.
- Priorities do not flip without a named trigger (ledger: no change without a trigger).

### Estimate

New estimate: 420 min (the triage estimate was 300 min). Without ownership tracking the core is simpler, but the scope grew by the re-evaluation triggers and their change detection (R4), the continuous fill mode (R6), umbrella derivation (R10) and the outside cap (R8). Tests in the style of tests/test_triage_config.py (pure functions plus mocked gh), not the full harness of #35.

### Open questions

None for the owner.
