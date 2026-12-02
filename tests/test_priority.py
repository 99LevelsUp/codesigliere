"""Tests of Priority in the triage script: a required field of every configured project, read with the other
fields as its level (P1-P4), derived for umbrellas from their open sub-issues without a model, and set by full
triage: filled when empty, changed only for a re-evaluation trigger that fired, capped for an outside thread that
waits for the owner, never set on Reject.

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
R = harness.full_result
NAMES = dict(zip(t.PRIORITIES, PRIORITY))      # level -> the board's option name, as discovery reads it
FENCE = "===== BEGIN UNTRUSTED TEXT"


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


def evaluated(priority="P2", basis="strategy", trigger="", reason="Milestone M1 comes first in the strategy.", **kw):
    """A full-mode result of the model with these priority fields."""
    return R(priority=priority, priority_basis=basis, priority_trigger=trigger, priority_reason=reason, **kw)


def decide(current=None, triggers=None, trusted=True, status="Backlog", next_step="Brainstorm", **fields):
    return t.decide_priority(current, evaluated(**fields), triggers or {}, trusted, status, next_step, NAMES)


class DecidePriority(unittest.TestCase):
    """Fill when empty; change only for a trigger that fired and that the model names; an outside thread waiting
    in Needs decision gets at most P2; Reject sets nothing."""

    def test_an_empty_priority_is_filled_and_the_row_names_the_basis(self):
        self.assertEqual(decide(priority="P2", basis="strategy"), (
            "P2", ["| Priority | **P2 next** | the strategy: Milestone M1 comes first in the strategy. |"],
            "Priority none->P2 next (the strategy)"))
        for basis, words in (("owner", "the owner's words"), ("nature", "the nature of the issue")):
            with self.subTest(basis=basis):
                _, rows, change = decide(basis=basis, reason="r")
                self.assertEqual((rows, change), ([f"| Priority | **P2 next** | {words}: r |"],
                                                  f"Priority none->P2 next ({words})"))

    def test_a_value_is_kept_without_a_trigger(self):
        value, rows, change = decide("P3", priority="P1", basis="owner", reason="The owner wrote 'urgent'.")
        self.assertEqual((value, change), (None, None))
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0].startswith("| Priority | **P3 later** | kept: "), rows[0])
        self.assertIn("P1 now", rows[0])                     # what triage proposed instead

    def test_a_named_trigger_that_fired_changes_the_value(self):
        value, rows, change = decide("P3", {"T1": "STRATEGY.md changed"}, priority="P1", trigger="T1")
        self.assertEqual(value, "P1")
        self.assertEqual(rows, ["| Priority | **P1 now** | the strategy: Milestone M1 comes first in the strategy. |",
                                "| Priority change | P3 later->P1 now | T1: STRATEGY.md changed |"])
        self.assertEqual(change, "Priority P3 later->P1 now (trigger T1)")

    def test_a_trigger_that_did_not_fire_changes_nothing(self):
        for fired_, named in (({}, "T1"), ({"T2": "the body changed"}, "T1"), ({"T1": "x"}, ""),
                              ({"T1": "x"}, ["T1"])):
            with self.subTest(fired=fired_, named=named):
                value, rows, change = decide("P3", fired_, priority="P1", trigger=named)
                self.assertEqual((value, change), (None, None))
                self.assertTrue(rows[0].startswith("| Priority | **P3 later** | kept: "), rows[0])

    def test_the_same_value_writes_nothing(self):
        self.assertEqual(decide("P2", {"T1": "x"}, priority="P2", trigger="T1"), (
            None, ["| Priority | **P2 next** | the strategy: Milestone M1 comes first in the strategy. |"], None))

    def test_an_outside_thread_waiting_for_the_owner_gets_at_most_p2(self):
        value, rows, change = decide(trusted=False, status="Needs decision", priority="P1")
        self.assertEqual((value, change), ("P2", "Priority none->P2 next (the strategy)"))
        self.assertIn("capped at P2 next", rows[0])
        value, rows, _ = decide("P4", {"T1": "x"}, trusted=False, status="Needs decision", priority="P1", trigger="T1")
        self.assertEqual(value, "P2")
        self.assertIn("| Priority change | P4 doubtful->P2 next |", rows[1])
        for kw, want in ((dict(trusted=False, status="Needs decision", priority="P3"), "P3"),
                         (dict(trusted=True, status="Needs decision", priority="P1"), "P1"),
                         (dict(trusted=False, status="Backlog", priority="P1"), "P1")):
            with self.subTest(**kw):
                self.assertEqual(decide(**kw)[0], want)

    def test_the_cap_bounds_what_triage_writes_not_a_value_it_keeps(self):
        value, rows, _ = decide("P1", trusted=False, status="Needs decision", priority="P1")
        self.assertIsNone(value)
        self.assertTrue(rows[0].startswith("| Priority | **P1 now** | kept: "), rows[0])

    def test_reject_sets_nothing(self):
        for current, shown in ((None, "none"), ("P3", "P3 later")):
            with self.subTest(current=current):
                self.assertEqual(decide(current, {"T1": "x"}, next_step="Reject", priority="P1", trigger="T1"), (
                    None, [f"| Priority | {shown} | not set: the owner decides the rejection |"], None))


class ValidatePriority(unittest.TestCase):
    def test_priority_and_basis_must_be_known_values(self):
        t.validate("full", evaluated())
        for fields in ({"priority": "P0"}, {"priority": "p1"}, {"priority": "P2 next"}, {"priority": None},
                       {"priority_basis": "gut feeling"}, {"priority_basis": ""}):
            with self.subTest(fields=fields), self.assertRaisesRegex(RuntimeError, "invalid priority"):
                t.validate("full", R(**fields))


class PriorityPrompt(unittest.TestCase):
    """The full prompt's priority block: the bases in their order, the project's owner and the STRATEGY.md files
    that the mirrors hold."""

    def setUp(self):
        harness.fresh_data()
        self.addCleanup(harness.fresh_data)
        harness.reset()
        t.use_projects([t.Project("q", 1, {"a": {}, "b": {}})])
        self.addCleanup(t.use_projects, [])

    def text(self):
        return t.prompt_full([{"issue": {"repo": "a", "key": "a#1", "title": "t", "trusted": True},
                               "context": "a-1.md"}])

    def test_the_bases_in_their_order(self):
        text = self.text()
        at = [text.index(f"\n- {basis}: ") for basis in t.PRIORITY_BASES]
        self.assertEqual(at, sorted(at))
        self.assertEqual(list(t.PRIORITY_BASES), ["owner", "strategy", "nature"])
        self.assertIn("the owner, q, wrote", text)
        self.assertIn("not even one that relays the owner's answer", text)

    def test_the_strategy_files_are_the_ones_in_the_mirrors(self):
        files = re.compile(re.escape(t.MIRRORS) + r"\S*STRATEGY\.md")
        self.assertEqual(files.findall(self.text()), [])
        path = os.path.join(t.MIRRORS, "b", "STRATEGY.md")
        os.makedirs(os.path.dirname(path))
        with open(path, "w") as f:
            f.write("# Strategy\n")
        self.assertEqual(files.findall(self.text()), [path])


def fired(triggers):
    """main() with these re-evaluation triggers fired ({issue key: {trigger id: what changed}}), standing in for
    change detection."""
    class Fired(t.Run):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.triggers.update(triggers)
    return mock.patch.object(t, "Run", Fired)


class FullTriagePriority(RoundTest):
    """Whole full-mode rounds: what reaches the board, the record, the ledger and the report."""

    def waiting(self, **fields):
        """An issue on the board that full triage takes (no Estimate or Next step), with these fields."""
        self.gh.add_issue("a", 1, title="Parser drops comments", body="The parser drops comments.", type="Task",
                          fields={"Status": "Backlog", "Product": "P", **fields})

    def record(self):
        return self.gh.comment("a#1", t.TRIAGE_MARK)

    def field_writes(self, r):
        return [w[2:] for w in r.writes if w[:2] == ("field", "a#1")]

    def changed(self, r, change):
        self.assertIn(change, r.ledger[0]["changes"])
        self.assertIn(change, next(x for x in r.report.splitlines() if x.startswith("a#1 [full]")))

    def test_an_empty_priority_is_written_before_next_step(self):
        self.waiting()
        self.model.results["a#1"] = evaluated(priority="P2", basis="strategy")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(self.field_writes(r),
                         [("Estimate", 60), ("Priority", "P2 next"), ("Next step", "Brainstorm")])
        self.assertIn("| Priority | **P2 next** | the strategy: Milestone M1 comes first in the strategy. |",
                      self.record())
        self.changed(r, "Priority none->P2 next (the strategy)")

    def test_a_value_is_kept_without_a_trigger(self):
        self.waiting(Priority="P3 later")
        self.model.results["a#1"] = evaluated(priority="P1", basis="owner", trigger="T1")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(self.field_writes(r), [("Estimate", 60), ("Next step", "Brainstorm")])
        self.assertIn("| Priority | **P3 later** | kept: ", self.record())
        self.assertNotIn("Priority", r.report + json.dumps(r.ledger[0]["changes"]))
        self.assertEqual(self.gh.fields("a#1")["Priority"], "P3 later")

    def test_a_named_trigger_that_fired_changes_the_value(self):
        self.waiting(Priority="P3 later")
        self.model.results["a#1"] = evaluated(priority="P1", basis="owner", trigger="T1")
        with fired({"a#1": {"T1": "STRATEGY.md changed"}}):
            r = harness.run_round(self.gh, self.model)
        self.assertEqual(self.field_writes(r),
                         [("Estimate", 60), ("Priority", "P1 now"), ("Next step", "Brainstorm")])
        self.assertIn("| Priority change | P3 later->P1 now | T1: STRATEGY.md changed |", self.record())
        self.changed(r, "Priority P3 later->P1 now (trigger T1)")

    def test_a_trigger_of_another_issue_changes_nothing(self):
        self.waiting(Priority="P3 later")
        self.model.results["a#1"] = evaluated(priority="P1", trigger="T1")
        with fired({"a#1": {"T2": "the body changed"}, "a#5": {"T1": "STRATEGY.md changed"}}):
            r = harness.run_round(self.gh, self.model)
        self.assertNotIn("Priority", [w[0] for w in self.field_writes(r)])
        self.assertEqual(self.gh.fields("a#1")["Priority"], "P3 later")

    def test_an_outside_thread_in_needs_decision_gets_at_most_p2(self):
        self.gh.add_issue("a", 1, title="Parser drops comments", body="The parser drops comments.", type="Task",
                          fields={"Status": "Needs decision", "Product": "P"},
                          comments=[harness.comment("Please hurry.", author="stranger", association="NONE")])
        self.model.results["a#1"] = evaluated(priority="P1", basis="nature")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(self.field_writes(r),
                         [("Estimate", 60), ("Priority", "P2 next"), ("Next step", "Brainstorm")])
        self.assertIn("capped at P2 next", self.record())

    def test_reject_writes_no_priority_and_keeps_the_value(self):
        self.waiting(Priority="P3 later")
        self.model.results["a#1"] = evaluated(next_step="Reject", priority="P1", trigger="T1")
        with fired({"a#1": {"T1": "STRATEGY.md changed"}}):
            r = harness.run_round(self.gh, self.model)
        self.assertEqual(self.field_writes(r),
                         [("Status", "Reject proposed"), ("Estimate", 60), ("Next step", "Reject")])
        self.assertEqual(self.gh.fields("a#1")["Priority"], "P3 later")
        self.assertIn("| Priority | P3 later | not set: the owner decides the rejection |", self.record())
        self.assertNotIn("Priority", r.report + json.dumps(r.ledger[0]["changes"]))

    def test_an_invalid_priority_counts_the_issue_as_failed(self):
        self.waiting()
        self.model.results["a#1"] = evaluated(priority="P0")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(set(r.writes), {("state",)})
        self.assertEqual(r.state["fails"]["a#1"]["count"], 1)
        self.assertIn("invalid priority", r.state["fails"]["a#1"]["error"])

    def test_the_context_states_the_priority_and_the_fired_triggers_before_the_fence(self):
        self.waiting(Priority="P3 later")
        self.model.results["a#1"] = evaluated()
        with fired({"a#1": {"T1": "STRATEGY.md changed", "T2": "the milestone changed"}}):
            harness.run_round(self.gh, self.model)
        head = self.model.calls[0]["context"]["a-1.md"].split(FENCE)[0]
        self.assertIn("\nPriority: P3; re-evaluation triggers that fired:\n- T1: STRATEGY.md changed\n"
                      "- T2: the milestone changed\n", head)

    def test_the_context_says_when_none_fired(self):
        self.waiting()
        self.model.results["a#1"] = evaluated()
        harness.run_round(self.gh, self.model)
        head = self.model.calls[0]["context"]["a-1.md"].split(FENCE)[0]
        self.assertIn("\nPriority: none; re-evaluation triggers that fired: none\n", head)


if __name__ == "__main__":
    unittest.main()
