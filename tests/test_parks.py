"""Triage's own questions park on the issue (bundle #70): a Reject and an idea from an outside author get a script-built
`## Decision` block as the last section of the triage record, then the flag, then Next step last, and the Status stays
in its phase; the N16A guards keep a settled question from being asked again, except the outside-idea re-asks of the
fifth round (69-R5, 69-R6, 69-R8, 69-R3, 66-R1, 66-R2).

Standard library only: python3 -m unittest discover -s tests
"""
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
REASON_11A = "the owner declined the Reject; the brainstorm analyses the issue"
FLAG_WAITING = re.compile(r"^\| Flag \| Waiting \(set by triage\) \| (.+) \|$", re.M)


def old_record(next_step, kept=(), block=None):
    """A triage record of the owner's account as an earlier round left it: its Decisions table with next_step, the kept
    decisions, and block (script-built questions) stamped EARLY as its last section."""
    row = (f"| Flag | Waiting (set by triage) | {t.FLAG_WHY} (asked about the title and body with digest "
           f"{fc.text_digest(TITLE, BODY)}) |") if block else ""
    body = t.render_full({"trusted": True}, R(next_step=next_step), [], ["seed"], [], "", flag_row=row)
    if kept:
        body = body.replace("\n\n### Label contradictions", "\n\n### Owner decisions kept\n\n" + "\n".join(kept) +
                            "\n\n### Label contradictions", 1)
    return body + ("\n\n" + fc.render_decision(block, EARLY) if block else "")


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
    """69-R5, 66-R1, 66-R2, KTD4: a Reject parks; the Status stays in its phase."""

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
    """N16A and 11A: a declined Reject is not proposed again while the title and body are unchanged; a model Reject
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
        self.assertIn(f"| Next step | **Brainstorm** | {REASON_11A} |", body)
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
        self.assertIn(f"| Next step | **Brainstorm** | {REASON_11A} |", self.record())
        self.assertEqual(fc.kept_lines(self.record()), [fc.decline_line(
            datetime.now().strftime("%d.%m.%Y"), url("a#1", answer), fc.text_digest(TITLE, BODY))])

    def test_a_hand_cleared_reject_counts_like_the_line(self):
        rec = self.answered_reject()
        self.gh.flag_by_hand("a#1", False)
        harness.run_round(self.gh, self.model, "--only", "a#1")
        self.assertIn(f"| Next step | **Brainstorm** | {REASON_11A} |", self.record())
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
        """5th 3A: filed with the owner's token from a forward, the Source line marks it; a sub-issue made from an
        approved idea carries the same line and goes on as today."""
        self.gh.add_issue("a", 5, title="Parser umbrella", body="Split by ideation.", type="Feature")
        self.issue(1, body=f"{BODY}\n\n{SOURCE}")
        self.issue(3, body=f"{BODY}\n\n{SOURCE}", parent="a#5")
        harness.run_round(self.gh, self.model.results.update({"a#1": R(), "a#3": R()}) or self.model)
        self.assertParked("a#1", "outside-idea", "Triage")
        self.assertNotParked("a#3", "Brainstorm")

    def test_every_outside_bug_needs_the_owner_s_approval(self):
        """6th 5A and 1B: the type no longer exempts a Bug, whoever filed it and however."""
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

    def test_an_approved_idea_may_still_go_to_the_11a_brainstorm(self):
        line = self.approved()
        self.gh.edit_comment("a#1", old_record("Triage", kept=[line, fc.decline_line(
            "03.12.2026", LINK, fc.text_digest(TITLE, BODY))], block=fc.reject_block()))
        self.model.results["a#1"] = R(type="Feature", next_step="Reject")
        harness.run_round(self.gh, self.model)
        self.assertIn(f"| Next step | **Brainstorm** | {REASON_11A} |", self.record())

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
        """5th 6A, fail closed: the outside author edits the body after the owner's answer, before triage reads it."""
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
        """5th 1A: a kept non-approval (10A) and a kept decline, but no approval: the outside-idea question again
        with a fresh stamp, for a model Reject and for a model step alike, never the 11A Brainstorm."""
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
                self.assertNotIn(REASON_11A, self.record())

    def test_an_own_comment_approves_nothing_and_the_question_cites_it(self):
        """5th 2A (like 9A): the owner's own comment after the question settles it without an approval; the re-triage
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
    """69-R3, KTD6 (12A): where the repository has no field Question the park is written without the flag, its record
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


if __name__ == "__main__":
    unittest.main()
