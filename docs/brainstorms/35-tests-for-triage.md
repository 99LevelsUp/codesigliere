# Requirements: Tests for the triage script (codesigliere#35)

Brainstorm (27.11.2026, Hermes, ce-brainstorm, Standard). Moved from the issue comment (https://github.com/99LevelsUp/codesigliere/issues/35#issuecomment-7218747758) to the repository on 30.11.2026 without content changes.

The owner answered three questions at once in the Hermes session of 27.11.2026; his answers are recorded as decisions below. Taken as the next member of the bundle of #46 (started bundles first). The draft went through ce-doc-review (coherence, feasibility, scope guardian, adversarial); all findings are applied.

### Summary

One test suite for the triage script, in two layers: unit tests of the functions that guard safety and data (the fence, neutralising, withholding outside candidates, quarantine, search filtering, mentions) plus the drift guard of `tools/deploy.sh`, and a reusable end-to-end harness that runs whole triage rounds against a fake GitHub and a fake model, proving the write order, that a dry run writes nothing, and the bugs that show only in a whole round. Every known open bug that a test can show gets a test now, marked as an expected failure with its issue number, so its fix later only removes the mark.

### Problem frame

Fixes to the triage script are verified mostly by dry runs. Since #31 and #63, `tests/test_triage_config.py` (stdlib `unittest`, run in CI) covers configuration, discovery, mode selection, umbrella sums, labels, records and two projects. It does not cover the safety parts (the untrusted-text fence, neutralising what is posted, withholding outside authors' candidate text), the write order, the dry run or umbrella quarantine. The known bugs #2-#14 and #45 have no test that would show their fix works.

### Requirements

- R1. Framework: the standard library `unittest`, as today; no new dependency. (The issue body said pytest; the existing suite and CI settled it.)
- R2. Unit tests for behaviour that is correct today: the fence and `defang`, `neutralise` and its variants (secrets, HTML, mentions, references, links, markdown structure), withholding the text of outside authors' candidates, umbrella quarantine and its expiry, hybrid-search result filtering (only the queried repository, case-insensitive, no pull requests), mention parsing edge cases (`owner/repo#N`, `x.repo#N`, URL fragments), and `tools/deploy.sh`'s drift guard (first deploy without a previous configuration, a hand-written live configuration, a live copy edited after a deploy).
- R3. A reusable end-to-end harness that runs whole triage rounds (`main()`) against a fake GitHub (recorded GraphQL and REST answers, recording every write) and a fake model (recorded structured output). It proves today's write order of full mode: project item, Product, empty Status, type, labels, links, Status change, estimate history, comment, ledger, then Estimate and Next step last. It proves that `--dry-run` makes no write, where a write is a GraphQL mutation, a REST call other than GET, a ledger line or `state.json`; working files in the test's own data directory (lock, `dry/`, context, log) are allowed. It also hosts the known-bug scenarios that show only in a whole round (#6, #7, #13 with `--parallel` above 1, #14 with `--max`).
  - Note (02.12.2026, plan of bundle #46, `docs/plans/bundle-46.md` KTD2 and "Changes to the origin documents"): the fake GitHub is an in-memory model of projects, repositories and issues, not recorded answers. It answers each GraphQL query and REST call from that state in the shape of the real query, so later units extend one fake instead of re-recording answers. The fake model also returns canned results per issue key, not recorded structured output. The intent is unchanged: whole rounds without the network, with every write recorded in order. Implemented in `tests/harness.py` (`FakeGitHub`, `FakeModel`, `run_round`).
- R3a. Test seams of the harness, so that no test reaches live data, the network or real time: `sys.argv` with `--config` pointing to a temporary configuration (the default path is fixed at import); a fake `run` that answers both `gh` and `git` (so `refresh_mirrors`, `git log` in `write_context` and every GitHub call are faked); a fake `ask_model` (never the real `claude`); `SEARCH_INTERVAL_S = 0`; and the search state (`_last_search`, `_search_down`) and the repository-label cache reset before each test. The existing redirection of the data directory stays.
- R4. Known bugs: every open Bug of hermes-flow that a test can show gets a test now that demonstrates it, marked `expectedFailure` with the issue number in the test name or docstring. Each such test uses only today's API and must fail on an assertion: `expectedFailure` also hides errors (an exception in the test or a broken fake counts as an expected failure, and one failing subtest marks the whole test), so at review every bug test is run once without the mark to see it fail on its assertion. A fix that makes such a test pass turns it into an "unexpected success", which fails the suite, so the fix must remove the mark; the rule "a test that fails without the fix" stays met. Candidates: #2 fence faked by nine or more `=`, #3 sub-issues of an outside issue counted as trusted, #4 git log subjects outside the fence, #5 an outage while looking up mentions does not stop the loop, #6 relations mode treats an incomplete search as a failure, #7 a failed link is never retried, #9 repeated estimate-history rows (including the write order it asks for: estimate history after the comment), #11 failing umbrella updates never quarantined, #12 relations update drops earlier reasons, #13 outside cap checked per batch, #14 outside flood starves closed and relations work, #45 deploy refuses drift the repository already contains. A bug that cannot be shown by a test is listed with the reason: #8 is GitHub's server behaviour (hybrid search needs every word), which a fake cannot reproduce; #10 can only be tested against a chosen fix (trim the oldest rows or continue in a new comment), so its test belongs to the fix; #21 is documentation.
- R5. The test parts of #61 (search filtering, mentions, the deploy drift guard) move into this issue; #61 keeps only the optional discovery cache, and its body is changed to say so.
- R6. The suite runs in CI (as today) and never touches the live data directory (`~/.hermes/data/issue-triage`) or the network.
- R7. The drift-guard tests of `tools/deploy.sh` build their own temporary repository with a local bare "origin", a copy of `deploy.sh`, `HERMES_HOME` pointing to a temporary directory and a git identity in the environment: in CI the checkout is a detached merge, so the script cannot run against the real repository.

### Key decisions

- Tests for known bugs are written now as expected failures (session-settled: user-directed — chosen over leaving each test to its fix: the fixes then start from a ready failing test).
- The test parts of #61 merge into this issue; the discovery cache stays in #61 (session-settled: user-directed — chosen over keeping #61 separate in the bundle and over merging the cache too).
- Two layers, unit tests plus end-to-end rounds (session-settled: user-directed — chosen over unit tests only: write order and the dry run are proven only by a whole round).
- `unittest`, not pytest. (agent inference from the existing suite and CI)

### Scope boundaries

- Fixing the bugs: the fixes stay in #2-#14 and #45; this issue only writes their tests.
- The sandbox canary after a Claude CLI update (#38).
- The discovery cache (#61).
- Coverage targets or a coverage tool.

### Success criteria

- CI runs the suite green: correct behaviour passes, every known-bug test is an expected failure.
- Reverting any of the safety functions (fence, neutralising, withholding) or reordering the final field writes makes at least one test fail (mutation check, as done for #31 and #63).
- An end-to-end round with `--dry-run` records zero writes (R3's definition).

### Estimate

New estimate: 600 min (the triage estimate was 200 min). The scope grew by the known-bug tests (12 testable bugs), the end-to-end harness with its fake GitHub and model and the bug scenarios it hosts, the test repository for `deploy.sh`, and the test parts of #61; the existing harness (`fake_gql`, mocked `gh`, temporary data directory) lowers the cost of the unit layer.

### Open questions

None for the owner.
