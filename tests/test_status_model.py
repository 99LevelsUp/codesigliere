"""The status model (bundle #70): Status shows the phase only (Backlog, Analyzed, Planned, Done); Next step offers
Ideate, Brainstorm, Debug, Reject, Triage and Done, and only scripts set Triage; umbrellas take the least advanced phase
of their open sub-issues and never carry the flag; the good-first-issue guard reads the flag (69-R1, 69-R4, 69-R7,
69-R8, 65-R1, 65-R2).

The transition tests pin what the script does while the boards still carry the options the migration removes last,
and items may still hold them (the plan's transition tolerance).

Standard library only: python3 -m unittest discover -s tests
"""
import json
import unittest

import harness
from test_triage_rounds import RoundTest

t = harness.t
R = harness.full_result

# the options of the old model that the migration removes last: only this fixture names them
OLD_OPTIONS = {"Status": ("Needs decision", "Reject proposed"), "Next step": ("Decide",)}


def with_old_options(gh):
    """The board during the migration: Ready and In progress renamed, Triage added, the old options still there."""
    p = gh.projects[0]
    for field, names in OLD_OPTIONS.items():
        for name in names:
            p["options"][field][name] = f"O-{p['number']}-{field}-{name}"


class Model(unittest.TestCase):
    def test_the_model_is_never_offered_decide_or_triage(self):
        enum = t.FIELDS_FULL["next_step"]["enum"]
        self.assertEqual(enum, ["Ideate", "Brainstorm", "Debug", "Reject"])
        text = t.rules(t.Project("o", 1, {"a": {}}))
        self.assertNotRegex(text, r"\n- (Decide|Triage):")

    def test_a_choice_between_named_options_goes_to_brainstorm(self):
        text = t.rules(t.Project("o", 1, {"a": {}}))
        brainstorm = next(line for line in text.splitlines() if line.startswith("- Brainstorm:"))
        self.assertIn("choice between named options", brainstorm)
        self.assertIn("recommendation", brainstorm)

    def test_decide_and_triage_from_the_model_are_refused(self):
        for step in ("Decide", "Triage"):
            with self.subTest(step=step), self.assertRaisesRegex(RuntimeError, "invalid next step"):
                t.validate("full", R(next_step=step))

    def test_the_board_needs_the_phases_and_triage(self):
        self.assertEqual(t.REQUIRED_FIELDS["Status"], ("Backlog", "Analyzed", "Planned", "Done"))
        self.assertEqual(t.REQUIRED_FIELDS["Next step"], ("Ideate", "Brainstorm", "Debug", "Reject", "Triage", "Done"))


class UmbrellaFlag(RoundTest):
    """69-R7 (N8A): an umbrella never carries the flag; one set by hand is cleared and reported in the chat line."""

    def umbrella(self, flag=True, repo_has_field=True):
        if not repo_has_field:
            self.gh.issue_fields["a"] = []
        self.gh.add_issue("a", 1, title="Parser umbrella", body="Split by ideation.", type="Feature", flag=flag,
                          fields={"Status": "Backlog", "Product": "P", "Estimate": 30, "Priority": "P3 later"})
        self.gh.add_issue("a", 3, title="Parser part", body="Parser work.", type="Task", parent="a#1",
                          fields={"Status": "Backlog", "Product": "P", "Estimate": 30, "Next step": "Brainstorm",
                                  "Priority": "P3 later"})

    def test_a_hand_set_flag_is_cleared_and_reported(self):
        self.umbrella(flag=False)
        self.gh.flag_by_hand("a#1", True)
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(r.code, 0)
        self.assertFalse(self.gh.issue("a#1")["flag"])
        self.assertEqual([w for w in r.writes if w[0] != "state"],
                         [("flag", "a#1", False), ("ledger", "a#1", "umbrella")])
        line = next(x for x in r.report.splitlines() if x.startswith("a#1 [umbrella]"))
        self.assertIn("flag cleared", line)
        again = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(again.writes, [("state",), ("state",)])

    def test_a_dry_run_only_reports_it(self):
        self.umbrella()
        r = harness.run_round(self.gh, self.model, "--max", "0", "--dry-run")
        self.assertEqual(r.writes, [])
        self.assertTrue(self.gh.issue("a#1")["flag"])
        self.assertIn("flag cleared", r.report)

    def test_nothing_where_the_repository_has_no_field(self):
        self.umbrella(repo_has_field=False)
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertFalse([w for w in r.writes if w[0] in ("flag", "ledger")])
        self.assertNotIn("a#1 [umbrella]", r.report)

    def test_an_unflagged_umbrella_in_step_is_left_alone(self):
        self.umbrella(flag=False)
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(r.writes, [("state",), ("state",)])


class Transition(RoundTest):
    """While the boards still carry the old options, the script accepts them, never writes them to a leaf and lets
    the migration move the items that hold them."""

    def test_a_board_with_the_old_options_is_accepted(self):
        with_old_options(self.gh)
        self.gh.add_issue("a", 1, title="Parser drops comments", body="The parser drops comments.")
        self.model.results["a#1"] = R()
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(r.code, 0)
        self.assertNotIn("lacks", r.report)
        self.assertEqual(self.gh.fields("a#1")["Next step"], "Brainstorm")

    def test_an_old_leaf_ranks_as_backlog_and_its_umbrella_moves_in_one_round(self):
        with_old_options(self.gh)
        self.gh.add_issue("a", 1, title="Parser umbrella", body="Split by ideation.", type="Feature",
                          fields={"Status": "Needs decision", "Product": "P", "Estimate": 60, "Priority": "P3 later"})
        for n, status in ((3, "Planned"), (4, "Needs decision"), (5, "Reject proposed")):
            self.gh.add_issue("a", n, title=f"Parser part {n}", body="Parser work.", type="Task", parent="a#1",
                              fields={"Status": status, "Product": "P", "Estimate": 20, "Next step": "Brainstorm",
                                      "Priority": "P3 later"})
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(r.code, 0)
        self.assertEqual(self.gh.fields("a#1")["Status"], "Backlog")
        self.assertEqual([w for w in r.writes if w[0] == "field"], [("field", "a#1", "Status", "Backlog")])
        self.assertEqual([self.gh.fields(f"a#{n}")["Status"] for n in (3, 4, 5)],
                         ["Planned", "Needs decision", "Reject proposed"])
        again = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(again.writes, [("state",), ("state",)])

    def test_next_step_decide_gets_no_mode_and_no_write(self):
        with_old_options(self.gh)
        self.gh.add_issue("a", 1, title="Parser choice", body="Option A or option B?", type="Task",
                          fields={"Status": "Backlog", "Product": "P", "Estimate": 30, "Next step": "Decide",
                                  "Priority": "P3 later"})
        summary = dict(key="a#1", open=True, subs_total=0, next_step="Decide", estimate=30, reopened=False)
        self.assertIsNone(t.wanted_mode(summary, {"relations_checked": {"a#1": "x"}}))
        with open(t.STATE, "w") as f:
            json.dump({"relations_checked": {"a#1": "2026-12-01T00:00:00+00:00"}, "search_version": t.SEARCH_VERSION},
                      f)
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(r.code, 0)
        self.assertEqual([w for w in r.writes if len(w) > 1 and w[1] == "a#1"], [])
        self.assertEqual(self.gh.fields("a#1")["Next step"], "Decide")
        self.assertEqual(self.model.calls, [])


class Labels(unittest.TestCase):
    """69-R8 and 65-R2: the good-first-issue guard reads the flag; the label question is no contradiction."""

    def setUp(self):
        t.use_projects([t.Project("o", 1, {"a": {}})])
        self.addCleanup(t.use_projects, [])

    def plan(self, flag, labels=()):
        issue = {"repo": "a", "labels": list(labels), "status": "Backlog", "flag": flag}
        return t.plan_labels(issue, {"labels_add": ["good first issue"], "labels_remove": [],
                                     "next_step": "Brainstorm"})

    def test_good_first_issue_never_while_the_flag_is_set(self):
        self.assertEqual(self.plan(True), ([], []))
        self.assertEqual(self.plan(True, ["good first issue"]), ([], ["good first issue"]))
        for flag in (False, None):
            with self.subTest(flag=flag):
                self.assertEqual(self.plan(flag), (["good first issue"], []))

    def test_no_question_contradiction(self):
        for step in ("Brainstorm", "Reject", "Debug"):
            with self.subTest(step=step):
                self.assertEqual(t.label_contradictions(["question"], "Feature", step), [])


if __name__ == "__main__":
    unittest.main()
