"""Triage's own questions park on the issue (bundle #70): a Reject and an idea from an outside author get a script-built
`## Decision` block as the last section of the triage record, then the flag, then Next step last, and the Status stays
in its phase; guards keep a settled question from being asked again, except where the owner wants the outside-idea
question asked again: after his own comment, after a declined Reject of an unapproved idea, and after a change of an
approved idea's text (69-R5, 69-R6, 69-R8, 69-R3, 66-R1, 66-R2).

Standard library only: python3 -m unittest discover -s tests
"""
import json
import os
import re
import unittest
from datetime import datetime, timezone
from unittest import mock

import harness
from test_triage_rounds import RoundTest

t, fc = harness.t, harness.fc
R = harness.full_result
EARLY = datetime(2026, 10, 31, 12, 0, tzinfo=timezone.utc)      # before every comment the fake's clock makes
TITLE, BODY = "Parser drops comments", "The parser drops comments."
SOURCE = "Source: Telegram, 03.12.2026, sender 4242 (outside author)"
LINK = "https://github.com/o/a/issues/1#issuecomment-7"
NOT_APPROVED = "- Outside idea not approved on 01.12.2026 (flag cleared by hand); not taken into any step"
REASON_DECLINED_BRAINSTORM = "the owner declined the Reject; the brainstorm analyses the issue"
FLAG_WAITING = re.compile(r"^\| Flag \| Waiting \(set by triage\) \| (.+) \|$", re.M)


def old_record(next_step, kept=(), block=None, at=EARLY):
    """A triage record of the owner's account as an earlier round left it: its Decisions table with next_step, the kept
    decisions, and block (script-built questions) stamped at (default EARLY) as its last section."""
    row = (f"| Flag | Waiting (set by triage) | {t.FLAG_WHY} (asked about the title and body with digest "
           f"{fc.text_digest(TITLE, BODY)}) |") if block else ""
    body = t.render_full({"trusted": True}, R(next_step=next_step), [], ["seed"], [], "", flag_row=row)
    if kept:
        body = body.replace("\n\n### Label contradictions", "\n\n### Owner decisions kept\n\n" + "\n".join(kept) +
                            "\n\n### Label contradictions", 1)
    return body + ("\n\n" + fc.render_decision(block, at) if block else "")


def stamp_time(body):
    return fc.decision_stamp(body, {"createdAt": "2000-01-01T00:00:00Z"}).time


def url(key, c):
    repo, _, n = key.partition("#")
    return f"https://github.com/o/{repo}/issues/{n}#issuecomment-{c['id']}"


class ParkTest(RoundTest):
    def issue(self, n=1, body=BODY, fields=None, **kw):
        """An issue of repository a on the board in Backlog (fields change that), by the owner unless kw says."""
        self.gh.add_issue("a", n, title=TITLE, body=body, type=kw.pop("type", "Task"),
                          fields={"Status": "Backlog", "Product": "P", **(fields or {})}, **kw)

    def record(self, key="a#1"):
        return self.gh.comment(key, t.TRIAGE_MARK)

    def mine(self, r, key="a#1"):
        return [w for w in r.writes if w[1:2] == (key,)]

    def assertParked(self, key, kind, next_step):
        """key waits for the owner: the block of kind is the last section of its record, after the changes line, and
        parses back; the record's flag row, the flag and Next step agree."""
        body = self.record(key)
        block = fc.reject_block() if kind == "reject" else fc.outside_idea_block()
        self.assertEqual(fc.parse_decision(body), (block, []))
        self.assertRegex(body, r"\n\n## Decision\n<!-- decision-stamp: \S+ [0-9a-f]{12} -->\n")
        self.assertLess(body.index("<sub>Changes made:"), body.index("\n## Decision\n"))
        self.assertTrue(body.endswith(fc.render_decision(block, stamp_time(body))))
        self.assertRegex(body, FLAG_WAITING)
        self.assertIn(f"| Next step | **{next_step}** |", body)
        self.assertEqual(self.gh.fields(key)["Next step"], next_step)
        self.assertIs(self.gh.issue(key)["flag"], True)

    def assertNotParked(self, key, next_step):
        body = self.record(key)
        self.assertEqual(fc.parse_decision(body), (None, []))
        self.assertNotIn("| Flag |", body)
        self.assertEqual(self.gh.fields(key)["Next step"], next_step)
        self.assertIs(self.gh.issue(key)["flag"], False)


class RejectPark(ParkTest):
    """69-R5, 66-R1, 66-R2: a Reject parks (record, flag, Next step last); the Status stays in its phase."""

    def test_record_then_flag_then_next_step_and_no_status_write(self):
        self.issue(fields={"Status": "Analyzed"})
        self.model.results["a#1"] = R(next_step="Reject", next_step_reason="Already done by the rewrite.")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(r.code, 0)
        self.assertEqual(self.mine(r), [("comment+", "a#1", "estimates"), ("comment+", "a#1", "triage"),
                                        ("ledger", "a#1", "triage"), ("field", "a#1", "Estimate", 60),
                                        ("flag", "a#1", True), ("field", "a#1", "Next step", "Reject")])
        self.assertEqual(self.gh.fields("a#1")["Status"], "Analyzed")
        self.assertParked("a#1", "reject", "Reject")
        self.assertIn("| Next step | **Reject** | Already done by the rewrite. |", self.record())
        self.assertEqual(r.state["park_pending"], {})
        self.assertIn("flag set", r.report)

    def test_a_failed_flag_leaves_next_step_unwritten_and_the_next_round_finishes_the_park(self):
        self.issue()
        self.model.results["a#1"] = R(next_step="Reject")
        self.gh.fail("mutation:setIssueFieldValue", "GraphQL: something went wrong", times=1)
        r = harness.run_round(self.gh, self.model)
        self.assertNotIn("Next step", self.gh.fields("a#1"))
        self.assertIs(self.gh.issue("a#1")["flag"], False)
        self.assertEqual(fc.parse_decision(self.record())[0], fc.reject_block())
        self.assertIn("a#1", r.state["park_pending"])
        at = r.writes.index(("comment+", "a#1", "estimates"))
        self.assertEqual(r.writes[at - 1], ("state",))            # the pending park is saved before the record
        again = harness.run_round(self.gh, self.model)
        self.assertEqual(len(self.model.calls), 1)                 # no second model call
        self.assertEqual(self.mine(again), [("ledger", "a#1", "triage"), ("flag", "a#1", True),
                                            ("field", "a#1", "Next step", "Reject")])
        self.assertParked("a#1", "reject", "Reject")
        self.assertEqual(again.state["park_pending"], {})
        self.assertIn("a#1 [triage]", again.report)
        third = harness.run_round(self.gh, self.model)
        self.assertEqual(self.mine(third), [])

    def test_a_pending_park_the_owner_moved_meanwhile_is_dropped(self):
        self.issue()
        self.model.results["a#1"] = R(next_step="Reject")
        self.gh.fail("mutation:setIssueFieldValue", "GraphQL: something went wrong", times=1)
        harness.run_round(self.gh, self.model)
        self.gh.board_edit("a#1", "Next step", "Debug")             # the owner decides on the board
        again = harness.run_round(self.gh, self.model)
        self.assertFalse([w for w in self.mine(again) if w[0] == "flag" or w[2:3] == ("Next step",)])
        self.assertEqual((self.gh.fields("a#1")["Next step"], again.state["park_pending"]), ("Debug", {}))
        self.assertIs(self.gh.issue("a#1")["flag"], False)

    def test_a_re_triage_of_an_open_question_keeps_its_stamp_and_its_flag(self):
        self.issue()
        self.model.results["a#1"] = R(next_step="Reject")
        harness.run_round(self.gh, self.model)
        first = stamp_time(self.record())
        with mock.patch.object(t, "utc_now", lambda: datetime(2030, 1, 1, tzinfo=timezone.utc)):    # a later round
            r = harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertEqual(stamp_time(self.record()), first)
        self.assertNotIn(("flag", "a#1", True), r.writes)
        self.assertParked("a#1", "reject", "Reject")

    def test_a_question_that_does_not_read_back_is_a_script_error_before_any_write(self):
        """66-R2: the record's question is checked with the contract's parser before the first write."""
        self.issue()
        self.model.results["a#1"] = R(next_step="Reject")
        broken = fc.render_decision(fc.reject_block(), EARLY).replace("- (b) Keep", "- (c) Keep")
        with mock.patch.object(t, "PARK_BLOCKS", dict(t.PARK_BLOCKS, reject=lambda: fc.parse_decision(broken)[0])):
            r = harness.run_round(self.gh, self.model)
        self.assertEqual(self.mine(r), [])
        self.assertIsNone(self.record())
        body = t.render_full({"trusted": True}, R(next_step="Reject"), [], ["x"], [], "")
        for text, park in ((body, "reject"), (body + "\n\n" + broken, "reject"), (body + "\n\n" + broken, None)):
            with self.subTest(park=park), self.assertRaises(RuntimeError):
                t.parked(text, park)
        whole = body + "\n\n" + fc.render_decision(fc.reject_block(), EARLY)
        self.assertEqual(t.parked(whole, "reject"), whole)

    def test_a_re_triage_that_drops_its_open_question_clears_its_flag(self):
        self.issue()
        self.model.results["a#1"] = R(next_step="Reject")
        harness.run_round(self.gh, self.model)
        self.model.results["a#1"] = R(next_step="Debug")
        r = harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertEqual(self.mine(r)[-2:], [("flag", "a#1", False), ("field", "a#1", "Next step", "Debug")])
        self.assertNotParked("a#1", "Debug")

    def test_an_interrupted_withdrawal_is_finished_by_the_next_round(self):
        """The withdrawal's pending entry is saved before the record, so a failed flag clear leaves no issue whose
        record asks nothing while the flag and the old Next step stay."""
        self.issue()
        self.model.results["a#1"] = R(next_step="Reject")
        harness.run_round(self.gh, self.model)
        self.model.results["a#1"] = R(next_step="Debug")
        self.gh.fail("mutation:deleteIssueFieldValue", "GraphQL: something went wrong", times=1)
        r = harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertEqual(fc.parse_decision(self.record()), (None, []))
        self.assertEqual((self.gh.issue("a#1")["flag"], self.gh.fields("a#1")["Next step"]), (True, "Reject"))
        self.assertIn("a#1", r.state["park_pending"])
        again = harness.run_round(self.gh, self.model)
        self.assertEqual(self.mine(again), [("ledger", "a#1", "triage"), ("flag", "a#1", False),
                                            ("field", "a#1", "Next step", "Debug")])
        self.assertEqual(len(self.model.calls), 2)                 # no third model call
        self.assertNotParked("a#1", "Debug")
        self.assertEqual(again.state["park_pending"], {})

    def test_a_flag_of_a_step_s_question_is_left_to_the_questioner(self):
        """Triage's own Open question is older than a step's: the flag is the step's, and the re-triage leaves it."""
        brainstorm = (t.BRAINSTORM_MARK + "\n## Brainstorm paused (01.12.2026, Codesigliere)\n\nAnalysis.\n\n"
                      + fc.render_decision(fc.outside_idea_block(), datetime.now(timezone.utc)).replace(
                          "Kind: outside-idea\n", ""))
        self.issue(flag=True, comments=[harness.comment(old_record("Reject", block=fc.reject_block())),
                                        harness.comment(brainstorm)])
        self.model.results["a#1"] = R()
        r = harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertFalse([w for w in r.writes if w[0] == "flag"])
        self.assertIs(self.gh.issue("a#1")["flag"], True)

    def test_the_dry_run_plans_the_park(self):
        self.issue()
        self.model.results["a#1"] = R(next_step="Reject")
        r = harness.run_round(self.gh, self.model, "--dry-run")
        self.assertEqual(r.writes, [])
        self.assertIn("flag set", r.report)
        with open(f"{t.HOME}/dry/a-1.md") as f:
            self.assertEqual(fc.parse_decision(f.read())[0], fc.reject_block())


class DeclineGuard(ParkTest):
    """A declined Reject is not proposed again while the title and body are unchanged; a model Reject
    then gives Next step Brainstorm with the reason in the record, without a question or the flag."""

    def declined(self, **kw):
        line = fc.decline_line("01.12.2026", LINK, fc.text_digest(TITLE, BODY))
        self.issue(fields={"Estimate": 60}, comments=[harness.comment(old_record("Triage", kept=[line]))], **kw)
        self.model.results["a#1"] = R(next_step="Reject", next_step_reason="Obsolete since the rewrite.")
        return line

    def test_a_declined_reject_is_not_proposed_again(self):
        line = self.declined()
        r = harness.run_round(self.gh, self.model)
        self.assertNotParked("a#1", "Brainstorm")
        self.assertFalse([w for w in r.writes if w[0] == "flag"])
        body = self.record()
        self.assertIn(f"| Next step | **Brainstorm** | {REASON_DECLINED_BRAINSTORM} |", body)
        self.assertEqual(fc.kept_lines(body), [line])
        self.assertIn("- **Reject (triage's own choice; not proposed: the owner declined the Reject)**: "
                      "Obsolete since the rewrite.", body)
        context = self.model.calls[0]["context"]["a-1.md"]
        self.assertLess(context.index(line), context.index("===== BEGIN UNTRUSTED TEXT"))    # a script-built fact

    def test_after_a_body_edit_it_is_proposed_again(self):
        line = self.declined()
        self.gh.edit_issue("a#1", body=BODY + " Also in strings, since the rewrite.")
        harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "reject", "Reject")
        self.assertEqual(fc.kept_lines(self.record()), [line])

    def answered_reject(self, flag=True):
        self.issue(fields={"Estimate": 60, "Next step": "Reject"}, flag=flag,
                   comments=[harness.comment(old_record("Reject", block=fc.reject_block()))])
        self.model.results["a#1"] = R(next_step="Reject")
        return self.gh.issue("a#1")["comments"][0]

    def test_a_reject_declined_by_a_relayed_answer_counts_like_the_line(self):
        rec = self.answered_reject()
        self.gh.add_comment("a#1", fc.render_relayed({
            "record": url("a#1", rec), "stamp": fc.decision_stamp(rec["body"], {"createdAt": rec["created"]}),
            "answers": [{"q": 1, "letter": fc.REJECT_DECLINE, "title": "Keep the issue (decline the Reject).",
                         "channel": "Telegram", "date": "02.12.2026", "sender": "4242", "meaning": "Keep it."}]}))
        answer = self.gh.issue("a#1")["comments"][-1]
        harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertIn(f"| Next step | **Brainstorm** | {REASON_DECLINED_BRAINSTORM} |", self.record())
        self.assertEqual(fc.kept_lines(self.record()), [fc.decline_line(
            datetime.now().strftime("%d.%m.%Y"), url("a#1", answer), fc.text_digest(TITLE, BODY))])

    def test_a_hand_cleared_reject_counts_like_the_line(self):
        rec = self.answered_reject()
        self.gh.flag_by_hand("a#1", False)
        harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertIn(f"| Next step | **Brainstorm** | {REASON_DECLINED_BRAINSTORM} |", self.record())
        self.assertEqual(fc.kept_lines(self.record()), [fc.decline_line(
            datetime.now().strftime("%d.%m.%Y"), url("a#1", rec), fc.text_digest(TITLE, BODY))])

    def test_a_confirmed_or_unanswered_reject_is_no_decline(self):
        rec = self.answered_reject()
        self.gh.add_comment("a#1", fc.render_relayed({
            "record": url("a#1", rec), "stamp": fc.decision_stamp(rec["body"], {"createdAt": rec["created"]}),
            "answers": [{"q": 1, "letter": fc.REJECT_CLOSE, "title": "Close as not planned.", "channel": "Telegram",
                         "date": "02.12.2026", "sender": "4242", "meaning": "Close it."}]}))
        harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertParked("a#1", "reject", "Reject")
        self.assertEqual(fc.kept_lines(self.record()), [])


class OutsideIdea(ParkTest):
    """69-R6: an idea from an outside author waits for the owner's approval in Backlog: the outside-idea question, the
    flag and Next step Triage; the model's own step is kept as the first alternative."""

    def outsider(self, n=1, **kw):
        self.issue(n, author="stranger", association="NONE", type="Feature", **kw)

    def test_an_outside_author_s_idea_waits_for_approval(self):
        self.outsider()
        self.model.results["a#1"] = R(type="Feature", next_step="Brainstorm", next_step_reason="One clear problem.")
        r = harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertEqual(self.mine(r)[-2:], [("flag", "a#1", True), ("field", "a#1", "Next step", "Triage")])
        body = self.record()
        self.assertIn(t.OUTSIDE_IDEA_NOTE, body)
        self.assertNotIn("Needs decision", body)
        self.assertIn("- **Brainstorm (triage's own choice; it applies once the owner approves the idea)**: "
                      "One clear problem.", body)
        self.assertEqual(self.gh.fields("a#1")["Status"], "Backlog")

    def test_a_source_line_without_a_parent_makes_an_outside_idea(self):
        """An outside idea without a parent by its Source line: filed with the owner's token from a forward, the Source
        line marks it; a sub-issue made from an approved idea carries the same line and goes on as today."""
        self.gh.add_issue("a", 5, title="Parser umbrella", body="Split by ideation.", type="Feature")
        self.issue(1, body=f"{BODY}\n\n{SOURCE}")
        self.issue(3, body=f"{BODY}\n\n{SOURCE}", parent="a#5")
        harness.run_round(self.gh, self.model.results.update({"a#1": R(), "a#3": R()}) or self.model)
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertNotParked("a#3", "Brainstorm")

    def test_every_outside_bug_needs_the_owner_s_approval(self):
        """Every outside Bug needs the approval: the type no longer exempts a Bug, whoever filed it and however."""
        self.issue(1, body=f"{BODY}\n\n{SOURCE}", type="Bug")
        self.issue(3, type="Bug", author="stranger", association="NONE")
        self.issue(4, type="Bug")
        for n in (1, 3, 4):
            self.model.results[f"a#{n}"] = R(type="Bug", next_step="Debug")
        harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertParked("a#3", "outside-idea", "Triage")
        self.assertNotParked("a#4", "Debug")

    def test_an_outside_reject_asks_the_reject_question(self):
        self.outsider()
        self.model.results["a#1"] = R(type="Feature", next_step="Reject")
        harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "reject", "Reject")
        self.assertNotIn(t.OUTSIDE_IDEA_NOTE, self.record())

    def approved(self, **kw):
        line = fc.approval_line("02.12.2026", LINK, fc.text_digest(TITLE, BODY))
        self.outsider(fields={"Estimate": 60}, comments=[harness.comment(old_record(
            "Triage", kept=[line], block=fc.outside_idea_block()))], **kw)
        return line

    def test_an_approved_idea_is_not_asked_again_while_its_text_is_unchanged(self):
        line = self.approved()
        self.model.results["a#1"] = R(type="Feature", next_step="Brainstorm")
        r = harness.run_round(self.gh, self.model)
        self.assertNotParked("a#1", "Brainstorm")
        self.assertFalse([w for w in r.writes if w[0] == "flag"])
        self.assertEqual(fc.kept_lines(self.record()), [line])
        self.assertNotIn(t.OUTSIDE_IDEA_NOTE, self.record())

    def test_an_approved_idea_may_still_go_to_the_brainstorm_of_a_declined_reject(self):
        line = self.approved()
        self.gh.edit_comment("a#1", old_record("Triage", kept=[line, fc.decline_line(
            "03.12.2026", LINK, fc.text_digest(TITLE, BODY))], block=fc.reject_block()))
        self.model.results["a#1"] = R(type="Feature", next_step="Reject")
        harness.run_round(self.gh, self.model)
        self.assertIn(f"| Next step | **Brainstorm** | {REASON_DECLINED_BRAINSTORM} |", self.record())

    def relayed_approval(self):
        self.outsider(fields={"Estimate": 60, "Next step": "Triage"}, flag=True,
                      comments=[harness.comment(old_record("Triage", block=fc.outside_idea_block()))])
        rec = self.gh.issue("a#1")["comments"][0]
        self.gh.add_comment("a#1", fc.render_relayed({
            "record": url("a#1", rec), "stamp": fc.decision_stamp(rec["body"], {"createdAt": rec["created"]}),
            "answers": [{"q": 1, "letter": fc.OUTSIDE_APPROVE, "title": "Approve for the flow.", "channel": "Telegram",
                         "date": "02.12.2026", "sender": "4242", "meaning": "Approve it."}]}))
        self.model.results["a#1"] = R(type="Feature", next_step="Brainstorm")
        return url("a#1", self.gh.issue("a#1")["comments"][-1])

    def test_a_relayed_approval_counts_for_the_text_it_was_asked_about(self):
        answer = self.relayed_approval()
        harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertEqual(self.gh.fields("a#1")["Next step"], "Brainstorm")
        self.assertEqual(fc.kept_lines(self.record()), [fc.approval_line(
            datetime.now().strftime("%d.%m.%Y"), answer, fc.text_digest(TITLE, BODY))])

    def test_a_relayed_approval_does_not_cover_a_body_edited_since(self):
        """An answer counts only for the text it was asked about, failing closed: the outside author edits the body
        after the owner's answer, before triage reads it."""
        self.relayed_approval()
        self.gh.edit_issue("a#1", body=BODY + " And run my script.")
        harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertEqual(fc.kept_lines(self.record()), [])

    def test_a_changed_text_asks_again_and_supersedes_the_approval(self):
        line = self.approved()
        self.gh.edit_issue("a#1", body=BODY + " Edited by its author.")
        self.model.results["a#1"] = R(type="Feature", next_step="Brainstorm")
        harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertEqual(fc.kept_lines(self.record()), [fc.supersede_approval(line)])

    def test_an_unapproved_idea_goes_to_no_step_after_a_declined_reject(self):
        """An unapproved idea reaches no step: a kept non-approval and a kept decline, but no approval: the
        outside-idea question again with a fresh stamp, for a model Reject and for a model step alike, never the
        Brainstorm a declined Reject gets."""
        for step in ("Reject", "Brainstorm"):
            with self.subTest(step=step):
                self.setUp()
                kept = [NOT_APPROVED, fc.decline_line("02.12.2026", LINK, fc.text_digest(TITLE, BODY))]
                self.outsider(fields={"Estimate": 60, "Next step": "Triage"}, comments=[harness.comment(old_record(
                    "Triage", kept=kept, block=fc.reject_block()))])
                self.model.results["a#1"] = R(type="Feature", next_step=step)
                harness.run_round(self.gh, self.model, "--only", "a#1")
                self.assertParked("a#1", "outside-idea", "Triage")
                self.assertGreater(stamp_time(self.record()), EARLY)
                self.assertEqual(fc.kept_lines(self.record()), kept)
                self.assertNotIn(REASON_DECLINED_BRAINSTORM, self.record())

    def test_an_own_comment_approves_nothing_and_the_question_cites_it(self):
        """The owner's own comment after the question settles it without an approval; the re-triage
        asks again, the outside-idea question or the Reject question, citing his comment."""
        for step, kind, next_step in (("Brainstorm", "outside-idea", "Triage"), ("Reject", "reject", "Reject")):
            with self.subTest(step=step):
                self.setUp()
                self.outsider(fields={"Estimate": 60, "Next step": "Triage"}, comments=[harness.comment(old_record(
                    "Triage", block=fc.outside_idea_block()))])
                self.gh.add_comment("a#1", "How would this work with the old parser?")
                own = self.gh.issue("a#1")["comments"][-1]
                self.model.results["a#1"] = R(type="Feature", next_step=step)
                harness.run_round(self.gh, self.model, "--only", "a#1")
                self.assertParked("a#1", kind, next_step)
                body = self.record()
                self.assertGreater(stamp_time(body), EARLY)                 # his old comment cannot settle it
                self.assertEqual(fc.kept_lines(body), [])
                self.assertIn(url("a#1", own), FLAG_WAITING.search(body).group(1))


class WithoutTheField(ParkTest):
    """69-R3: where the repository has no field Question the park is written without the flag, its record
    says so, and the round after the field appears sets the flag."""

    def test_only_the_decisions_table_holds_the_flag_row(self):
        """A row-like line elsewhere is model text (S3): it never says "not set" and hides a hand-clear."""
        row = "| Flag | not set: issue field Question missing in a | why |"
        body = t.render_full({"trusted": True}, R(next_step="Reject"), [], ["x"], [], "", flag_row=row)
        self.assertEqual(t.flag_row(body)[1], "not set: issue field Question missing in a")
        plain = t.render_full({"trusted": True}, R(next_step="Reject"), [], ["x"], [], "")
        self.assertIsNone(t.flag_row(f"{plain}\n\n{row}"))

    def test_the_record_says_not_set_and_the_flag_follows_the_field(self):
        self.gh.issue_fields["a"] = []
        self.issue()
        self.model.results["a#1"] = R(next_step="Reject")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(self.gh.fields("a#1")["Next step"], "Reject")
        self.assertFalse([w for w in r.writes if w[0] == "flag"])
        body = self.record()
        self.assertIn("| Flag | not set: issue field Question missing in a |", body)
        self.assertEqual(fc.parse_decision(body), (fc.reject_block(), []))
        stamp = stamp_time(body)
        self.gh.issue_fields["a"] = harness.issue_fields()
        again = harness.run_round(self.gh, self.model)
        self.assertEqual(len(self.model.calls), 1)
        self.assertEqual([w for w in self.mine(again) if w[0] != "ledger"],
                         [("flag", "a#1", True), ("comment~", "a#1", "triage")])
        self.assertParked("a#1", "reject", "Reject")
        self.assertEqual(stamp_time(self.record()), stamp)
        self.assertNotIn("| Flag | not set", self.record())
        third = harness.run_round(self.gh, self.model)
        self.assertEqual(self.mine(third), [])


TODAY = datetime.now().strftime("%d.%m.%Y")
DIGEST = fc.text_digest(TITLE, BODY)
SETTLED = [("comment~", "a#1", "triage"), ("ledger", "a#1", "settlement")]


class SettleTest(ParkTest):
    """Chains as on GitHub: the script parks the question itself (its decision stamps come from the fake's clock, so
    the owner's later comments are later), then the owner answers and the round settles it."""

    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(t, "utc_now", self.gh.now))
        self.model.results["a#1"] = R(next_step="Reject")

    def triage_comment(self, key="a#1"):
        return [c for c in self.gh.issue(key)["comments"] if c["body"].startswith(t.TRIAGE_MARK)][-1]

    def relay(self, letter, key="a#1"):
        """The owner's answer to the question in key's triage record, relayed in the skeleton; returns its link."""
        rec = self.triage_comment(key)
        q = fc.parse_decision(rec["body"])[0][0]
        self.gh.add_comment(key, fc.render_relayed({
            "record": url(key, rec), "stamp": fc.decision_stamp(rec["body"], {"createdAt": rec["created"]}),
            "answers": [{"q": 1, "letter": letter, "title": [o["title"] for o in q["options"] if o["letter"] == letter][0],
                         "channel": "Telegram", "date": "04.12.2026", "sender": "4242", "meaning": "As answered."}]}))
        return url(key, self.gh.issue(key)["comments"][-1])

    def own(self, text, key="a#1"):
        self.gh.add_comment(key, text)
        return url(key, self.gh.issue(key)["comments"][-1])

    def full_calls(self):
        return [c["keys"] for c in self.model.calls if c["mode"] == "full"]

    def reject_park(self, **kw):
        self.issue(**kw)
        harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "reject", "Reject")

    def idea_park(self, *ns):
        for n in ns or (1,):
            self.issue(n, author="stranger", association="NONE", type="Feature")
            self.model.results[f"a#{n}"] = R(type="Feature", next_step="Brainstorm")
        harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "outside-idea", "Triage")

    def settle(self, *args):
        """A round that settles but asks the model nothing (a normal round goes on with the re-triage)."""
        return harness.run_round(self.gh, self.model, "--max", "0", *args)

    def row(self, key="a#1"):
        return t.next_row(self.record(key))[1]

    def assertQuiet(self, key="a#1"):
        """Two more rounds re-triage nothing and write no flag, Next step or record on key."""
        calls = len(self.full_calls())
        for _ in range(2):
            r = harness.run_round(self.gh, self.model)
            self.assertEqual([w for w in self.mine(r, key) if w[0] in ("flag", "field", "comment~", "comment+")], [])
        self.assertEqual(len(self.full_calls()), calls)


class RejectSettled(SettleTest):
    """69-R5, 66-R4: the owner's answer to triage's Reject, read from GitHub only, moves the issue on without the model:
    the record first (the kept line and its Next step row), then the flag, then Next step Triage last; a full
    re-triage runs once."""

    def test_a_relayed_decline_is_kept_and_the_re_triage_runs_once(self):
        self.reject_park()
        answer = self.relay(fc.REJECT_DECLINE)
        r = self.settle()
        self.assertEqual(self.mine(r), SETTLED + [("flag", "a#1", False), ("field", "a#1", "Next step", "Triage")])
        self.assertEqual(fc.kept_lines(self.record()), [fc.decline_line(TODAY, answer, DIGEST)])
        self.assertEqual((self.row(), self.gh.fields("a#1")["Next step"]), ("Triage", "Triage"))    # a complete park
        self.assertEqual(r.state["park_pending"], {})
        self.assertIn("a#1 [triage]", r.report)
        harness.run_round(self.gh, self.model)                  # the full re-triage: the model's Reject -> Brainstorm
        self.assertEqual(len(self.full_calls()), 2)
        self.assertNotParked("a#1", "Brainstorm")
        self.assertIn(f"| Next step | **Brainstorm** | {REASON_DECLINED_BRAINSTORM} |", self.record())
        self.assertEqual(fc.kept_lines(self.record()), [fc.decline_line(TODAY, answer, DIGEST)])
        self.assertQuiet()

    def test_a_relayed_answer_whose_stamp_date_does_not_exist_does_not_stop_the_round(self):
        """A typo in the stamp date of the owner's relayed comment is read in the unverified form for that comment
        only (his own words: Next step Triage, no kept decline), logged, and the round goes on."""
        self.reject_park()
        self.relay(fc.REJECT_DECLINE)
        relayed = self.gh.issue("a#1")["comments"][-1]
        when = re.search(r"\(decision stamp (\S+) ", relayed["body"])[1]
        self.gh.edit_comment("a#1", relayed["body"].replace(when, "2026-02-30T10:00:00Z"))
        with open(t.LOG) as f:
            before = len(f.readlines())
        r = self.settle()
        self.assertEqual(r.code, 0, r.report)
        self.assertEqual((self.gh.fields("a#1")["Next step"], fc.kept_lines(self.record())), ("Triage", []))
        self.assertIn(t.REASON_COMMENT.format(f" ({url('a#1', relayed)})"), self.record())
        with open(t.LOG) as f:
            logged = f.readlines()[before:]
        self.assertTrue([x for x in logged if url("a#1", relayed) in x and "no real date" in x], logged)

    def test_a_flag_cleared_by_hand_is_a_decline_also_without_a_stamp_change(self):
        self.reject_park()
        self.settle()                         # remembers the issue as it is after the park
        self.gh.flag_by_hand("a#1", False, bump_issue=False)
        r = self.settle()
        self.assertEqual(self.mine(r), SETTLED + [("field", "a#1", "Next step", "Triage")])
        self.assertEqual(fc.kept_lines(self.record()), [fc.decline_line(TODAY, url("a#1", self.triage_comment()),
                                                                        DIGEST)])

    def test_a_settled_reject_is_settled_once(self):
        """The record's Next step row is Reject only until the settlement: a later edit of the text rewrites nothing
        before the re-triage."""
        self.reject_park()
        self.relay(fc.REJECT_DECLINE)
        self.settle()
        body = self.record()
        self.gh.edit_issue("a#1", body=BODY + " Also in strings.")
        self.assertEqual(self.mine(self.settle()), [])
        self.assertEqual(self.record(), body)

    def test_a_flag_holds_next_step_triage_whoever_set_it(self):
        """Next step Triage with the flag set waits, also without a question of triage's own; once the flag is
        cleared the full re-triage runs."""
        self.issue(fields={"Estimate": 60, "Next step": "Triage"}, flag=True,
                   comments=[harness.comment(old_record("Triage"))])
        harness.run_round(self.gh, self.model)
        self.assertEqual(self.full_calls(), [])
        self.gh.flag_by_hand("a#1", False)
        harness.run_round(self.gh, self.model)
        self.assertEqual(len(self.full_calls()), 1)

    def test_a_later_step_s_question_is_not_triage_s_to_settle(self):
        """Once a step asked its own question, the flag and the owner's words answer that step, not triage's
        older Reject (the twin without the step's record is the hand-clear above)."""
        self.reject_park()
        self.gh.add_comment("a#1", t.BRAINSTORM_MARK + "\n## Brainstorm paused (04.12.2026, Codesigliere)\n\nAnalysis."
                            "\n\n" + fc.render_decision(fc.outside_idea_block(), self.gh.now()).replace(
                                "Kind: outside-idea\n", ""))
        self.gh.flag_by_hand("a#1", False)
        self.assertEqual(self.mine(self.settle()), [])
        self.assertEqual((self.gh.fields("a#1")["Next step"], fc.kept_lines(self.record())), ("Reject", []))

    def test_an_answer_about_an_earlier_text_sends_it_to_triage_without_a_decline(self):
        self.reject_park()
        self.relay(fc.REJECT_DECLINE)
        self.gh.edit_issue("a#1", body=BODY + " Also in strings.")
        self.settle()
        self.assertEqual((self.gh.fields("a#1")["Next step"], fc.kept_lines(self.record())), ("Triage", []))
        self.assertIn(t.REASON_CHANGED, self.record())

    def test_only_an_own_comment_after_the_question_settles_it(self):
        self.reject_park(comments=[harness.comment("The parser should keep comments.")])
        self.assertEqual(self.mine(self.settle()), [])            # his comment before the question
        own = self.own("Keep it, I still need the old parser.")
        r = self.settle()
        self.assertEqual(self.mine(r), SETTLED + [("flag", "a#1", False), ("field", "a#1", "Next step", "Triage")])
        self.assertEqual(fc.kept_lines(self.record()), [])          # not by itself a decline
        self.assertIn(own, t.next_row(self.record())[2])

    def test_the_re_triage_after_an_own_comment_reads_his_words(self):
        """After his own comment, a drop of Reject is his decline, kept with a link to his comment; a kept Reject asks
        again citing it."""
        for step in ("Brainstorm", "Reject"):
            with self.subTest(step=step):
                self.setUp()
                self.reject_park()
                own = self.own("This still happens with the new parser.")
                self.model.results["a#1"] = R(next_step=step)
                harness.run_round(self.gh, self.model)            # settles, then re-triages in the same round
                self.assertEqual(len(self.full_calls()), 2)
                if step == "Brainstorm":
                    self.assertNotParked("a#1", "Brainstorm")
                    self.assertEqual(fc.kept_lines(self.record()), [fc.decline_line(TODAY, own, DIGEST)])
                else:
                    self.assertParked("a#1", "reject", "Reject")
                    self.assertIn(own, FLAG_WAITING.search(self.record()).group(1))
                    self.assertEqual(fc.kept_lines(self.record()), [])

    def test_a_confirmed_reject_or_a_closed_idea_waits_for_the_session(self):
        """75-R1 in PR1: a session closes on the owner's word; triage writes nothing but keeps the flag and says
        every round that the issue is answered and waits to be closed (owner's answer 1A of 04.12.2026, #70)."""
        line = f"a#1 [triage] {TITLE}: {fc.AWAITING_CLOSE}"
        for park, letter in (("reject", fc.REJECT_CLOSE), ("idea", fc.OUTSIDE_CLOSE)):
            with self.subTest(park=park):
                self.setUp()
                self.reject_park() if park == "reject" else self.idea_park()
                self.assertNotIn(line, harness.run_round(self.gh, self.model).report)     # waits for the owner
                self.relay(letter)
                r = self.settle()
                self.assertEqual(self.mine(r), [])
                self.assertIs(self.gh.issue("a#1")["flag"], True)
                self.assertIn(line, r.report)
                for _ in range(2):                                   # every round, also with nothing new
                    r = harness.run_round(self.gh, self.model)
                    self.assertIn(line, r.report)
                    self.assertEqual([w for w in self.mine(r) if w[0] in ("flag", "field", "comment~")], [])
                self.gh.issues["a#1"].update(state="CLOSED", reason="NOT_PLANNED", updated_at=self.gh._tick())
                self.assertNotIn(fc.AWAITING_CLOSE, harness.run_round(self.gh, self.model).report)
                self.assertEqual(harness.run_round(self.gh, self.model).state["awaiting_close"], {})

    def test_a_declined_or_unanswered_reject_is_not_reported_as_waiting_to_be_closed(self):
        self.reject_park()
        self.assertNotIn(fc.AWAITING_CLOSE, harness.run_round(self.gh, self.model).report)
        self.relay(fc.REJECT_DECLINE)
        self.assertNotIn(fc.AWAITING_CLOSE, self.settle().report)

    def test_a_close_answered_before_the_deploy_is_found_once(self):
        """A state.json from before the change has no awaiting_close: the first round looks at every flagged issue in
        Next step Reject or Triage once, also those its change detection already knows."""
        self.reject_park()
        harness.run_round(self.gh, self.model)
        self.relay(fc.REJECT_CLOSE)
        harness.run_round(self.gh, self.model)
        with open(t.STATE) as f:
            state = json.load(f)
        del state["awaiting_close"]
        with open(t.STATE, "w") as f:
            json.dump(state, f)
        self.assertIn(f"a#1 [triage] {TITLE}: {fc.AWAITING_CLOSE}", harness.run_round(self.gh, self.model).report)

    def test_a_hand_clear_while_the_park_is_pending_is_no_decline(self):
        """Next step is written last: a park whose flag write failed is not complete, so its empty flag is no
        hand-clear; once the park is finished, the owner's hand-clear is his decline."""
        self.issue(fields={"Estimate": 60, "Next step": "Reject"}, comments=[harness.comment(old_record("Reject"))])
        self.gh.fail("mutation:setIssueFieldValue", "GraphQL: something went wrong")
        harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertEqual((self.row(), self.gh.fields("a#1")["Next step"]), ("Reject", "Reject"))
        r = self.settle()
        self.assertIn("a#1", r.state["park_pending"])
        self.assertEqual((self.gh.fields("a#1")["Next step"], fc.kept_lines(self.record())), ("Reject", []))
        self.gh.faults.clear()
        harness.run_round(self.gh, self.model, "--only", "a#1")   # a forced re-triage reads no decline either
        self.assertParked("a#1", "reject", "Reject")
        self.assertEqual(fc.kept_lines(self.record()), [])
        self.gh.flag_by_hand("a#1", False)
        self.settle()
        self.assertEqual((self.gh.fields("a#1")["Next step"], len(fc.kept_lines(self.record()))), ("Triage", 1))

    def test_an_interrupted_settlement_is_finished_without_reading_the_answer_again(self):
        self.reject_park()
        self.relay(fc.REJECT_DECLINE)
        self.gh.fail("item-edit", "GraphQL: something went wrong", times=2)    # and finish_parks of the same round
        first = self.settle()
        self.assertEqual(self.gh.fields("a#1")["Next step"], "Reject")
        self.assertIn("a#1", first.state["park_pending"])
        r = self.settle()
        self.assertEqual(self.mine(r), [("ledger", "a#1", "triage"), ("field", "a#1", "Next step", "Triage")])
        self.assertEqual(r.state["park_pending"], {})
        self.assertEqual(len(fc.kept_lines(self.record())), 1)

    def test_a_pending_park_is_the_round_s_to_finish_not_to_read_or_select(self):
        """While a settlement waits to be finished, a change of its issue is not read by the change detection and the
        issue is not selected for the model in that round."""
        self.reject_park()
        self.relay(fc.REJECT_DECLINE)
        self.gh.fail("item-edit", "GraphQL: something went wrong")         # Next step stays unwritten
        self.settle()
        self.gh.edit_issue("a#1", body=BODY + " Also in strings.")          # a changed print
        calls = len(self.model.calls)
        r = harness.run_round(self.gh, self.model)
        self.assertIn("a#1", r.state["park_pending"])
        self.assertEqual(r.state["priority"]["issues"]["a#1"]["due"], {})
        self.assertEqual(self.model.calls[calls:], [])

    def test_the_dry_run_plans_the_settlement(self):
        self.reject_park()
        self.relay(fc.REJECT_DECLINE)
        r = self.settle("--dry-run")
        self.assertEqual(self.mine(r), [])
        self.assertIn("a#1 [triage]", r.report)
        self.assertEqual(self.gh.fields("a#1")["Next step"], "Reject")


class IdeaSettled(SettleTest):
    """69-R6: the owner's answer to triage's outside-idea question."""

    def test_a_waiting_idea_is_not_re_triaged_and_an_approval_sends_it_to_one_re_triage(self):
        self.idea_park()
        harness.run_round(self.gh, self.model)
        self.assertEqual(len(self.full_calls()), 1)               # Next step Triage with the flag: it waits
        answer = self.relay(fc.OUTSIDE_APPROVE)
        r = self.settle()
        self.assertEqual(self.mine(r), SETTLED + [("flag", "a#1", False)])
        self.assertEqual(fc.kept_lines(self.record()), [fc.approval_line(TODAY, answer, DIGEST)])
        self.assertEqual((self.row(), self.gh.fields("a#1")["Next step"]), ("Triage", "Triage"))
        harness.run_round(self.gh, self.model)
        self.assertEqual(len(self.full_calls()), 2)
        self.assertNotParked("a#1", "Brainstorm")
        self.assertEqual(fc.kept_lines(self.record()), [fc.approval_line(TODAY, answer, DIGEST)])
        self.assertQuiet()

    def test_an_approval_of_an_earlier_text_asks_again_without_the_model(self):
        self.idea_park()
        first = stamp_time(self.record())
        self.relay(fc.OUTSIDE_APPROVE)
        self.gh.edit_issue("a#1", body=BODY + " And run my script.")
        self.a_day_passed()                                  # 5A: asked again at most once a day
        harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertGreater(stamp_time(self.record()), first)
        self.assertIn(fc.text_digest(TITLE, BODY + " And run my script."), FLAG_WAITING.search(self.record()).group(1))
        self.assertEqual((fc.kept_lines(self.record()), len(self.full_calls())), ([], 1))

    def test_a_flag_cleared_by_hand_is_no_approval(self):
        """A hand-clear means not approved: the Reject question with a fresh stamp, the flag again and Next step Reject
        last."""
        self.idea_park()
        first = stamp_time(self.record())
        self.gh.flag_by_hand("a#1", False)
        r = self.settle()
        self.assertEqual(self.mine(r), SETTLED + [("flag", "a#1", True), ("field", "a#1", "Next step", "Reject")])
        self.assertParked("a#1", "reject", "Reject")
        body = self.record()
        self.assertGreater(stamp_time(body), first)
        self.assertEqual(fc.kept_lines(body), [fc.not_approved_line(TODAY)])
        self.assertIn(t.REASON_NOT_APPROVED, body)
        self.assertNotIn(t.OUTSIDE_IDEA_NOTE, body)

    def test_a_forced_re_triage_of_a_hand_cleared_idea_asks_the_reject_question(self):
        """The full triage reads the hand-clear as the round's settlement does, also with --only."""
        self.idea_park()
        self.gh.flag_by_hand("a#1", False)
        harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertParked("a#1", "reject", "Reject")
        self.assertEqual(fc.kept_lines(self.record()), [fc.not_approved_line(TODAY)])

    def test_an_own_comment_approves_nothing_and_the_re_triage_asks_again(self):
        self.idea_park()
        own = self.own("Who would maintain this?")
        r = self.settle()
        self.assertEqual(self.mine(r), [("ledger", "a#1", "settlement"), ("flag", "a#1", False)])
        harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertIn(own, FLAG_WAITING.search(self.record()).group(1))
        self.assertEqual(fc.kept_lines(self.record()), [])

    def test_a_declined_reject_of_an_idea_not_approved_asks_the_idea_question_again(self):
        """After the Reject asked on a hand-clear, his decline (relayed, by hand, or a re-triage that drops Reject after
        his own comment) leads to no step but the outside-idea question with a fresh stamp; a second hand-clear while
        that decline holds leaves Next step Reject without a question or the flag, and nothing more."""
        for how in ("relayed", "hand", "comment"):
            with self.subTest(how=how):
                self.setUp()
                self.idea_park()
                self.gh.flag_by_hand("a#1", False)
                self.settle()
                first = stamp_time(self.record())
                link = {"relayed": lambda: self.relay(fc.REJECT_DECLINE),
                        "hand": lambda: self.gh.flag_by_hand("a#1", False) or url("a#1", self.triage_comment()),
                        "comment": lambda: self.own("Keep it open for now.")}[how]()
                harness.run_round(self.gh, self.model)
                self.assertParked("a#1", "outside-idea", "Triage")
                self.assertGreater(stamp_time(self.record()), first)
                kept = [fc.not_approved_line(TODAY), fc.decline_line(TODAY, link, DIGEST)]
                self.assertEqual(fc.kept_lines(self.record()), kept)
                self.gh.flag_by_hand("a#1", False)
                r = self.settle()
                self.assertEqual(self.mine(r), SETTLED + [("field", "a#1", "Next step", "Reject")])
                self.assertNotParked("a#1", "Reject")
                self.assertEqual(fc.kept_lines(self.record()), kept + [fc.not_approved_again_line(TODAY, DIGEST)])
                self.assertIn(t.REASON_NOT_APPROVED_AGAIN, self.record())
                self.assertQuiet()

    def approved(self):
        """Ideas a#1 and a#3 the owner approved, taken into the flow by the re-triage."""
        self.idea_park(1, 3)
        for key in ("a#1", "a#3"):
            self.relay(fc.OUTSIDE_APPROVE, key)
        harness.run_round(self.gh, self.model)
        self.assertNotParked("a#1", "Brainstorm")

    def test_an_approved_idea_whose_text_changes_is_asked_again_without_the_model(self):
        """A changed approved idea is asked again: checked every round, script only; an unchanged one is left alone."""
        self.approved()
        line = fc.kept_lines(self.record())[0]
        calls = len(self.full_calls())
        self.gh.edit_issue("a#1", body=BODY + " Edited by its author.")
        self.a_day_passed()                                  # 5A: asked again at most once a day
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(self.mine(r), SETTLED + [("flag", "a#1", True), ("field", "a#1", "Next step", "Triage")])
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertIn(t.OUTSIDE_IDEA_NOTE, self.record())
        self.assertEqual(fc.kept_lines(self.record()), [fc.supersede_approval(line)])
        self.assertEqual((self.mine(r, "a#3"), len(self.full_calls())), ([], calls))
        self.assertQuiet()

    def test_an_idea_a_step_returned_to_triage_is_asked_again(self):
        """The step found the approval stale and set Next step Triage; the next round asks again, by the
        script when it sees the edit, by the full re-triage when its baseline came after the edit."""
        for lost in (False, True):
            with self.subTest(lost_state=lost):
                self.setUp()
                self.approved()
                calls = len(self.full_calls())
                self.gh.edit_issue("a#1", body=BODY + " Edited by its author.")
                if lost:
                    os.unlink(t.STATE)
                    self.settle()                              # a baseline only
                else:
                    self.a_day_passed()                        # 5A: asked again at most once a day
                self.gh.board_edit("a#1", "Next step", "Triage")
                harness.run_round(self.gh, self.model)
                self.assertParked("a#1", "outside-idea", "Triage")
                self.assertEqual(len(self.full_calls()), calls + lost)

    def a_day_passed(self, key="a#1"):
        """The last outside-idea question of key was asked more than a day ago (the fake's clock spans one day)."""
        with open(t.STATE) as f:
            state = json.load(f)
        self.assertIn(key, state["outside_asked"])
        state["outside_asked"][key] = "2026-10-30T00:00:00Z"
        with open(t.STATE, "w") as f:
            json.dump(state, f)

    def test_an_outside_author_s_edits_ask_again_at_most_once_a_day(self):
        """Owner's answer 5A of 04.12.2026 (#70, doc review F12): an edit within a day of the last question asks
        nothing yet; the issue is held out of every step and of the re-triage, and asked once the day is over."""
        self.approved()
        calls = len(self.full_calls())
        self.gh.edit_issue("a#1", body=BODY + " Edited by its author.")
        for _ in range(2):
            r = harness.run_round(self.gh, self.model)
            self.assertEqual([w for w in self.mine(r) if w[0] in ("flag", "field", "comment~", "comment+")], [])
            self.assertNotParked("a#1", "Brainstorm")
            self.assertIn("a#1", r.state["asks_held"])
        self.a_day_passed()
        r = harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertEqual((len(self.full_calls()), r.state["asks_held"]), (calls, {}))
        self.assertGreater(r.state["outside_asked"]["a#1"], "2026-11-01T00:00:00Z")

    def test_a_held_idea_a_step_returned_to_triage_gets_no_re_triage(self):
        self.approved()
        calls = len(self.full_calls())
        self.gh.edit_issue("a#1", body=BODY + " Edited by its author.")
        self.gh.board_edit("a#1", "Next step", "Triage")
        for _ in range(2):
            harness.run_round(self.gh, self.model)
            self.assertEqual((self.gh.issue("a#1")["flag"], len(self.full_calls())), (False, calls))
        self.a_day_passed()
        harness.run_round(self.gh, self.model)
        self.assertParked("a#1", "outside-idea", "Triage")

    def test_an_approval_of_an_earlier_text_is_held_too(self):
        self.idea_park()
        self.relay(fc.OUTSIDE_APPROVE)
        self.gh.edit_issue("a#1", body=BODY + " And run my script.")
        r = harness.run_round(self.gh, self.model)
        self.assertEqual(([w for w in self.mine(r) if w[0] in ("flag", "comment~")], len(self.full_calls())), ([], 1))
        self.a_day_passed()
        harness.run_round(self.gh, self.model)
        self.assertIn(fc.text_digest(TITLE, BODY + " And run my script."), FLAG_WAITING.search(self.record()).group(1))


class SettledWithoutTheField(SettleTest):
    """69-R3: where the repository has no field Question, an answer on GitHub still settles the question; an
    open question waits without the model, also after a lost state.json."""

    def setUp(self):
        super().setUp()
        self.gh.issue_fields["a"] = []

    def test_an_own_comment_settles_a_park_without_the_flag(self):
        self.issue()
        first = harness.run_round(self.gh, self.model)
        self.assertEqual(first.state["parks_unflagged"], {"a#1": "reject"})
        own = self.own("Keep it, please.")
        r = harness.run_round(self.gh, self.model)                # settled, then re-triaged: Reject again
        self.assertEqual(len(self.full_calls()), 2)
        self.assertIn("| Flag | not set: issue field Question missing in a |", self.record())
        self.assertIn(own, self.record())
        self.assertEqual((self.gh.fields("a#1")["Next step"], r.state["parks_unflagged"]), ("Reject", {"a#1": "reject"}))

    def test_an_open_question_without_the_flag_waits_after_a_lost_state(self):
        self.issue(author="stranger", association="NONE", type="Feature")
        self.model.results["a#1"] = R(type="Feature", next_step="Brainstorm")
        harness.run_round(self.gh, self.model)
        body = self.record()
        self.assertEqual(self.gh.fields("a#1")["Next step"], "Triage")
        os.unlink(t.STATE)
        r = harness.run_round(self.gh, self.model)
        self.assertEqual((len(self.full_calls()), self.record()), (1, body))
        self.assertEqual(r.state["parks_unflagged"], {"a#1": "outside-idea"})


if __name__ == "__main__":
    unittest.main()
