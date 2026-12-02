"""Tests of Priority in the triage script: a required field of every configured project, read with the other
fields, and derived for umbrellas from their open sub-issues without a model.

Standard library only: python3 -m unittest discover -s tests
"""
import json
import os
import tempfile
import unittest
from unittest import mock

import harness
from test_triage_config import board, fake_gql, node, project
from test_triage_rounds import RoundTest

t = harness.t


class PriorityIsRequired(unittest.TestCase):
    """A board without Priority, or without one of its four options, is skipped with a notice."""

    def skipped(self, bad_board):
        state, notices = {"config_noticed": {}}, []
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "config.json")
            with open(path, "w") as f:
                json.dump({"projects": [project("o", 1, {"a": {}}), project("o", 2, {"b": {}})]}, f)
            boards = {("o", 1): board("ONE"), ("o", 2): bad_board}
            with mock.patch.object(t, "gql", fake_gql(boards)):
                t.configure(path, state, notices)
        self.addCleanup(t.use_projects, [])
        self.assertEqual([str(p) for p in t.PROJECTS], ["o/projects/1"])
        self.assertEqual(len(notices), 1)
        self.assertIn("o/projects/2 skipped", notices[0])
        return notices[0]

    def test_missing_field(self):
        self.assertIn("'Priority' is missing", self.skipped(board("TWO", drop_field="Priority")))

    def test_missing_option(self):
        for option in ("P1", "P2", "P3", "P4"):
            with self.subTest(option=option):
                notice = self.skipped(board("TWO", drop_option=("Priority", option)))
                self.assertIn("'Priority' lacks the options " + option, notice)

    def test_priority_is_read_with_the_other_fields(self):
        # the fake GitHub answers every field whatever the query asks, so the queries are checked here
        for query in (t.LIST_Q, t.ISSUE_Q_FULL, t.ISSUE_Q_LEAN):
            self.assertIn('priority:fieldValueByName(name:"Priority")', query)
        p = t.Project("o", 1, {"a": {}})
        p.id = "X-PROJECT"
        nodes = [{"id": "I", "project": {"id": "X-PROJECT"}, "priority": {"name": "P2"}}]
        self.assertEqual(t.project_fields(nodes, p)["priority"], "P2")
        self.assertIsNone(t.project_fields([], p)["priority"])


def derived(index, key="u"):
    return t.umbrella_plan(index)[key][-1]


class UmbrellaPriority(unittest.TestCase):
    def test_most_urgent_open_sub_issue(self):
        index = {"u": node(["a", "b", "c"], priority="P4"),
                 "a": node(estimate=10, priority="P3"), "b": node(estimate=20, priority="P2"),
                 "c": node(estimate=30, priority="P1", open_=False, reason="COMPLETED")}
        self.assertEqual(derived(index), "P2")

    def test_nested_umbrellas_take_the_most_urgent_of_their_subtree(self):
        index = {"u": node(["v", "a"]), "v": node(["b", "c"], priority="P4"),
                 "a": node(estimate=10, priority="P3"), "b": node(estimate=20, priority="P4"),
                 "c": node(estimate=30, priority="P1")}
        plan = t.umbrella_plan(index)
        self.assertEqual((plan["v"][-1], plan["u"][-1]), ("P1", "P1"))

    def test_nothing_derived_when_no_sub_issue_has_one(self):
        index = {"u": node(["a", "b"], priority="P3"), "a": node(estimate=10), "b": node(estimate=20)}
        self.assertIsNone(derived(index))

    def test_values_that_are_not_a_priority_are_ignored(self):
        index = {"u": node(["a", "b"]), "a": node(estimate=10, priority="Someday"), "b": node(priority="P3")}
        self.assertEqual(derived(index), "P3")


class UmbrellaRound(RoundTest):
    """The umbrella pass alone: --max 0 leaves the leaves to later rounds."""

    def umbrella(self, fields, *subs):
        self.gh.add_issue("a", 1, title="Parser umbrella", body="Split by ideation.", type="Feature",
                          fields={"Status": "Backlog", "Product": "P", **fields})
        for n, (priority, extra) in enumerate(subs, 3):
            self.gh.add_issue("a", n, title=f"Parser part {n}", body="Parser work.", type="Task", parent="a#1",
                              fields={"Status": "Backlog", "Product": "P", "Estimate": 30, "Next step": "Brainstorm",
                                      **({"Priority": priority} if priority else {}), **extra})

    def test_own_value_replaced_by_the_derived_one(self):
        closed = {"Status": "Done", "Next step": "Done"}
        self.umbrella({"Estimate": 120, "Next step": "Ideate", "Priority": "P4"},
                      ("P3", {}), ("P2", {}), ("P1", closed))
        self.gh.issue("a#5").update(state="CLOSED", reason="COMPLETED")
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(r.code, 0)
        self.assertEqual(r.writes, [
            ("comment+", "a#1", "estimates"),
            ("ledger", "a#1", "umbrella"),
            ("field", "a#1", "Estimate", 90),
            ("field", "a#1", "Priority", "P2"),
            ("clear", "a#1", "Next step"),
            ("state",),
            ("state",),
        ])
        change = "Priority P4->P2 (most urgent open sub-issue)"
        self.assertIn(change, r.ledger[0]["changes"])
        self.assertEqual(r.ledger[0]["priority"], "P2")
        line = next(x for x in r.report.splitlines() if x.startswith("a#1 [umbrella]"))
        self.assertIn(change, line)
        self.assertEqual(self.model.calls, [])

    def test_an_umbrella_without_one_gets_the_derived_value(self):
        self.umbrella({"Estimate": 60}, ("P3", {}), (None, {}))
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertIn(("field", "a#1", "Priority", "P3"), r.writes)
        self.assertIn("Priority none->P3 (most urgent open sub-issue)", r.report)

    def test_nothing_written_when_no_sub_issue_has_one(self):
        self.umbrella({"Estimate": 60, "Priority": "P3"}, (None, {}), (None, {}))
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(r.writes, [("state",), ("state",)])
        self.assertEqual(self.gh.fields("a#1")["Priority"], "P3")
        self.assertEqual(r.report, "")

    def test_dry_run_reports_and_writes_nothing(self):
        self.umbrella({"Estimate": 60, "Priority": "P4"}, ("P2", {}), ("P3", {}))
        r = harness.run_round(self.gh, self.model, "--max", "0", "--dry-run")
        self.assertEqual(r.writes, [])
        self.assertIn("Priority P4->P2", r.report)
        self.assertEqual(self.gh.fields("a#1")["Priority"], "P4")


if __name__ == "__main__":
    unittest.main()
