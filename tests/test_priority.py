"""Tests of Priority in the triage script: a required field of every configured project, read with the other
fields as its level (P1-P4), and derived for umbrellas from their open sub-issues without a model.

Standard library only: python3 -m unittest discover -s tests
"""
import json
import os
import re
import tempfile
import unittest
from unittest import mock

import harness
from test_triage_config import PRIORITY, board, fake_gql, node, project
from test_triage_rounds import RoundTest

t = harness.t


class PriorityIsRequired(unittest.TestCase):
    """A board without Priority, or without exactly one option for each of the levels P1-P4, is skipped with a
    notice. An option belongs to the level its name starts with ("P2 next"); the boards keep their names."""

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

    def test_missing_level(self):
        for option in PRIORITY:
            with self.subTest(option=option):
                notice = self.skipped(board("TWO", drop_option=("Priority", option)))
                self.assertIn("'Priority' has no option for " + option.split()[0], notice)

    def test_two_options_for_one_level(self):
        b = with_options(board("TWO"), "P2 soon")
        self.assertIn("'Priority' has more than one option for P2", self.skipped(b))

    def test_options_are_matched_by_their_level(self):
        b = with_options(board("X"), "Icebox", "", "P5 never", "P1x", "p1 lower")
        p = t.Project("o", 1, {"a": {}})
        with mock.patch.object(t, "gql", fake_gql({("o", 1): b})):
            t.discover(p)
        self.assertEqual(p.option("Priority", "P2"), "X-Priority-P2 next")
        self.assertEqual(p.priorities, dict(zip(t.PRIORITIES, PRIORITY)))

    def test_bare_level_names_are_options_too(self):
        b = board("X")
        for o in next(f for f in b["fields"]["nodes"] if f["name"] == "Priority")["options"]:
            o["name"] = o["name"].split()[0]
        p = t.Project("o", 1, {"a": {}})
        with mock.patch.object(t, "gql", fake_gql({("o", 1): b})):
            t.discover(p)
        self.assertEqual(p.option("Priority", "P4"), "X-Priority-P4 doubtful")

    def test_priority_is_read_as_its_level(self):
        # the fake GitHub answers every field whatever the query asks, so the queries are checked here: the alias
        # project_fields reads, the field's name and its single-select value
        asked = re.compile(r"\b" + re.escape('priority:fieldValueByName(name:"Priority")'
                                             '{... on ProjectV2ItemFieldSingleSelectValue{name}}'))
        for query in (t.LIST_Q, t.ISSUE_Q_FULL, t.ISSUE_Q_LEAN):
            self.assertRegex(query, asked)
        p = t.Project("o", 1, {"a": {}})
        p.id = "X-PROJECT"

        def read(name):
            return t.project_fields([{"id": "I", "project": {"id": "X-PROJECT"}, "priority": {"name": name}}],
                                    p)["priority"]
        self.assertEqual([read(n) for n in PRIORITY], list(t.PRIORITIES))
        self.assertEqual([read(n) for n in ("P2", "Icebox", "", "P1x")], ["P2", None, None, None])
        self.assertIsNone(t.project_fields([], p)["priority"])


def with_options(b, *names):
    """b with more Priority options."""
    field = next(f for f in b["fields"]["nodes"] if f["name"] == "Priority")
    field["options"] += [{"id": f"EXTRA-{n}", "name": n} for n in names]
    return b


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


class UmbrellaRound(RoundTest):
    """The umbrella pass alone: --max 0 leaves the leaves to later rounds. The board shows the real names."""

    def umbrella(self, fields, *subs):
        self.gh.add_issue("a", 1, title="Parser umbrella", body="Split by ideation.", type="Feature",
                          fields={"Status": "Backlog", "Product": "P", **fields})
        for n, (priority, extra) in enumerate(subs, 3):
            self.gh.add_issue("a", n, title=f"Parser part {n}", body="Parser work.", type="Task", parent="a#1",
                              fields={"Status": "Backlog", "Product": "P", "Estimate": 30, "Next step": "Brainstorm",
                                      **({"Priority": priority} if priority else {}), **extra})

    def test_own_value_replaced_by_the_derived_one(self):
        closed = {"Status": "Done", "Next step": "Done"}
        self.umbrella({"Estimate": 120, "Next step": "Ideate", "Priority": "P4 doubtful"},
                      ("P3 later", {}), ("P2 next", {}), ("P1 now", closed))
        self.gh.issue("a#5").update(state="CLOSED", reason="COMPLETED")
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(r.code, 0)
        self.assertEqual(r.writes, [
            ("comment+", "a#1", "estimates"),
            ("ledger", "a#1", "umbrella"),
            ("field", "a#1", "Estimate", 90),
            ("field", "a#1", "Priority", "P2 next"),
            ("clear", "a#1", "Next step"),
            ("state",),
            ("state",),
        ])
        change = "Priority P4 doubtful->P2 next (most urgent open sub-issue)"
        self.assertIn(change, r.ledger[0]["changes"])
        self.assertEqual(r.ledger[0]["priority"], "P2")
        line = next(x for x in r.report.splitlines() if x.startswith("a#1 [umbrella]"))
        self.assertIn(change, line)
        self.assertEqual(self.model.calls, [])

    def test_an_umbrella_without_one_gets_the_derived_value(self):
        self.umbrella({"Estimate": 60}, ("P3 later", {}), (None, {}))
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertIn(("field", "a#1", "Priority", "P3 later"), r.writes)
        self.assertIn("Priority none->P3 later (most urgent open sub-issue)", r.report)

    def test_nothing_written_when_no_sub_issue_has_one(self):
        self.umbrella({"Estimate": 60, "Priority": "P3 later"}, (None, {}), (None, {}))
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(r.writes, [("state",), ("state",)])
        self.assertEqual(self.gh.fields("a#1")["Priority"], "P3 later")
        self.assertEqual(r.report, "")

    def test_nothing_written_when_the_value_is_already_derived(self):
        self.umbrella({"Estimate": 60, "Priority": "P2 next"}, ("P2 next", {}), ("P3 later", {}))
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(r.writes, [("state",), ("state",)])
        self.assertEqual(r.report, "")
        self.assertNotIn("graphql:ISSUE_Q_LEAN", [kind for kind, _ in self.gh.calls])   # not even loaded

    def test_a_kept_value_is_not_rewritten_with_other_changes(self):
        self.umbrella({"Estimate": 60, "Priority": "P2 next", "Next step": "Ideate"}, ("P2 next", {}), ("P3 later", {}))
        r = harness.run_round(self.gh, self.model, "--max", "0")
        self.assertEqual(r.writes, [("ledger", "a#1", "umbrella"), ("clear", "a#1", "Next step"), ("state",),
                                    ("state",)])
        self.assertNotIn("Priority", r.report)

    def test_dry_run_reports_and_writes_nothing(self):
        self.umbrella({"Estimate": 60, "Priority": "P4 doubtful"}, ("P2 next", {}), ("P3 later", {}))
        r = harness.run_round(self.gh, self.model, "--max", "0", "--dry-run")
        self.assertEqual(r.writes, [])
        self.assertIn("Priority P4 doubtful->P2 next", r.report)
        self.assertEqual(self.gh.fields("a#1")["Priority"], "P4 doubtful")


if __name__ == "__main__":
    unittest.main()
