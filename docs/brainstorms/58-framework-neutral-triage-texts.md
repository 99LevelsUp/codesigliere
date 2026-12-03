# Requirements: framework-neutral texts in triage (codesigliere#58)

Brainstorm 29.11.2026 (Codesigliere, ce-brainstorm, Lightweight, asynchronous; opus high), owner's answers of 29.11.2026 worked in (https://github.com/99LevelsUp/codesigliere/issues/58#issuecomment-7263444760, https://github.com/99LevelsUp/codesigliere/issues/58#issuecomment-7263461475); final version document-reviewed (ce-doc-review, 4 lenses, no P0/P1; findings applied). Analysis rests on the issue, its triage record (a lead, not a decision) and the repository at e4a46fa. Bundle codesigliere#46 (#46, #35, #39, #58).

### Summary

The triage prompt describes each Next step value by what its stage does and names no skill of any framework. The four `(ce-…)` parentheses go, and so does one framework-specific phrase. The prompt also tells the model to write the triage record in stage terms, because today the model reads files that still name ce-* skills. A test that fails today keeps framework skill names out of every triage prompt. The estimate rules and the estimate-history header also say that the minutes are only an indicative number for comparing issues (owner, R5a).

### Problem frame

What the repository shows today:
- The only framework names in the triage script are the four parentheses in the Next step rules: `Ideate (ce-ideate)`, `Brainstorm (ce-brainstorm)`, `Decide (ce-pov)`, `Debug (ce-debug)` (`issue-triage.py:600-603`). Apart from these, each line already describes the stage: decomposition, clarifying the spec, a question for the owner, diagnosis. Line 601 also says "brainstorm then runs in a lightweight mode". "Lightweight" is a scope tier of one framework's brainstorm skill (ce-brainstorm `references/phase-0.md:53`).
- The triage configuration (`hermes/triage-config.json`), the cron definition, the other prompts (`prompt_relations`, `prompt_closed`, `RELATED_RULES`, `RECORD`, `EFFORT_RULES`) and the flag labels' meanings (`issue-triage.py:61-66`) name no workflow framework. `EFFORT_RULES` mentions "an AI coding agent (Claude Code class)" (`issue-triage.py:631`). That calibrates the minutes, not the flow (kept, owner's Q3).
- The record is model output. The model has read access to the repository mirrors (`issue-triage.py:708-710`), where `SKILL.md:44`, `SKILL.md:112-115` and `references/flow.md` still map Next step values to ce-* skills until #53 rewrites them. Removing the parentheses from the prompt therefore does not guarantee a neutral record. The model can still copy "run ce-pov" from SKILL.md.
- The record shows the Next step value (`issue-triage.py:813`), not its description. The value names (Ideate, Brainstorm, Decide, Debug, Reject, Done) are stage names that #51 keeps "unless ideation finds a reason to change them".
- The issue speaks of "the triage prompt and the Next step option descriptions". The triage record read the second part as the prompt lines. The Next step options in the GitHub projects can also carry descriptions. The script reads only their ids and names (`issue-triage.py:180-181`), so the repository cannot tell what those descriptions say; a read of both projects on 29.11.2026 showed they name ce-* skills (R6).
- No existing test checks the prompt for framework names. `tests/test_triage_config.py:313-317` and `:433-439` check other prompt text.

A step agent that uses another framework reads "Decide (ce-pov)" in the prompt-derived reasoning, or "run ce-brainstorm" in a record. It then either looks for a skill it does not have or has to translate. The issue requires that nothing in the triage assume a framework.

### Requirements

**The prompt**
- R1. The Next step rules in the full-mode prompt (`rules()`, `issue-triage.py:599-604`) describe each value by its stage: what the stage does and when it is the right next step, in terms that let an agent find the matching tool in whatever framework it runs (e.g. Brainstorm: a detailed analysis of one concrete problem into an unambiguous spec; Ideate: splitting a broad issue into separate problems; Decide: preparing a decision with options and a recommendation for the owner; Debug: a root-cause diagnosis of wrong behaviour). They name no skill, plugin, command or tool of any workflow framework. The four parentheses go, and the value names stay. (owner, Q1 answer)
- R2. "brainstorm then runs in a lightweight mode" (line 601) becomes a neutral phrase that says the clarification is then short. The phrase does not use a framework's tier name.
- R3. The prompt's record instructions (`RECORD`, `issue-triage.py:615-626`) gain one rule. Every free-text field of the record (summary, current state, problems, prior decisions, reasons, alternatives, estimate basis, open questions) names the next step by its stage and never tell the next agent to run a particular framework's skill. The next agent maps the stage to its own framework. Evidence lines may still cite files and quote what they contain.
- R4. Every model prompt of the script (`prompt_full`, `prompt_relations`, `prompt_closed`) stays free of framework skill names after the change. Today only lines 600-603 break this rule.
- R5. `EFFORT_RULES` keeps "an AI coding agent (Claude Code class)". It anchors the minutes scale of the estimate history, not the workflow framework. (owner, Q3)
- R5a. `EFFORT_RULES` (`issue-triage.py:630-635`) and the header of the estimate-history comment (`ESTIMATE_HEADER`, `issue-triage.py:836-840`) state that the minutes are only an indicative number that need not be true: they serve to compare the complexity of issues with each other and are otherwise a rough guess; estimate consistently on the same scale so the comparison holds. Existing estimate-history comments keep their header: `add_estimate_row` (`:901-903`) only appends rows, and they are not backfilled (agent inference, in line with Q2). (owner, 29.11.2026, https://github.com/99LevelsUp/codesigliere/issues/58#issuecomment-7263461475)

**Outside the script**
- R6. The descriptions of the Next step options in projects #3 and #4 name `ce-*` skills today (checked 29.11.2026: `Ideate: ce-ideate: ...`, `Brainstorm: ce-brainstorm: ...`, `Decide: ce-pov: ...`, `Debug: ce-debug: ...`). They get neutral texts written the same way as R1, in the option-list update that #69 already needs (Decide out, Triage in), one write per project. This issue does not write the option list itself; it tells #69 the texts to use: for Ideate, Brainstorm, Debug and #69's new Triage value (no Decide text, #69 removes it), also without the tier word "lightweight" that the live Brainstorm description contains. (owner, Q1 (a))
- R7. Triage records already posted are not rewritten. A record becomes neutral when its issue is next triaged (for example the re-triage after brainstorm in the agreed flow direction, `SKILL.md:69`). (owner, Q2 (a))

**Verification**
- R8. A new `unittest` test fails before the change and passes after it. It asserts that `prompt_full`, `prompt_relations` and `prompt_closed` contain no `ce-<name>` skill token, and that `prompt_full` contains the R3 rule. Mutation check: putting back one parenthesis makes the test fail. It also asserts that `rules()` no longer contains the tier word "lightweight" (R2), and that `EFFORT_RULES` (so `prompt_full`) and `ESTIMATE_HEADER` contain the indicative-number statement of R5a; both assertions fail today.

### Key decisions

- **Descriptions help an agent find its own tool.** (session-settled: user-directed, 29.11.2026) Instead of naming a framework's tool, each stage is described so that an agent can find the right tool in its current framework. Governs R1, R6.
- **Project option descriptions are rewritten with #69's option update; old records are not re-rendered; the estimate scale keeps "Claude Code class" and is declared indicative (R5a).** (session-settled: user-approved, 29.11.2026: Q1 (a), Q2 (a), Q3 (a))
- **Describe stages, never name a framework's skills, in the triage and its configuration.** These are the owner's words from the issue body ("describe the stages instead", "Nothing in the flow, the triage or the configuration may assume a particular framework"). Governs R1-R4.
- **The record rule (R3) is a prompt instruction, not a script filter.** (agent inference: the record is free text, and its evidence lines legitimately cite files whose paths and contents contain `ce-`. A filter would damage the evidence, while the prompt removes the cause.) Governs R3.
- **No dependency on #51.** (agent inference; the triage record assumed one.) #51's body keeps the Next step values, and lines 600-603 already describe the stages, so R1 needs no new names. If #51 or #69 later renames a value, that issue edits the same lines anyway.
- **SKILL.md and flow.md stay out of scope; #53 rewrites them.** (agent inference from #53's body: "Replace the ce-* names in the skill and the step table".) This answers the triage record's question about `SKILL.md:44`. R3 covers the gap until #53 lands.
- **The value names stay as they are.** (agent inference: #51 keeps them, and #69 owns the Decide -> Triage change. Changing single-select options here would add a risky write, `SKILL.md:93`.)
- **The flag labels needs-prototype and needs-bakeoff stay.** (agent inference: their meanings, `issue-triage.py:61-66`, describe the activity without naming a skill. Labels are repository setup, and renaming them is outside a text change.)
- **Bundled with #46 (#46, #35, #39, #58); no change proposed.** (agent inference.) #58 edits `rules()` and `RECORD` in `issue-triage.py`. #39 changes the same function's Reject rule (line 604) and the record, and #46 adds Priority rules to the same prompt. #58's prompt test joins the suite #35 builds. One branch avoids editing the same prompt three times. Note for #69's brainstorm, not a proposal for #58: #69 rewrites the same lines 600-604 and is not in this bundle.
- **Tests follow the existing pure-function pattern (`tests/test_triage_config.py:313-317`, `:433-439`); no harness is needed.** (agent inference.)

### Scope boundaries

- SKILL.md, `references/flow.md` and the "Using ce-* tools" section stay unchanged here (#53).
- The adapter format and the stage -> skill mapping (#52, #55) and the stage contracts (#51) are out of scope.
- The Next step values, the model's output schema, the record layout and the script's writes stay unchanged, except the text of the estimate-history header (R5a).
- Existing estimate-history headers are not backfilled (R5a).
- Changing the Next step options of the GitHub projects is left to #69's option update (owner, Q1).
- Old records are not backfilled (owner, Q2).
- The triage model and its runner (`claude -p`, haiku) are unchanged. They are the agent that runs triage, not a workflow framework.

### Success criteria

- The R8 test is red before the change and green after it in CI (`.github/workflows/ci.yml`), and the mutation check turns it red again.
- No model prompt of the script contains a framework skill name: R8 checks this mechanically.
- A `--dry-run --only` round on 2-3 live issues, including one with Next step Decide, renders records whose free-text fields use stage terms and tell no agent to run a framework's skill.
- `EFFORT_RULES` and a newly created estimate-history comment state that the minutes are an indicative number for comparing issues (R5a), checked by R8.
- #69 carries the neutral option descriptions (R6) for its option-list update.

### Estimate

New estimate: 110 min (the triage estimate was 75 min).

Basis:
- Applying the owner's answers, updating the issue body, ce-doc-review and the Ready gate: about 30.
- Plan, inside the bundle's plan: about 5.
- Implementation (R1-R3, four lines, one phrase and one record rule; R5a, two texts): about 15.
- The R8 test, written to fail first, plus the mutation check: about 20.
- The neutral option texts handed to #69 (R6): about 5.
- ce-simplify-code and ce-code-review, plus fixes: about 15.
- PR, CI and a live dry run: about 20.

The growth over triage comes from the record rule (R3), the option-description check and the document-review gate. The bundle shares the gates, which is already counted.

