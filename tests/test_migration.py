"""The migration tool of bundle #70 (tools/migrate-status-model.py, U9): the boards move to the flag model in the order
of 69-R9 with a snapshot, a rename that keeps the option ids, a move of every item in an old option (runbook
step 4 (a)-(g)), a removal of the old options, a diff and a partial restore, each against the fake GitHub (69-R1,
69-R5, 69-R6, 69-R9).

Standard library only: python3 -m unittest discover -s tests
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

import harness

t, fc = harness.t, harness.fc
m = harness.load_migration()
R = harness.full_result

OLD_STATUS = ("Backlog", "Ready", "In progress", "Needs decision", "Reject proposed", "Done")
OLD_NEXT = ("Ideate", "Brainstorm", "Decide", "Debug", "Reject", "Done")
BRAINSTORM = t.BRAINSTORM_MARK + "\n## Brainstorm\n\nTwo ways to go."
DECISION = ("\n\n## Decision\n\n### Q1. Which parser?\nSettles: none\n"
            "- (a) The small one. **(recommended: less code)**\n- (b) The big one.")
FIELDS = {"Product": "P", "Estimate": 60, "Priority": "P3 later"}


def record(next_step="Brainstorm", note="", trusted=True):
    """A triage record of the owner's account as the old script left it: no Flag row, no question."""
    return t.render_full({"trusted": trusted}, R(next_step=next_step), [], ["seed"], [], note)


class MigrationTest(unittest.TestCase):
    def setUp(self):
        harness.fresh_data()
        self.addCleanup(harness.fresh_data)
        harness.reset()
        self.addCleanup(harness.reset)
        self.gh = harness.FakeGitHub()
        self.gh.add_project("o", 1, {"a": {"product": "P"}}, options={"Status": OLD_STATUS, "Next step": OLD_NEXT})
        self.sleeps = []
        for patch in (mock.patch.object(t, "run", self.gh.run), mock.patch.object(m, "sleep", self.sleeps.append),
                      mock.patch.object(t, "utc_now", self.gh.now)):
            patch.start()
            self.addCleanup(patch.stop)

    def issue(self, n, status, next_step, comments=(), **kw):
        fields = {**FIELDS, "Status": status, **({"Next step": next_step} if next_step else {})}
        return self.gh.add_issue("a", n, title=f"Issue {n}", body=f"Body of issue {n}.", type="Task", fields=fields,
                                 comments=[harness.comment(c) for c in comments], **kw)

    def board(self):
        """One item per rule of the runbook's step 4, plus items in renamed and kept options."""
        self.issue(1, "Needs decision", "Brainstorm",          # (a) answered by a skeleton-less relayed comment
                   [record(), BRAINSTORM + DECISION, t.RELAYED_MARK + "\nThe owner chose (a) on Telegram."])
        self.issue(2, "Reject proposed", "Reject", [record("Reject")])                      # (b)
        self.issue(3, "Needs decision", "Brainstorm", [record(note=m.OLD_OUTSIDE_IDEA_NOTE, trusted=False)],
                   author="stranger", association="NONE")                                  # (c)
        self.issue(4, "Needs decision", "Brainstorm", [record(), BRAINSTORM + DECISION])     # (d) with an Open block
        self.issue(5, "Needs decision", "Debug", [record("Debug")])                         # (d) without one
        self.issue(6, "Needs decision", None)                                               # (e) an umbrella
        self.issue(7, "Backlog", "Brainstorm", [record()], parent="a#6")
        self.issue(8, "Backlog", "Decide", [record("Brainstorm")])                          # (f)
        self.issue(9, "Backlog", "Reject", [record("Reject")])                              # (g)
        self.issue(10, "Ready", "Brainstorm", [record()])
        self.issue(11, "In progress", "Debug", [record("Debug")])
        self.issue(12, "Reject proposed", "Reject", [record("Reject")], state="CLOSED", reason="NOT_PLANNED")

    def cli(self, *args):
        config = os.path.join(harness.DATA, "config-under-test.json")
        with open(config, "w") as f:
            json.dump(self.gh.config(), f)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = m.main(["--config", config, *args])
        return code, out.getvalue()

    def ok(self, *args):
        code, out = self.cli(*args)
        self.assertEqual(code, 0, out)
        return out

    def migrate(self, *steps):
        for step in ("snapshot", "rename", "move", *steps):
            self.ok(step, "--apply")

    def status(self, n):
        return self.gh.fields(f"a#{n}").get("Status")

    def next_step(self, n):
        return self.gh.fields(f"a#{n}").get("Next step")

    def flag(self, n):
        return self.gh.issue(f"a#{n}")["flag"]

    def triage(self, n):
        return self.gh.comment(f"a#{n}", t.TRIAGE_MARK)

    def options(self, field):
        return dict(self.gh.projects[0]["options"][field])

    def files(self):
        return sorted(os.listdir(m.DIR)) if os.path.isdir(m.DIR) else []


class Foundation(MigrationTest):
    def test_the_tool_uses_the_harness_copies_and_test_paths(self):
        self.assertIs(m.t, t)
        self.assertIs(m.fc, fc)
        self.assertTrue(m.DIR.startswith(harness.DATA + os.sep), m.DIR)
        live = os.path.expanduser("~/.hermes")
        for name, value in vars(m).items():         # the temporary directory itself may lie under ~/.hermes
            with self.subTest(name=name):
                self.assertFalse(isinstance(value, str) and value.startswith(live)
                                 and not (value + os.sep).startswith(harness.DATA + os.sep), f"{name} points to ~/.hermes")


    def test_the_tool_runs_by_path_with_its_own_loader(self):
        tool = os.path.join(harness.ROOT, "tools", "migrate-status-model.py")
        r = subprocess.run([sys.executable, tool, "--help"], capture_output=True, text=True, timeout=60,
                           env={"PATH": os.environ.get("PATH", ""), "HOME": harness.DATA})
        self.assertEqual(r.returncode, 0, r.stderr)
        for command in ("snapshot", "rename", "move", "remove", "diff", "restore"):
            self.assertIn(command, r.stdout)


class Boards(MigrationTest):
    def test_every_page_of_a_board_is_read(self):
        for n in range(1, 101):
            self.issue(n, "Backlog", "Brainstorm")
        self.issue(101, "Needs decision", None)
        self.issue(102, "Backlog", "Brainstorm", parent="a#101")       # a#101 is an umbrella on the second page
        out = self.ok("snapshot", "--apply")
        self.assertIn("102 items", out)
        self.ok("rename", "--apply")
        code, out = self.cli("remove", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("a#101", out)

    def test_both_projects_move_and_come_back(self):
        second = self.gh.add_project("o", 2, {"b": {}}, options={"Status": OLD_STATUS, "Next step": OLD_NEXT})
        self.issue(2, "Reject proposed", "Reject", [record("Reject")])
        self.gh.add_issue("b", 5, title="Issue 5", body="Body of issue 5.", type="Task", project=second,
                          fields={**FIELDS, "Status": "Ready", "Next step": "Decide"},
                          comments=[harness.comment(record("Brainstorm"))])
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        self.ok("move", "--apply")
        self.assertEqual(self.gh.fields("b#5", second), {**FIELDS, "Status": "Analyzed", "Next step": "Triage"})
        self.assertEqual((self.status(2), self.flag(2)), ("Backlog", True))
        self.assertIn("Triage", second["options"]["Next step"])
        self.ok("restore", "--apply")
        self.assertEqual(self.gh.fields("b#5", second), {**FIELDS, "Status": "Ready", "Next step": "Decide"})
        self.assertEqual(list(second["options"]["Next step"]), list(OLD_NEXT))
        self.assertEqual((self.status(2), self.flag(2)), ("Reject proposed", False))


class Snapshot(MigrationTest):
    def test_the_snapshot_records_options_items_and_the_records_move_edits(self):
        self.board()
        self.gh.projects[0]["attrs"][self.gh.option_id("Status", "Ready")] = {"color": "GREEN", "description": "Done "
                                                                                                           "analysing"}
        self.ok("snapshot", "--apply")
        with open(os.path.join(m.DIR, "snapshot.json")) as f:
            snap = json.load(f)
        board = snap["projects"][0]
        self.assertIn({"id": self.gh.option_id("Status", "Ready"), "name": "Ready", "color": "GREEN",
                       "description": "Done analysing"}, board["fields"]["Status"]["options"])
        self.assertEqual([o["name"] for o in board["fields"]["Next step"]["options"]], list(OLD_NEXT))
        items = {i["key"]: i for i in board["items"]}
        self.assertEqual((items["a#2"]["status"]["name"], items["a#2"]["next"]["name"], items["a#2"]["flag"]),
                         ("Reject proposed", "Reject", False))
        self.assertEqual(items["a#2"]["issue"], "I-a-2")
        self.assertEqual(items["a#2"]["item"], "PVTI-a-2-1")
        self.assertEqual(sorted(snap["records"]), ["a#2", "a#3", "a#9"])
        self.assertEqual(snap["records"]["a#2"]["body"], self.triage(2))

    def test_a_second_snapshot_before_the_rename_replaces_the_first_and_one_after_it_is_refused(self):
        self.board()
        self.ok("snapshot", "--apply")
        self.gh.board_edit("a#5", "Next step", "Ideate")
        self.ok("snapshot", "--apply")
        with open(os.path.join(m.DIR, "snapshot.json")) as f:
            items = {i["key"]: i for i in json.load(f)["projects"][0]["items"]}
        self.assertEqual(items["a#5"]["next"]["name"], "Ideate")
        self.ok("rename", "--apply")
        code, out = self.cli("snapshot", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("refused", out)
        with open(os.path.join(m.DIR, "snapshot.json")) as f:
            self.assertEqual(json.load(f)["projects"][0]["fields"]["Status"]["options"][1]["name"], "Ready")


class Rename(MigrationTest):
    def test_rename_keeps_the_ids_and_the_items_keep_their_values(self):
        self.board()
        status, steps = self.options("Status"), self.options("Next step")
        self.gh.projects[0]["attrs"][status["Ready"]] = {"color": "GREEN", "description": "Analysed"}
        self.migrate()
        now = self.options("Status")
        self.assertEqual(now["Analyzed"], status["Ready"])
        self.assertEqual(now["Planned"], status["In progress"])
        self.assertEqual({k: v for k, v in now.items() if k not in ("Analyzed", "Planned")},
                         {k: v for k, v in status.items() if k not in ("Ready", "In progress")})
        self.assertEqual(list(now), ["Backlog", "Analyzed", "Planned", "Needs decision", "Reject proposed", "Done"])
        self.assertEqual(self.gh.projects[0]["attrs"][now["Analyzed"]], {"color": "GREEN", "description": "Analysed"})
        after = self.options("Next step")
        self.assertEqual({k: v for k, v in after.items() if k != "Triage"}, steps)
        self.assertIn("Triage", after)
        self.assertEqual((self.status(10), self.status(11)), ("Analyzed", "Planned"))
        self.assertEqual(self.next_step(5), "Debug")

    def test_rename_writes_one_update_per_field_and_a_second_run_nothing(self):
        self.board()
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        writes = [w for w in self.gh.writes if w[0] == "options"]
        self.assertEqual([w[1] for w in writes], ["Status", "Next step"])
        before = len(self.gh.writes)
        self.ok("rename", "--apply")
        self.assertEqual(self.gh.writes[before:], [])

    def test_rename_refuses_without_a_snapshot(self):
        self.board()
        code, out = self.cli("rename", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("snapshot", out)
        self.assertEqual(self.gh.writes, [])


class Move(MigrationTest):
    def test_move_sorts_one_item_per_rule(self):
        self.board()
        r2, r9 = self.triage(2), self.triage(9)
        self.migrate()
        # (a) answers recorded: Backlog, Next step kept, no flag
        self.assertEqual((self.status(1), self.next_step(1), self.flag(1)), ("Backlog", "Brainstorm", False))
        # (b) Reject proposed: Backlog, Next step Reject, the Reject question in the triage record, the flag
        self.assertEqual((self.status(2), self.next_step(2), self.flag(2)), ("Backlog", "Reject", True))
        self.assertEqual(fc.parse_decision(self.triage(2)), (fc.reject_block(), []))
        self.assertTrue(self.triage(2).startswith(r2[:r2.index("| Labels |")]))
        # (c) outside idea: Backlog, Next step Triage, the outside-idea question, the flag, today's note
        self.assertEqual((self.status(3), self.next_step(3), self.flag(3)), ("Backlog", "Triage", True))
        body = self.triage(3)
        self.assertEqual(fc.parse_decision(body), (fc.outside_idea_block(), []))
        self.assertIn(t.OUTSIDE_IDEA_NOTE, body)
        self.assertNotIn(m.OLD_OUTSIDE_IDEA_NOTE, body)
        self.assertIn(f"| Next step | **Triage** | {t.OUTSIDE_REASON} |", body)
        # (d) Open block in the newest step record: Backlog, Next step kept, the flag; without one: no flag
        self.assertEqual((self.status(4), self.next_step(4), self.flag(4)), ("Backlog", "Brainstorm", True))
        self.assertEqual((self.status(5), self.next_step(5), self.flag(5)), ("Backlog", "Debug", False))
        # (e) the umbrella is not moved; its sub-issue is untouched
        self.assertEqual((self.status(6), self.flag(6)), ("Needs decision", False))
        self.assertEqual((self.status(7), self.next_step(7)), ("Backlog", "Brainstorm"))
        # (f) Decide -> Triage, no record change
        self.assertEqual((self.status(8), self.next_step(8), self.flag(8)), ("Backlog", "Triage", False))
        # (g) every Reject carries the flag (69-R5): Next step Reject without a question in Backlog gets the question
        # and the flag, Status stays
        self.assertEqual((self.status(9), self.next_step(9), self.flag(9)), ("Backlog", "Reject", True))
        self.assertEqual(fc.parse_decision(self.triage(9)), (fc.reject_block(), []))
        self.assertTrue(self.triage(9).startswith(r9[:r9.index("| Labels |")]))
        # renamed and kept options and the closed item in an old option are left alone
        self.assertEqual((self.status(10), self.status(11), self.status(12)), ("Analyzed", "Planned", "Reject proposed"))
        for n in (1, 4, 5, 8):
            self.assertNotIn("## Decision\n<!--", self.triage(n))

    def test_each_item_gets_a_report_line_and_the_rest_is_listed_for_the_owner(self):
        self.board()
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        out = self.ok("move", "--apply")
        lines = {key: next((x for x in out.splitlines() if x.startswith((key + " ", key + ":"))), "") for key in
                 (f"a#{n}" for n in range(1, 13))}
        for key, rule in (("a#1", "(a)"), ("a#2", "(b)"), ("a#3", "(c)"), ("a#4", "(d)"), ("a#5", "(d)"),
                          ("a#6", "(e)"), ("a#8", "(f)"), ("a#9", "(g)")):
            self.assertIn(rule, lines[key], key)
        self.assertIn("listed", lines["a#5"])
        self.assertIn("listed", lines["a#6"])
        self.assertIn("listed", lines["a#12"])
        self.assertEqual(lines["a#7"], "")
        self.assertEqual(lines["a#10"], "")

    def test_the_write_order_of_a_park_is_record_flag_status_and_next_step_last(self):
        self.board()
        self.migrate()
        mine = [w for w in self.gh.writes if w[1:2] in (("a#2",), ("a#3",))]
        self.assertEqual(mine, [
            ("comment~", "a#2", "triage"), ("flag", "a#2", True), ("field", "a#2", "Status", "Backlog"),
            ("comment~", "a#3", "triage"), ("flag", "a#3", True), ("field", "a#3", "Status", "Backlog"),
            ("field", "a#3", "Next step", "Triage")])

    def test_one_mutation_a_second(self):
        self.board()
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        before, slept = len(self.gh.writes), len(self.sleeps)
        self.ok("move", "--apply")
        self.assertEqual(len(self.sleeps) - slept, len(self.gh.writes) - before)
        self.assertEqual(set(self.sleeps), {m.PACE_S})
        self.assertEqual(m.PACE_S, 1)

    def test_move_is_idempotent(self):
        self.board()
        self.migrate()
        before = len(self.gh.writes)
        out = self.ok("move", "--apply")
        self.assertEqual(self.gh.writes[before:], [])
        self.assertNotIn("->", out)

    def test_after_move_every_park_is_complete_and_open(self):
        self.board()
        self.migrate()
        run = SimpleNamespace(state={})
        for n, kind in ((2, "reject"), (3, "outside-idea"), (9, "reject")):
            issue = t.load_issue("a", n, lean=True)
            view = t.park_view(issue, run)
            self.assertEqual((view.kind, view.complete, view.settled.state, view.not_set), (kind, True, fc.OPEN, False))
            self.assertEqual(view.asked, fc.text_digest(issue["title"], issue["body"]))
        issue = t.load_issue("a", 4, lean=True)
        found = fc.newest_step_record(issue["comments"], "o")
        self.assertTrue(found["body"].startswith(t.BRAINSTORM_MARK))

    def test_the_new_script_leaves_the_parks_alone_and_settles_an_answer(self):
        self.issue(2, "Reject proposed", "Reject", [record("Reject")])
        self.issue(3, "Needs decision", "Brainstorm", [record(note=m.OLD_OUTSIDE_IDEA_NOTE, trusted=False)],
                   author="stranger", association="NONE")
        self.issue(9, "Backlog", "Reject", [record("Reject")])
        self.migrate()
        model = harness.FakeModel()
        r = harness.run_round(self.gh, model)
        self.assertEqual(r.code, 0, r.report)
        self.assertEqual([w for w in r.writes if w[0] not in ("state", "ledger")], [])
        self.assertEqual(model.calls, [])
        # the owner declines the Reject of a#2 over Telegram: the next round settles it from the migrated record
        rec = next(c for c in self.gh.issue("a#2")["comments"] if c["body"].startswith(t.TRIAGE_MARK))
        link = f"https://github.com/o/a/issues/2#issuecomment-{rec['id']}"
        stamp = fc.decision_stamp(rec["body"], {"createdAt": rec["created"]})
        self.gh.add_comment("a#2", fc.render_relayed({"record": link, "stamp": stamp, "answers": [
            dict(q=1, letter="b", title="Keep the issue (decline the Reject).", channel="Telegram", date="04.12.2026",
                 sender="4242", meaning="Keep it.")]}))
        r = harness.run_round(self.gh, model)
        self.assertEqual(r.code, 0, r.report)
        self.assertIn("- Reject declined on", self.triage(2))
        self.assertEqual((self.next_step(2), self.flag(2)), ("Triage", False))

    def test_a_failed_write_stops_the_move_and_a_second_run_finishes_it(self):
        self.board()
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        self.gh.fail("item-edit", "HTTP 422: something broke", times=1,
                     when=lambda cmd: cmd[6] == "PVTI-a-3-1" and cmd[8] == self.gh.field_id("Next step"))
        code, out = self.cli("move", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("something broke", out)
        self.assertEqual((self.status(3), self.next_step(3), self.flag(3)), ("Backlog", "Brainstorm", True))
        self.assertEqual(self.status(4), "Needs decision")          # stopped at the first failure
        body = self.triage(3)
        self.ok("move", "--apply")
        self.assertEqual((self.status(3), self.next_step(3), self.flag(3)), ("Backlog", "Triage", True))
        self.assertEqual(self.triage(3), body)                       # its question keeps its stamp
        self.assertEqual((self.status(4), self.flag(4)), ("Backlog", True))

    def test_a_move_stopped_between_record_and_flag_is_reported_and_finished_by_the_next_run(self):
        """An item already in Next step Reject reads as a complete park with an empty flag once its record holds the
        question: the stopped move says so loudly, diff fails until a second move has finished it, and the second
        move finishes it from its own record write instead of reading a hand-clear."""
        self.board()
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        self.gh.fail("mutation:setIssueFieldValue", "HTTP 422: something broke", times=1,
                     when=lambda cmd: "issue=I-a-2" in cmd)
        code, out = self.cli("move", "--apply")
        self.assertEqual(code, 1, out)
        self.assertIn("1 item unfinished (a#2): re-run move before resuming the cron", out)
        self.assertEqual((fc.parse_decision(self.triage(2))[0], self.flag(2), self.status(2)),
                         (fc.reject_block(), False, "Reject proposed"))
        code, out = self.cli("diff")
        self.assertEqual(code, 1, out)
        self.assertIn("a#2", out.splitlines()[-1])
        body = self.triage(2)
        out = self.ok("move", "--apply")
        self.assertEqual((self.triage(2), self.flag(2), self.status(2), self.next_step(2)),
                         (body, True, "Backlog", "Reject"))
        self.assertNotIn("listed", next(x for x in out.splitlines() if x.startswith("a#2")))
        self.ok("diff")

    def test_a_record_edited_while_move_reads_it_is_not_overwritten(self):
        self.issue(2, "Reject proposed", "Reject", [record("Reject")])
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        real = t.load_issue

        def load_issue(repo, number, lean=False):
            found = real(repo, number, lean)
            self.gh.edit_comment("a#2", self.triage(2) + "\n\nThe owner's edit.", index=0)
            return found
        before = len(self.gh.writes)
        with mock.patch.object(t, "load_issue", load_issue):
            code, out = self.cli("move", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("changed while it was read", out)
        self.assertEqual(self.gh.writes[before:], [])
        self.assertTrue(self.triage(2).endswith("The owner's edit."))

    def test_a_kept_non_approval_again_keeps_next_step_reject_without_the_flag(self):
        digest = fc.text_digest("Issue 9", "Body of issue 9.")
        kept = fc.not_approved_again_line("01.12.2026", digest)
        body = record("Reject").replace("\n\n### Label contradictions",
                                        f"\n\n{fc.KEPT_HEADING}\n\n{kept}\n\n### Label contradictions", 1)
        self.issue(9, "Backlog", "Reject", [body])
        self.migrate()
        self.assertEqual((self.next_step(9), self.flag(9), self.triage(9)), ("Reject", False, body))

    def test_an_item_that_fits_no_rule_is_listed_and_not_written(self):
        self.issue(2, "Reject proposed", "Reject", [record("Reject") + DECISION.replace("(b)", "(c)")])
        self.issue(13, "Reject proposed", "Reject")                     # no triage record to carry the question
        self.migrate()
        self.assertEqual((self.status(2), self.flag(2), self.status(13), self.flag(13)),
                         ("Reject proposed", False, "Reject proposed", False))

    def test_move_refuses_a_repository_without_the_flag_field(self):
        self.board()
        self.gh.issue_fields["a"] = []
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        before = len(self.gh.writes)
        code, out = self.cli("move", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("Question", out)
        self.assertEqual(self.gh.writes[before:], [])

    def test_move_refuses_while_triage_holds_a_pending_duplicate_flag(self):
        self.board()
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        with open(t.STATE, "w") as f:
            json.dump({"dup_pending": {"a#9": {"originals": ["a#7"]}}}, f)
        before = len(self.gh.writes)
        code, out = self.cli("move", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("dup_pending", out)
        self.assertEqual(self.gh.writes[before:], [])


class Remove(MigrationTest):
    def test_remove_refuses_while_an_item_holds_an_old_option(self):
        self.board()
        self.migrate()
        before = len(self.gh.writes)
        code, out = self.cli("remove", "--apply")
        self.assertEqual(code, 1)
        self.assertIn("a#6", out)
        self.assertIn("a#12", out)
        self.assertEqual(self.gh.writes[before:], [])
        self.assertIn("Needs decision", self.options("Status"))

    def test_remove_drops_the_old_options_and_keeps_every_other_id(self):
        self.board()
        self.migrate()
        self.gh.board_edit("a#6", "Status", "Backlog")          # the first round recomputed the umbrella
        self.gh.board_edit("a#12", "Status", "Done")            # the owner's choice for the closed one
        status, steps = self.options("Status"), self.options("Next step")
        self.ok("remove", "--apply")
        self.assertEqual(self.options("Status"), {k: v for k, v in status.items()
                                                  if k not in ("Needs decision", "Reject proposed")})
        self.assertEqual(self.options("Next step"), {k: v for k, v in steps.items() if k != "Decide"})
        self.assertEqual([w for w in self.gh.writes if w[0] == "options"][-2:],
                         [("options", "Status", ("Backlog", "Analyzed", "Planned", "Done")),
                          ("options", "Next step", ("Ideate", "Brainstorm", "Debug", "Reject", "Done", "Triage"))])
        self.assertEqual((self.status(10), self.next_step(8)), ("Analyzed", "Triage"))
        before = len(self.gh.writes)
        self.ok("remove", "--apply")
        self.assertEqual(self.gh.writes[before:], [])


class Diff(MigrationTest):
    def test_diff_shows_the_expected_changes_and_fails_on_a_lost_status(self):
        self.board()
        self.migrate()
        out = self.ok("diff")
        self.assertIn("| a#2 | Status | Reject proposed | Backlog | move |", out)
        self.assertIn("| a#8 | Next step | Decide | Triage | move |", out)
        self.assertNotIn("| a#10 |", out)
        self.gh.board_edit("a#5", "Next step", "Ideate")
        del self.gh.issues["a#11"]["items"][self.gh.project_id]["fields"]["Status"]
        code, out = self.cli("diff")
        self.assertEqual(code, 1)
        self.assertIn("| a#5 | Next step | Debug | Ideate | not by the migration |", out)
        self.assertIn("| a#11 | Status | In progress | none | lost |", out)

    def flag_events(self):
        return {x["key"]: x["flag_event"] for x in map(json.loads, open(os.path.join(m.DIR, m.MOVES))) if
                "flag_event" in x}

    def test_move_waits_for_its_flag_event_in_a_lagging_timeline(self):
        """ev3-cockpit#51 (04.12.2026): GitHub recorded the flag's timeline event a moment after the mutation, the
        move read the timeline at once and logged no event, and diff then called the move's own flag "changed after
        the move". The move now reads until the new event shows up."""
        self.board()
        self.gh.timeline_lag = 2
        self.migrate()
        events = self.flag_events()
        self.assertEqual(events["a#2"], self.gh.issue("a#2")["timeline"][-1]["id"])
        self.assertTrue(all(events.values()), events)
        self.assertIn("| a#2 | flag | False | True | move |", self.ok("diff"))

    def test_a_move_logged_without_its_flag_event_counts_while_that_set_is_the_flag_s_only_change(self):
        """A log written before the fix holds flag_event null: the flag is still the move's when the timeline holds one
        flag change, a set (the move's); any later change makes it someone else's."""
        self.board()
        self.migrate()
        path = os.path.join(m.DIR, m.MOVES)
        lines = [json.loads(x) for x in open(path)]
        with open(path, "w") as f:
            for x in lines:
                f.write(json.dumps(dict(x, flag_event=None) if "flag_event" in x else x) + "\n")
        self.assertIn("| a#2 | flag | False | True | move |", self.ok("diff"))
        self.gh.flag_by_hand("a#2", False)
        self.gh.flag_by_hand("a#2", True)
        self.assertIn("| a#2 | flag | False | True | changed after the move |", self.ok("diff"))
        out = self.ok("restore", "--apply")
        self.assertIs(self.flag(2), True)                    # the owner's flag now: listed, not cleared
        self.assertIs(self.flag(9), False)                   # a move's flag with no later change is put back
        self.assertNotIn("a#9: flag cleared or set again", out)


class Restore(MigrationTest):
    def snapshot_state(self):
        return ({k: (dict(i["items"][self.gh.project_id]["fields"]), i["flag"], [c["body"] for c in i["comments"]])
                 for k, i in self.gh.issues.items()}, {f: self.options(f) for f in ("Status", "Next step")})

    def test_restore_returns_the_board_to_the_snapshot(self):
        self.board()
        self.ok("snapshot", "--apply")
        before = self.snapshot_state()
        self.ok("rename", "--apply")
        self.ok("move", "--apply")
        self.ok("restore", "--apply")
        self.assertEqual(self.snapshot_state(), before)
        writes = len(self.gh.writes)
        self.ok("restore", "--apply")
        self.assertEqual(self.gh.writes[writes:], [])

    def test_a_finished_restore_lets_the_migration_start_again(self):
        self.board()
        self.migrate()
        self.ok("restore", "--apply")
        self.gh.board_edit("a#5", "Next step", "Ideate")
        out = self.ok("snapshot", "--apply")                        # a fresh reference for the second attempt
        self.assertNotIn("refused", out)
        self.migrate()
        self.assertEqual((self.status(2), self.next_step(8), self.flag(2)), ("Backlog", "Triage", True))
        self.ok("restore", "--apply")
        self.assertEqual((self.status(2), self.next_step(8), self.flag(2), self.next_step(5)),
                         ("Reject proposed", "Decide", False, "Ideate"))

    def test_restore_leaves_and_reports_what_changed_after_the_move(self):
        self.board()
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        self.ok("move", "--apply")
        self.gh.board_edit("a#8", "Next step", "Brainstorm")        # a re-triage after the resume
        self.gh.board_edit("a#4", "Status", "Analyzed")             # a step moved the phase
        self.gh.edit_comment("a#2", self.triage(2) + "\n\nedited", index=0)
        out = self.ok("restore", "--apply")
        self.assertEqual((self.next_step(8), self.status(4)), ("Brainstorm", "Ready"))
        self.assertTrue(self.triage(2).endswith("edited"))
        # an item is put back as a unit: one of its writes changed, so nothing of it is (its flag, Status included)
        self.assertEqual((self.status(2), self.next_step(2), self.flag(2)), ("Backlog", "Reject", True))
        self.assertIs(self.flag(4), True)
        self.assertEqual((self.status(3), self.next_step(3), self.flag(3)), ("Needs decision", "Brainstorm", False))
        for key in ("a#8", "a#4", "a#2"):
            self.assertIn(key, out)
        self.assertNotIn("Triage", self.options("Next step"))       # no item holds it any more

    def listed(self, out, key):
        return [x for x in out.splitlines() if x.startswith(key + ":") and "listed for the owner" in x]

    def test_restore_clears_a_flag_only_while_it_is_the_one_move_set(self):
        """The owner cleared the flag move set and set it again: the flag is his now, so the item is listed whole and
        keeps its flag, its Status and its record."""
        self.board()
        self.migrate()
        body = self.triage(2)
        self.gh.flag_by_hand("a#2", False)
        self.gh.flag_by_hand("a#2", True)
        out = self.ok("restore", "--apply")
        self.assertEqual((self.status(2), self.next_step(2), self.flag(2), self.triage(2)),
                         ("Backlog", "Reject", True, body))
        self.assertTrue(self.listed(out, "a#2"), out)
        self.assertNotIn("a#2: flag cleared", out)
        self.assertEqual((self.status(9), self.flag(9)), ("Backlog", False))      # the others are put back
        self.assertEqual((self.status(3), self.flag(3)), ("Needs decision", False))

    def test_restore_never_brings_back_a_reject_the_owner_settled(self):
        """The owner cleared the flag of a moved Reject (his decline), Next step became Brainstorm and the brainstorm
        parked with the flag: restore lists the item and leaves Status, flag and record as they are."""
        self.board()
        self.migrate()
        body = self.triage(2)
        self.gh.flag_by_hand("a#2", False)
        self.gh.board_edit("a#2", "Next step", "Brainstorm")
        self.gh.add_comment("a#2", BRAINSTORM + DECISION)
        self.gh.flag_by_hand("a#2", True)
        out = self.ok("restore", "--apply")
        self.assertEqual((self.status(2), self.next_step(2), self.flag(2), self.triage(2)),
                         ("Backlog", "Brainstorm", True, body))
        self.assertTrue(self.listed(out, "a#2"), out)
        self.assertFalse([x for x in out.splitlines() if x.startswith("a#2: ") and "->" in x], out)

    def test_a_stopped_restore_finishes_its_items_on_the_next_run(self):
        self.board()
        self.ok("snapshot", "--apply")
        before = self.snapshot_state()
        self.ok("rename", "--apply")
        self.ok("move", "--apply")
        self.gh.fail("mutation:deleteIssueFieldValue", "HTTP 422: something broke", times=1,
                     when=lambda cmd: "issue=I-a-2" in cmd)
        code, out = self.cli("restore", "--apply")
        self.assertEqual(code, 1, out)
        self.assertEqual((self.status(2), self.flag(2)), ("Reject proposed", True))      # stopped inside the item
        self.ok("restore", "--apply")
        self.assertEqual(self.snapshot_state(), before)

    def test_restore_keeps_triage_while_an_item_it_did_not_revert_holds_it(self):
        self.board()
        self.migrate()
        self.gh.board_edit("a#5", "Next step", "Triage")             # the owner's own choice after the move
        out = self.ok("restore", "--apply")
        self.assertIn("Triage", self.options("Next step"))
        self.assertEqual(self.next_step(5), "Triage")
        self.assertIn("a#5", out)

    def test_restore_after_remove_recreates_the_old_options_with_their_attributes(self):
        self.issue(2, "Reject proposed", "Reject", [record("Reject")])
        self.issue(8, "Backlog", "Decide", [record("Brainstorm")])
        self.gh.projects[0]["attrs"][self.gh.option_id("Status", "Reject proposed")] = {"color": "RED",
                                                                                        "description": "Proposed"}
        self.ok("snapshot", "--apply")
        self.migrate("remove")
        self.assertNotIn("Reject proposed", self.options("Status"))
        self.ok("restore", "--apply")
        status = self.options("Status")
        self.assertEqual(list(status), list(OLD_STATUS))
        self.assertEqual(self.gh.projects[0]["attrs"][status["Reject proposed"]], {"color": "RED",
                                                                                   "description": "Proposed"})
        self.assertEqual((self.status(2), self.next_step(2), self.next_step(8)), ("Reject proposed", "Reject", "Decide"))
        self.assertEqual(list(self.options("Next step")), list(OLD_NEXT))


class DryRun(MigrationTest):
    def test_a_dry_run_writes_nothing(self):
        self.board()
        for step in ("snapshot", "rename", "move", "remove", "diff", "restore"):
            with self.subTest(step=step):
                self.cli(step)
                self.assertEqual(self.gh.writes, [])
                self.assertEqual(self.files(), [])
        self.ok("snapshot", "--apply")
        self.ok("rename", "--apply")
        files, writes = self.files(), len(self.gh.writes)
        out = self.ok("move")
        self.assertIn("a#2", out)
        for step in ("move", "remove", "diff", "restore"):
            with self.subTest(step=step):
                self.cli(step)
                self.assertEqual(len(self.gh.writes), writes)
                self.assertEqual(self.files(), files)


if __name__ == "__main__":
    unittest.main()
