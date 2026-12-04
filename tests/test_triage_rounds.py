"""Whole triage rounds (main()) against the in-memory fake GitHub and the fake model of tests/harness.py.
They pin today's write order, the write-free dry run and the round-level behaviour of each mode.

A write is a GraphQL mutation, a REST call other than GET, a project item edit, a ledger line or a save of
state.json (35-R3). Standard library only: python3 -m unittest discover -s tests
"""
import os
import unittest
from datetime import datetime

import harness

t = harness.t
R = harness.full_result


class RoundTest(unittest.TestCase):
    def setUp(self):
        harness.fresh_data()
        self.addCleanup(harness.fresh_data)
        self.gh = harness.FakeGitHub(repos={"a": {"product": "P"}})
        self.model = harness.FakeModel()
        # a finished, closed issue on the board: a candidate for the others, no work of its own
        self.gh.add_issue("a", 2, title="Earlier parser work", body="Parser rewrite.", state="CLOSED",
                          reason="COMPLETED", type="Task",
                          fields={"Status": "Done", "Product": "P", "Next step": "Done", "Estimate": 30})

    def new_issue_that_triage_rejects(self):
        """A new trusted issue whose triage takes every write path of full mode except Priority, which Reject never
        sets (35-R3's order)."""
        self.gh.add_issue("a", 1, title="Parser drops comments", body="The parser drops comments.")
        self.gh.search["a"] = [2]
        self.gh.git_log["a"] = ["abc1234 parser: first cut (#1)", "def5678 unrelated (#10)"]
        self.model.results["a#1"] = R(next_step="Reject", type="Task", minutes=60, labels_add=["documentation"],
                                      related=[harness.pick("a", 2, "the same parser")])


class FullRound(RoundTest):
    def test_write_order_of_full_mode(self):
        """A Reject parks in the crash-safe order: the pending park is saved before the record, which carries the
        question; the flag comes right before Next step, which stays last; the Status stays in its phase."""
        self.new_issue_that_triage_rejects()
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(r.code, 0)
        self.assertEqual(r.writes, [
            ("state",),                                         # after the umbrella pass
            ("item", "a#1"),
            ("field", "a#1", "Product", "P"),
            ("field", "a#1", "Status", "Backlog"),              # empty Status
            ("type", "a#1", "Task"),
            ("labels+", "a#1", ("documentation",)),
            ("state",),                                         # the picks' reasons, before the first link (#12)
            ("link", "a#1", "a#2"),
            ("state",),                                         # the pending park, before its record
            ("comment+", "a#1", "estimates"),                   # estimate history before the comment (#9)
            ("comment+", "a#1", "triage"),
            ("ledger", "a#1", "triage"),
            ("field", "a#1", "Estimate", 60),
            ("flag", "a#1", True),                              # the question waits for the owner
            ("field", "a#1", "Next step", "Reject"),            # last: marks the issue as triaged
            ("state",),                                         # after the batch
            ("state",),                                         # finish
        ])

    def test_write_order_with_a_priority(self):
        """A new idea by an outside author takes the Priority path too and parks for the owner's approval (69-R6): its
        Status stays Backlog, its Priority comes between Estimate and the flag, capped at P2 while it waits, and its
        Next step is Triage."""
        self.gh.add_issue("a", 1, title="Parser drops comments", body="The parser drops comments.", author="stranger",
                          association="NONE")
        self.gh.search["a"] = [2]
        self.model.results["a#1"] = R(type="Feature", minutes=60, labels_add=["documentation"], priority="P1",
                                      priority_basis="nature", related=[harness.pick("a", 2, "the same parser")])
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(r.code, 0)
        self.assertEqual(r.writes, [
            ("state",),
            ("item", "a#1"),
            ("field", "a#1", "Product", "P"),
            ("field", "a#1", "Status", "Backlog"),
            ("type", "a#1", "Feature"),
            ("labels+", "a#1", ("documentation",)),
            ("state",),
            ("link", "a#1", "a#2"),
            ("state",),
            ("comment+", "a#1", "estimates"),
            ("comment+", "a#1", "triage"),
            ("ledger", "a#1", "triage"),
            ("field", "a#1", "Estimate", 60),
            ("field", "a#1", "Priority", "P2 next"),            # the model's P1, capped
            ("flag", "a#1", True),
            ("field", "a#1", "Next step", "Triage"),            # still last
            ("state",),
            ("state",),
        ])

    def test_full_round_leaves_github_and_the_files_consistent(self):
        self.new_issue_that_triage_rejects()
        r = harness.run_round(self.gh, self.model)
        issue = self.gh.issue("a#1")
        self.assertEqual(self.gh.fields("a#1"),
                         {"Product": "P", "Status": "Backlog", "Estimate": 60, "Next step": "Reject"})
        self.assertEqual((issue["type"], issue["labels"], issue["related"]), ("Task", ["documentation"], {"a#2"}))
        self.assertEqual(self.gh.issue("a#2")["related"], {"a#1"})
        triage = self.gh.comment("a#1", t.TRIAGE_MARK)
        self.assertIn(f"{t.ref('a#2')} (closed) Earlier parser work: the same parser", triage)
        self.assertIn("abc1234 parser: first cut (#1)", self.model.calls[0]["context"]["a-1.md"])
        self.assertNotIn("def5678", self.model.calls[0]["context"]["a-1.md"])
        self.assertEqual([(x["stage"], x["issue"], x["next_step"]) for x in r.ledger], [("triage", 1, "Reject")])
        self.assertIn("a#1", r.state["relations_checked"])
        self.assertIn("a#1 [full] Parser drops comments: added to project", r.report)
        self.assertEqual([c["keys"] for c in self.model.calls], [["a#1"]])

    def test_every_issue_write_bumps_updated_at(self):
        self.new_issue_that_triage_rejects()
        before = self.gh.issue("a#1")["updated_at"]
        harness.run_round(self.gh, self.model)
        self.assertGreater(self.gh.issue("a#1")["updated_at"], before)


class ModelRound(RoundTest):
    """The fake model charges the day's spend like ask_model, and can fail or be out."""

    def spend(self, r):
        return r.state["spend"][datetime.now().strftime("%Y-%m-%d")]

    def test_a_result_is_charged_its_cost(self):
        self.new_issue_that_triage_rejects()
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(self.spend(r), {"all": 0.02, "outside": 0.0})

    def test_a_failed_call_is_charged_the_cap_and_counted(self):
        self.new_issue_that_triage_rejects()
        self.model.errors["a#1"] = RuntimeError("claude -p gave no JSON: garbage")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(set(r.writes), {("state",)})
        self.assertEqual(self.spend(r)["all"], t.MODEL_CALL_USD)
        self.assertEqual(r.state["fails"]["a#1"]["count"], 1)
        self.assertEqual(r.state["outage_runs"], 0)

    def test_an_outage_is_not_charged_and_counts_the_run(self):
        self.new_issue_that_triage_rejects()
        self.model.errors["a#1"] = t.Outage("claude -p gave no JSON: overloaded")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(set(r.writes), {("state",)})
        self.assertEqual(self.spend(r)["all"], 0.0)
        self.assertEqual((r.state["fails"], r.state["outage_runs"]), ({}, 1))


class DryRound(RoundTest):
    ALLOWED = {".lock", "dry", "context", "repos", "triage.log"}

    def test_dry_run_writes_nothing(self):
        self.new_issue_that_triage_rejects()
        r = harness.run_round(self.gh, self.model, "--dry-run")
        self.assertEqual(r.code, 0)
        self.assertEqual(r.writes, [])
        self.assertEqual((r.ledger, r.state), ([], None))
        self.assertLessEqual(set(os.listdir(t.HOME)), self.ALLOWED)       # not only what the recorder saw
        self.assertFalse(os.path.exists(t.LEDGER) or os.path.exists(t.STATE))
        with open(os.path.join(t.HOME, "dry", "a-1.md")) as f:
            preview = f.read()
        self.assertTrue(preview.startswith(t.TRIAGE_MARK))
        self.assertIn("Next step=Reject", preview)
        self.assertEqual(self.gh.fields("a#1"), {})
        self.assertEqual(self.gh.issue("a#1")["comments"], [])
        self.assertIn("DRY RUN", r.report)


class ClosedRound(RoundTest):
    def test_closing_comment_ledger_then_next_step_done(self):
        self.gh.add_issue("a", 3, title="Old crash", body="It crashed.", state="CLOSED", reason="COMPLETED",
                          type="Task", fields={"Status": "Done", "Product": "P"})
        self.model.results["a#3"] = harness.closed_result(type="Task")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(r.writes, [
            ("state",),
            ("comment+", "a#3", "closed"),
            ("ledger", "a#3", "closed"),
            ("field", "a#3", "Next step", "Done"),
            ("state",),
            ("state",),
        ])
        self.assertTrue(self.gh.comment("a#3", t.CLOSED_MARK))


class RelationsRound(RoundTest):
    def test_link_section_patch_then_ledger(self):
        record = t.render_full({"trusted": True}, R(), [], ["seed"], [], "")
        self.gh.add_issue("a", 1, title="Parser drops comments", body="The parser drops comments.",
                          type="Task", fields={"Status": "Backlog", "Product": "P", "Estimate": 60,
                                               "Next step": "Brainstorm", "Priority": "P3 later"},
                          comments=[harness.comment(record)])
        self.gh.search["a"] = [2]
        self.model.results["a#1"] = harness.relations_result(harness.pick("a", 2, "the same parser"))
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(r.writes, [
            ("state",),
            ("state",),                                         # the pick's reason, before the link (#12)
            ("link", "a#1", "a#2"),
            ("comment~", "a#1", "triage"),
            ("ledger", "a#1", "relations"),
            ("state",),
            ("state",),
        ])
        section = self.gh.comment("a#1", t.TRIAGE_MARK).split("### Related issues\n\n")[1].split("\n\n")[0]
        self.assertEqual(section, f"- {t.ref('a#2')} (closed) Earlier parser work: the same parser")
        self.assertIn("a#1", r.state["relations_checked"])


class OnlyRound(RoundTest):
    def test_mode_that_does_not_fit_gives_a_notice_and_no_github_write(self):
        self.gh.add_issue("a", 1, title="Parser drops comments", body="The parser drops comments.")
        r = harness.run_round(self.gh, self.model, "--only", "a#1", "--mode", "closed")
        self.assertEqual(r.code, 0)
        self.assertIn("--only a#1: mode closed does not fit an open issue", r.report)
        self.assertEqual(r.writes, [("state",)])            # finish() saves state in every round that is not dry
        self.assertEqual(self.model.calls, [])


class Harness(RoundTest):
    """The fake fails loudly instead of answering what it does not know."""

    def test_unknown_call_stops_the_round(self):
        for cmd in (["gh", "api", "user"], ["gh", "api", "graphql", "-f", "query=query{viewer{login}}"],
                    ["gh", "api", "repos/o/a/issues/1/comments"],       # no -X and no fields: GET, but no --jq
                    ["gh", "api", "repos/o/a/labels", "-f", "per_page=100"],   # fields without -X: a POST
                    ["gh", "issue", "close", "1"], ["git", "push"],
                    ["git", "-C", os.path.join(t.MIRRORS, "a"), "status"]):
            with self.subTest(cmd=cmd), self.assertRaises(harness.UnknownCall):
                try:
                    self.gh.run(cmd)
                except Exception:          # the script's handlers must not be able to swallow it
                    pass

    def test_failures_look_like_run_failures(self):
        self.gh.fail("search", "HTTP 502: Bad Gateway")
        self.gh.fail("mutation:addRelatesTo", "GraphQL: something else went wrong")
        t.use_projects([t.Project("o", 1, {"a": {}})])
        self.addCleanup(harness.reset)
        with self.assertRaises(t.Outage) as e:
            self.gh.run(["gh", "api", "-X", "GET", "search/issues", "-f", "q=is:issue repo:o/a x",
                         "-f", "search_type=hybrid", "-f", "per_page=8"])
        self.assertEqual(str(e.exception), "gh api -X failed: HTTP 502: Bad Gateway")
        with self.assertRaises(RuntimeError) as e:
            self.gh.run(["gh", "api", "graphql", "-f", "query=mutation($a:ID!,$b:ID!){addRelatesTo("
                         "input:{issueId:$a,relatedIssueId:$b}){issue{id}}}", "-f", "a=x", "-f", "b=y"])
        self.assertNotIsInstance(e.exception, t.Outage)

    def test_item_edit_checks_its_ids(self):
        self.gh.add_issue("a", 5, fields={"Status": "Backlog"})
        item = self.gh.issue("a#5")["items"][self.gh.project_id]["id"]
        good = ["gh", "project", "item-edit", "--project-id", self.gh.project_id, "--id", item,
                "--field-id", self.gh.field_id("Status"), "--single-select-option-id",
                self.gh.option_id("Status", "Analyzed")]
        for i, bad in ((4, "PVT-nope"), (6, "PVTI-nope"), (8, "F-nope"), (10, "O-nope")):
            with self.subTest(arg=good[i - 1]), self.assertRaises(harness.UnknownCall):
                self.gh.run(good[:i] + [bad] + good[i + 1:])
        self.gh.run(good)
        self.assertEqual(self.gh.fields("a#5"), {"Status": "Analyzed"})

    def test_a_lock_left_by_an_earlier_round_is_not_a_silent_skip(self):
        import fcntl
        lock = open(os.path.join(t.HOME, ".lock"), "w")
        self.addCleanup(lock.close)
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with self.assertRaisesRegex(AssertionError, "lock"):
            harness.run_round(self.gh, self.model)


if __name__ == "__main__":
    unittest.main()
