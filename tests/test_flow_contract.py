"""Tests of the shared park contract (flow_contract.py): the `## Decision` grammar and its decision stamp, the
script-built questions, the relayed skeleton, the newest step record, settlement, the take check before a step starts,
the flag writers, and how the triage script loads the module.

Comments have the shape load_issue reads (GraphQL), plus the fields the contract needs: url and lastEditedAt.

Standard library only: python3 -m unittest discover -s tests
"""
import ast
import copy
import itertools
import os
import re
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import harness

fc = harness.fc
t = harness.t
OWNER = "o"
T0 = datetime(2026, 12, 4, 10, 0, tzinfo=timezone.utc)
BRAINSTORM = t.BRAINSTORM_MARK
TRIAGE = t.TRIAGE_MARK
LINK = "https://github.com/o/a/issues/7#issuecomment-5"
_ids = itertools.count(100)


def at(minutes, seconds=0):
    return T0 + timedelta(minutes=minutes, seconds=seconds)


def iso(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def comment(body, created, author=OWNER, association="OWNER", edited=None):
    return {"author": {"login": author}, "authorAssociation": association, "createdAt": iso(created),
            "lastEditedAt": iso(edited) if edited else None, "updatedAt": iso(edited or created), "body": body,
            "url": f"https://github.com/o/a/issues/7#issuecomment-{next(_ids)}"}


VALID = """## Decision

### Q1. How should the daily summary show waiting issues?
Settles: 111-R3
- (a) Counts only: one line and the re-ask button. **(recommended: stays one line at any volume)**
- (b) Counts plus up to five issue numbers.
- (c) Every waiting issue by number.

### Q2. When is the summary sent?
Settles: 111-R3, 111-R4
- (a) With the first round after 08:00 Prague.
- (b) At noon.
- (c) Only on request. **(recommended: the owner asks when he wants it)**"""

PARSED = [
    {"number": 1, "title": "How should the daily summary show waiting issues?", "settles": "111-R3", "kind": None,
     "options": [{"letter": "a", "title": "Counts only: one line and the re-ask button.",
                  "reason": "stays one line at any volume"},
                 {"letter": "b", "title": "Counts plus up to five issue numbers.", "reason": None},
                 {"letter": "c", "title": "Every waiting issue by number.", "reason": None}]},
    {"number": 2, "title": "When is the summary sent?", "settles": "111-R3, 111-R4", "kind": None,
     "options": [{"letter": "a", "title": "With the first round after 08:00 Prague.", "reason": None},
                 {"letter": "b", "title": "At noon.", "reason": None},
                 {"letter": "c", "title": "Only on request.", "reason": "the owner asks when he wants it"}]},
]


def broken(**lines):
    """VALID with lines replaced (line_7="..."), deleted (None) or followed by more ("a\\nb")."""
    out = VALID.split("\n")
    for key, text in sorted(lines.items(), key=lambda kv: -int(kv[0][5:])):
        n = int(key[5:]) - 1
        out[n:n + 1] = [] if text is None else text.split("\n")
    return "\n".join(out)


def record(questions, when, mark=BRAINSTORM, old=None, edited=None, author=OWNER, association="OWNER"):
    """A step record of the owner's account whose block was rendered at when."""
    body = (f"{mark}\n## Step paused (04.12.2026, Codesigliere)\n\nThe analysis so far.\n\n"
            + fc.render_decision(questions, when, old))
    return comment(body, when, author, association, edited)


def triage_record(when, block=None, created=None):
    """A triage record with a script-built block as its last section, written (or rewritten in place) at when."""
    body = (f"{TRIAGE}\n## Triage (04.12.2026, automatic, haiku high)\n\n### Summary\n\nWhat the issue asks for.\n\n"
            f"<sub>Changes made: Next step Reject</sub>\n\n" + fc.render_decision(block or fc.reject_block(), when))
    return comment(body, created or when, edited=when if created else None)


def rewrite(c, questions, when, old=None):
    """The same comment, edited in place at when with a new block (as triage rewrites its record)."""
    body = c["body"][:c["body"].index("## Decision")] + fc.render_decision(questions, when, old)
    return dict(c, body=body, lastEditedAt=iso(when), updatedAt=iso(when))


def answer(q, letter, title="An option.", meaning="As recommended."):
    return {"q": q, "letter": letter, "title": title, "channel": "Telegram", "date": "04.12.2026", "sender": "4242",
            "meaning": meaning}


def relayed(rec, letters, when, stamp=None, author=OWNER, association="OWNER", link=None):
    """The relayed series of the owner's account answering rec's decision (its current stamp unless given)."""
    stamp = stamp or fc.decision_stamp(rec["body"], rec)
    questions = fc.parse_decision(rec["body"])[0]
    titles = {(q["number"], o["letter"]): o["title"] for q in questions for o in q["options"]}
    body = fc.render_relayed({"record": link or rec["url"], "stamp": stamp,
                              "answers": [answer(q, x, titles.get((q, x), "An option.")) for q, x in letters.items()]})
    return comment(body, when, author, association)


def settle(comments, flag=True, park_complete=True):
    """The whole chain a caller runs: newest step record, its decision, the answers after it, settlement."""
    rec = fc.newest_step_record(comments, OWNER)
    answers, own = fc.answers_after(rec, comments, OWNER)
    return fc.settlement(fc.parse_decision(rec["body"]), answers, own, flag, park_complete)


class Grammar(unittest.TestCase):
    def test_a_valid_block_parses(self):
        self.assertEqual(fc.parse_decision(f"{BRAINSTORM}\n## Brainstorm paused\n\nAnalysis.\n\n{VALID}"),
                         (PARSED, []))
        self.assertEqual(fc.recommended_letter(PARSED[0]), "a")
        self.assertEqual(fc.recommended_letter(PARSED[1]), "c")

    def test_each_rule_names_its_line(self):
        cases = {
            "number gap": (broken(line_9="### Q3. When is the summary sent?"), 9),
            "letter gap": (broken(line_7="- (d) Every waiting issue by number."), 7),
            "fewer than two options": (broken(line_11=None, line_12=None,
                                              line_13="- (a) Only on request. **(recommended: on demand)**"), 9),
            "no recommended option": (broken(line_5="- (a) Counts only: one line and the re-ask button."), 3),
            "several recommended options": (broken(line_6="- (b) Counts plus five numbers. **(recommended: more)**"),
                                            6),
            "empty text": (broken(line_3="### Q1."), 3),
            "no Settles line": (broken(line_4=None), 3),
            "unknown Kind": (broken(line_4="Settles: 111-R3\nKind: maybe"), 5),
            "not part of the decision grammar": (broken(line_7="* (c) Every waiting issue by number."), 7),
            "before the options": (broken(line_7="- (c) Every waiting issue by number.\nSettles: 111-R9"), 8),
            "decision stamp": (broken(line_1="## Decision\n<!-- decision-stamp: yesterday -->"), 2),
            "no questions": ("## Decision\n", 1),
        }
        empty_texts = {"an option": (broken(line_6="- (b)"), 6), "a reason": (broken(
            line_5="- (a) Counts only: one line and the re-ask button. **(recommended: )**"), 5),
            "Settles": (broken(line_4="Settles:"), 4)}
        cases.update({f"empty text ({k})": v for k, v in empty_texts.items()})
        cases["text before the first question"] = (broken(line_2="Answer in your own words."), 2)
        for rule, (body, line) in cases.items():
            with self.subTest(rule=rule):
                questions, errors = fc.parse_decision(body)
                self.assertIsNotNone(questions)
                self.assertEqual(len(errors), 1, errors)
                self.assertTrue(errors[0].startswith(f"line {line}: "), errors)
                self.assertIn(rule.split(" (")[0].replace("text before the first question",
                                                          "not part of the decision grammar"), errors[0])

    def test_no_heading_no_decision(self):
        for body in ("", None, f"{BRAINSTORM}\n## Decided\n\nWe take (a).", "## Decisions\n\n### Q1. x",
                     "### Decision\n\n### Q1. x", "text ## Decision"):
            with self.subTest(body=body):
                self.assertEqual(fc.parse_decision(body), (None, []))

    def test_neutralised_model_text_never_forms_a_decision(self):
        """Model output is neutralised before it is posted: it cannot start a line with the heading."""
        self.assertEqual(fc.parse_decision(t.neutralise(VALID)), (None, []))
        rec = f"{TRIAGE}\n## Triage (04.12.2026, automatic, haiku high)\n\n### Summary\n\n{t.neutralise(VALID)}"
        self.assertEqual(fc.parse_decision(rec), (None, []))

    def test_the_last_heading_counts_up_to_the_next_section(self):
        body = f"{broken(line_9='### Q3. x')}\n\n## Brainstorm resumed\n\nMore.\n\n{VALID}\n\n## Decided\n\nWe take (a)."
        self.assertEqual(fc.parse_decision(body), (PARSED, []))
        self.assertEqual(fc.parse_decision(VALID.replace("\n", "\r\n")), (PARSED, []))


class Stamps(unittest.TestCase):
    def test_script_built_questions_survive_a_round_trip(self):
        for kind, block, first, second in (("reject", fc.reject_block(), "not planned", "decline"),
                                           ("outside-idea", fc.outside_idea_block(), "approve", "not planned")):
            with self.subTest(kind=kind):
                text = fc.render_decision(block, T0)
                self.assertEqual(fc.parse_decision(text), (block, []))
                (q,) = block
                self.assertEqual((q["kind"], q["settles"], fc.recommended_letter(q)), (kind, "none", "a"))
                self.assertEqual([o["letter"] for o in q["options"]], ["a", "b"])
                self.assertIn(first, q["options"][0]["title"].lower())
                self.assertIn(second, q["options"][1]["title"].lower())
                self.assertIn(f"\nKind: {kind}\n", text)
                self.assertEqual(fc.reject_block() if kind == "reject" else fc.outside_idea_block(), block)

    def test_the_stamp_sits_under_the_heading(self):
        text = fc.render_decision(PARSED, at(0, 30) + timedelta(microseconds=7))
        fp = fc.decision_fingerprint(PARSED)
        self.assertRegex(fp, r"^[0-9a-f]{12}$")
        self.assertEqual(text.split("\n")[:2], ["## Decision", f"<!-- decision-stamp: 2026-12-04T10:00:30Z {fp} -->"])
        self.assertEqual(fc.parse_decision(text), (PARSED, []))
        self.assertEqual(fc.decision_stamp(text, comment(text, at(5))), fc.Stamp(at(0, 30), fp))
        self.assertEqual(fc.stamp_text(fc.Stamp(at(0, 30), fp)), f"2026-12-04T10:00:30Z {fp}")

    def test_an_old_stamp_is_kept_only_for_the_same_questions(self):
        old = fc.Stamp(at(0), fc.decision_fingerprint(PARSED))
        kept = fc.render_decision(PARSED, at(30), old)
        self.assertEqual(fc.decision_stamp(kept, comment(kept, at(30))), old)
        changed = copy.deepcopy(PARSED)
        changed[1]["options"][1]["title"] = "At noon, Prague time."
        fresh = fc.render_decision(changed, at(30), old)
        self.assertEqual(fc.decision_stamp(fresh, comment(fresh, at(30))).time, at(30))

    def test_fingerprints_follow_the_choice_not_the_layout(self):
        base, q1 = fc.decision_fingerprint(PARSED), fc.question_fingerprint(PARSED[0])
        self.assertRegex(q1, r"^[0-9a-f]{12}$")
        self.assertNotEqual(q1, fc.question_fingerprint(PARSED[1]))

        def variant(change):
            questions = copy.deepcopy(PARSED)
            change(questions)
            return fc.decision_fingerprint(questions), fc.question_fingerprint(questions[0])
        same = {"spacing": lambda q: q[0].update(title=" How  should the daily\tsummary show waiting issues? "),
                "reason": lambda q: q[0]["options"][0].update(reason="short"),
                "settles": lambda q: q[0].update(settles="none")}
        different = {"question": lambda q: q[0].update(title="How should the summary look?"),
                     "option title": lambda q: q[0]["options"][1].update(title="Counts plus ten numbers."),
                     "letters": lambda q: q[0]["options"].pop(),
                     # ⭐ and 👍 follow the recommended letter: moving it must supersede the message on screen
                     "recommended letter": lambda q: (q[0]["options"][0].update(reason=None),
                                                      q[0]["options"][1].update(reason="more detail"))}
        for name, change in same.items():
            with self.subTest(same=name):
                self.assertEqual(variant(change), (base, q1))
        for name, change in different.items():
            with self.subTest(different=name):
                decision, question = variant(change)
                self.assertNotEqual(decision, base)
                self.assertNotEqual(question, q1)

    def test_an_unstamped_block_dates_from_the_last_edit(self):
        body = f"{BRAINSTORM}\n\n{VALID}"
        fp = fc.decision_fingerprint(PARSED)
        self.assertEqual(fc.decision_stamp(body, comment(body, at(0), edited=at(7))), fc.Stamp(at(7), fp))
        self.assertEqual(fc.decision_stamp(body, comment(body, at(0))), fc.Stamp(at(0), fp))
        self.assertIsNone(fc.decision_stamp(BRAINSTORM, comment(BRAINSTORM, at(0))))

    def test_a_stamp_whose_date_does_not_exist_counts_as_none(self):
        """A typo in a hand-built block (day 30 of February) is read as no stamp, never as an error that stops the
        round: the block dates from the comment's last edit, and unreadable_time names it for the log."""
        text = f"{BRAINSTORM}\n\n" + fc.render_decision(PARSED, at(0))
        fp = fc.decision_fingerprint(PARSED)
        self.assertFalse(fc.unreadable_time(text))
        for bad in ("2026-02-30T10:00:00Z", "2026-13-04T10:00:00Z", "2026-12-04T25:00:00Z"):
            with self.subTest(bad=bad):
                body = text.replace(iso(at(0)), bad)
                self.assertEqual(fc.decision_stamp(body, comment(body, at(0), edited=at(7))), fc.Stamp(at(7), fp))
                self.assertEqual(fc.parse_decision(body), (PARSED, []))
                self.assertTrue(fc.unreadable_time(body))

    def test_a_stamp_of_other_questions_counts_as_none(self):
        text = fc.render_decision(PARSED, at(0)).replace("- (b) At noon.", "- (b) At one.")    # edited by hand
        stamp = fc.decision_stamp(text, comment(text, at(0), edited=at(9)))
        self.assertEqual(stamp, fc.Stamp(at(9), fc.decision_fingerprint(fc.parse_decision(text)[0])))

    def test_render_refuses_what_would_not_parse(self):
        one = copy.deepcopy(PARSED[:1])
        del one[0]["options"][1:]
        two_lines = copy.deepcopy(PARSED)
        two_lines[0]["title"] = "How should\n### Q2. it look?"
        for name, questions in (("one option", one), ("a line break", two_lines), ("nothing", [])):
            with self.subTest(name=name), self.assertRaises(ValueError):
                fc.render_decision(questions, T0)
        with self.assertRaises(ValueError):
            fc.render_decision(PARSED, datetime(2026, 12, 4, 10, 0))            # no time zone


class Relayed(unittest.TestCase):
    SERIES = {"record": "https://github.com/o/a/issues/7#issuecomment-11", "stamp": fc.Stamp(T0, "0123456789ab"),
              "answers": [answer(1, "a", "Counts only: one line · and (the) re-ask: button.",
                                 "Yes · keep it short: (a) is fine."), answer(2, "c", "Only on request.", "Evenings.")]}

    def test_the_skeleton_reads_back(self):
        body = fc.render_relayed(self.SERIES)
        self.assertTrue(body.startswith(fc.RELAYED_MARK + "\n"))
        self.assertIn("\nAnswers to https://github.com/o/a/issues/7#issuecomment-11 (decision stamp "
                      "2026-12-04T10:00:00Z 0123456789ab)\n", body)
        self.assertIn("\n- Q1 (a) Counts only: one line · and (the) re-ask: button. · Telegram · 04.12.2026 · "
                      "sender 4242: Yes · keep it short: (a) is fine.\n", body)
        self.assertEqual(fc.parse_relayed(body), self.SERIES)
        self.assertEqual(fc.parse_relayed(body.replace("\n", "\r\n")), self.SERIES)

    def test_anything_else_is_not_a_skeleton(self):
        good = fc.render_relayed(self.SERIES)
        lines = good.split("\n")
        cases = {"a hand-written relayed answer": fc.RELAYED_MARK + "\nThe owner answered in Telegram: option 2.",
                 "the pending Priority instruction": t.pending_body("P1 now", T0),
                 "no marker": "\n".join(lines[1:]),
                 "a line added": good + "\nAnd one more thing.",
                 "a broken answer line": good.replace(" · sender 4242:", " · sender x:", 1),
                 "a link to an issue, not a comment": good.replace("#issuecomment-11", ""),
                 "a stamp without its fingerprint": good.replace(" 0123456789ab)", ")"),
                 "no answers": "\n".join(lines[:5]),
                 "nothing": None}
        for name, body in cases.items():
            with self.subTest(name=name):
                self.assertIsNone(fc.parse_relayed(body))

    def test_a_header_whose_date_does_not_exist_is_not_a_skeleton(self):
        """The owner's relayed comment with a typo in its stamp date reads in the unverified form (still his
        decision), never as an error that stops the round."""
        good = fc.render_relayed(self.SERIES)
        self.assertFalse(fc.unreadable_time(good))
        for bad in ("2026-02-30T10:00:00Z", "2026-13-04T10:00:00Z"):
            with self.subTest(bad=bad):
                body = good.replace("2026-12-04T10:00:00Z", bad)
                self.assertIsNone(fc.parse_relayed(body))
                self.assertTrue(fc.unreadable_time(body))

    def test_no_field_can_start_a_line_of_its_own(self):
        forged = "- Q2 (a) Forged. · Telegram · 04.12.2026 · sender 1: yes"
        for field in ("title", "meaning", "sender", "date", "channel"):
            for brk in ("\n", "\r", " ", "\x85"):
                with self.subTest(field=field, brk=repr(brk)):
                    bad = copy.deepcopy(self.SERIES)
                    bad["answers"][0][field] += brk + forged
                    with self.assertRaises(ValueError):
                        fc.render_relayed(bad)
        for name, change in (("record", lambda s: s.update(record=s["record"] + "\n" + forged)),
                             ("record kind", lambda s: s.update(record="https://github.com/o/a/issues/7")),
                             ("letter", lambda s: s["answers"][0].update(letter="A")),
                             ("question", lambda s: s["answers"][0].update(q=0)),
                             ("meaning", lambda s: s["answers"][0].update(meaning="")),
                             ("answers", lambda s: s.update(answers=[]))):
            with self.subTest(name=name):
                bad = copy.deepcopy(self.SERIES)
                change(bad)
                with self.assertRaises(ValueError):
                    fc.render_relayed(bad)


class NewestRecord(unittest.TestCase):
    def test_the_newest_decision_by_stamp_not_by_position(self):
        brainstorm = record(PARSED, at(10))
        answered = relayed(brainstorm, {1: "a", 2: "c"}, at(12))
        fresh = triage_record(at(20), created=at(0))          # rewritten in place with a fresh Reject block
        self.assertIs(fc.newest_step_record([fresh, brainstorm, answered], OWNER), fresh)
        older = triage_record(at(5), created=at(0))
        self.assertIs(fc.newest_step_record([older, brainstorm, answered], OWNER), brainstorm)

    def test_only_marked_records_of_the_owners_account(self):
        mine = record(PARSED, at(0))
        others = {"an outside author": record(PARSED, at(5), author="x", association="NONE"),
                  "a collaborator": record(PARSED, at(5), author="helper", association="COLLABORATOR"),
                  "the owner's words": comment(VALID, at(5)),
                  "a relayed comment": comment(f"{fc.RELAYED_MARK}\n{fc.render_decision(PARSED, at(5))}", at(5))}
        for name, other in others.items():
            with self.subTest(name=name):
                self.assertIs(fc.newest_step_record([mine, other], OWNER), mine)
        self.assertIsNone(fc.newest_step_record([comment(f"{BRAINSTORM}\nNo decision.", at(0))], OWNER))

    def test_an_unparsable_newest_record_is_returned(self):
        bad = comment(f"{BRAINSTORM}\n\n## Decision\n\nWhat now?", at(5))
        self.assertIs(fc.newest_step_record([record(PARSED, at(0)), bad], OWNER), bad)

    def test_marks_limit_the_records(self):
        brainstorm, triage = record(PARSED, at(0)), triage_record(at(5))
        self.assertIs(fc.newest_step_record([brainstorm, triage], OWNER, (BRAINSTORM,)), brainstorm)
        self.assertIs(fc.newest_step_record([brainstorm, triage], OWNER, (TRIAGE,)), triage)
        self.assertIs(fc.newest_step_record([brainstorm, triage], OWNER), triage)


class Settlement(unittest.TestCase):
    def assertSettled(self, result, state, letters=None, comment=None):
        self.assertEqual((result.state, result.letters), (state, letters or {}))
        self.assertIs(result.comment, comment)

    def test_every_question_answered(self):
        rec = record(PARSED, at(0))
        self.assertSettled(settle([rec, relayed(rec, {1: "a", 2: "c"}, at(5))]), fc.ANSWERED, {1: "a", 2: "c"})

    def test_one_answer_missing(self):
        rec = record(PARSED, at(0))
        self.assertSettled(settle([rec, relayed(rec, {1: "b"}, at(5))]), fc.OPEN, {1: "b"})

    def test_the_owners_comment_after_the_stamp(self):
        rec = record(PARSED, at(0))
        own = comment("Take (b) for both.", at(5))
        self.assertSettled(settle([rec, own]), fc.OWN_COMMENT, comment=own)

    def test_a_comment_before_or_in_the_stamps_second_is_ignored(self):
        rec = record(PARSED, at(0))
        for when in (at(-5), at(0)):
            with self.subTest(when=when):
                self.assertSettled(settle([comment("Take (b).", when), rec]), fc.OPEN)
        later = comment("Take (b).", at(0, 1))
        self.assertSettled(settle([rec, later]), fc.OWN_COMMENT, comment=later)

    def test_a_rewritten_decision_drops_the_answers_to_the_old_one(self):
        rec = record(PARSED, at(0))
        answers, own = relayed(rec, {1: "a", 2: "c"}, at(2)), comment("Take (b).", at(3))
        changed = copy.deepcopy(PARSED)
        changed[0]["title"] = "How should the summary look?"
        new = rewrite(rec, changed, at(4), old=fc.decision_stamp(rec["body"], rec))
        self.assertSettled(settle([new, answers, own]), fc.OPEN)

    def test_an_unchanged_rewrite_keeps_the_stamp_and_the_answers(self):
        rec = record(PARSED, at(0))
        stamp = fc.decision_stamp(rec["body"], rec)
        answers, own = relayed(rec, {1: "a", 2: "c"}, at(2)), comment("Take (b).", at(3))
        same = rewrite(rec, PARSED, at(4), old=stamp)
        self.assertSettled(settle([same, answers]), fc.ANSWERED, {1: "a", 2: "c"})
        self.assertSettled(settle([same, own]), fc.OWN_COMMENT, comment=own)

    def test_a_block_written_after_a_settled_one_is_asked_again(self):
        """The fixed Reject text has one fingerprint: only the fresh stamp keeps the old comment from settling it."""
        rec = triage_record(at(0))
        own = comment("Not a duplicate, keep it.", at(2))
        self.assertSettled(settle([rec, own]), fc.OWN_COMMENT, comment=own)
        again = rewrite(rec, fc.reject_block(), at(4))
        self.assertSettled(settle([again, own]), fc.OPEN)
        kept = rewrite(rec, fc.reject_block(), at(4), old=fc.decision_stamp(rec["body"], rec))
        self.assertSettled(settle([kept, own]), fc.OWN_COMMENT, comment=own)

    def test_a_series_naming_an_older_stamp_is_ignored(self):
        rec = record(PARSED, at(0))
        fp = fc.decision_fingerprint(PARSED)
        for stamp in (fc.Stamp(at(-10), fp), fc.Stamp(at(0), "0123456789ab")):
            with self.subTest(stamp=stamp):
                self.assertSettled(settle([rec, relayed(rec, {1: "a", 2: "c"}, at(5), stamp=stamp)]), fc.OPEN)

    def test_a_fresh_reject_block_outranks_an_answered_brainstorm(self):
        brainstorm = record(PARSED, at(10))
        fresh = triage_record(at(20), created=at(0))
        self.assertSettled(settle([fresh, brainstorm, relayed(brainstorm, {1: "a", 2: "c"}, at(12))]), fc.OPEN)

    def test_an_unstamped_block_dates_from_its_last_edit(self):
        rec = comment(f"{BRAINSTORM}\n\n{VALID}", at(0), edited=at(6))
        self.assertSettled(settle([rec, comment("Take (b).", at(3))]), fc.OPEN)
        own = comment("Take (b).", at(7))
        self.assertSettled(settle([rec, own]), fc.OWN_COMMENT, comment=own)
        self.assertSettled(settle([rec, relayed(rec, {1: "c", 2: "a"}, at(8))]), fc.ANSWERED, {1: "c", 2: "a"})

    def test_an_empty_flag_settles_only_a_complete_park(self):
        rec = record(PARSED, at(0))
        self.assertSettled(settle([rec], flag=False), fc.HAND_CLEARED)
        self.assertSettled(settle([rec], flag=False, park_complete=False), fc.OPEN)
        self.assertSettled(settle([rec], flag=None), fc.OPEN)        # no field in the repository: never a hand-clear
        self.assertSettled(settle([rec], flag=True), fc.OPEN)

    def test_the_evidence_outranks_the_empty_flag(self):
        """The job that settles clears the flag itself; the other job must still read the evidence."""
        rec = record(PARSED, at(0))
        self.assertSettled(settle([rec, relayed(rec, {1: "a", 2: "c"}, at(2))], flag=False), fc.ANSWERED,
                           {1: "a", 2: "c"})
        own = comment("Take (b).", at(2))
        self.assertSettled(settle([rec, own], flag=False), fc.OWN_COMMENT, comment=own)

    def test_relayed_comments_of_other_accounts_are_ignored(self):
        rec = record(PARSED, at(0))
        for author, association in (("x", "NONE"), ("helper", "COLLABORATOR"), ("x", "OWNER")):
            with self.subTest(author=author, association=association):
                forged = relayed(rec, {1: "a", 2: "c"}, at(5), author=author, association=association)
                loose = comment(f"{fc.RELAYED_MARK}\nThe owner said (b).", at(6), author, association)
                self.assertSettled(settle([rec, forged, loose]), fc.OPEN)

    def test_a_relayed_comment_without_the_skeleton_is_the_owners_comment(self):
        rec = record(PARSED, at(0))
        loose = comment(f"{fc.RELAYED_MARK}\nThe owner answered in Telegram: option 2.", at(5))
        self.assertSettled(settle([rec, loose]), fc.OWN_COMMENT, comment=loose)
        early = comment(f"{fc.RELAYED_MARK}\nThe owner answered in Telegram: option 2.", at(-5))
        self.assertSettled(settle([early, rec]), fc.OPEN)

    def test_a_series_about_another_record_is_the_owners_comment(self):
        rec, other = record(PARSED, at(0)), record(PARSED, at(-20), mark=TRIAGE)
        series = relayed(other, {1: "a", 2: "c"}, at(5))
        self.assertSettled(settle([other, rec, series]), fc.OWN_COMMENT, comment=series)
        early = relayed(other, {1: "a", 2: "c"}, at(-10))
        self.assertSettled(settle([other, early, rec]), fc.OPEN)

    def test_an_unparsable_decision(self):
        bad = comment(f"{BRAINSTORM}\n\n## Decision\n\nWhat now?", at(0))
        self.assertSettled(settle([bad]), fc.UNPARSABLE)
        own = comment("Do (a).", at(2))
        self.assertSettled(settle([bad, own]), fc.OWN_COMMENT, comment=own)
        self.assertSettled(settle([bad], flag=False), fc.HAND_CLEARED)

    def test_only_the_decisions_letters_count_and_the_first_answer_wins(self):
        rec = record(PARSED, at(0))
        self.assertSettled(settle([rec, relayed(rec, {1: "d", 3: "a", 2: "c"}, at(2))]), fc.OPEN, {2: "c"})
        first, second = relayed(rec, {1: "a"}, at(2)), relayed(rec, {1: "b", 2: "c"}, at(3))
        self.assertSettled(settle([rec, first, second]), fc.ANSWERED, {1: "a", 2: "c"})


class AnswerComment(unittest.TestCase):
    """66-R8: the relayed comment that holds the answer settlement counts comes from the contract, by the same rule,
    so triage links the owner's answer without a second copy of the matching."""

    def answering(self, comments, question=1):
        rec = fc.newest_step_record(comments, OWNER)
        return fc.answer_comment(fc.parse_decision(rec["body"]), rec, comments, OWNER, question)

    def test_the_comment_of_the_answer_settlement_counts(self):
        rec = record(PARSED, at(0))
        invalid, only_q2 = relayed(rec, {1: "x"}, at(2)), relayed(rec, {2: "c"}, at(3))
        first, second = relayed(rec, {1: "b"}, at(4)), relayed(rec, {1: "a", 2: "a"}, at(5))
        comments = [rec, invalid, only_q2, first, second]
        self.assertEqual(settle(comments).letters, {1: "b", 2: "c"})
        self.assertIs(self.answering(comments), first)
        self.assertIs(self.answering(comments, 2), only_q2)

    def test_only_the_owners_series_for_the_records_current_stamp(self):
        rec = record(PARSED, at(0))
        old = fc.Stamp(at(-10), fc.decision_fingerprint(PARSED))
        comments = [rec, relayed(rec, {1: "a"}, at(2), stamp=old), relayed(rec, {1: "a"}, at(3), link=LINK),
                    relayed(rec, {1: "a"}, at(4), author="x", association="NONE"), comment("Take (a).", at(5))]
        self.assertIsNone(self.answering(comments))
        self.assertIsNone(self.answering([rec]))

    def test_triage_links_the_contracts_answer(self):
        rec = triage_record(at(0))
        answer_c = relayed(rec, {1: "a"}, at(2))
        issue = {"comments": [rec, answer_c], "repo": "a"}
        view = t.Park(rec, rec["body"], "reject", None, [], False, None, True)
        with mock.patch.object(t, "proj", lambda _: types.SimpleNamespace(owner=OWNER)):
            self.assertEqual(t.answer_link(issue, view), answer_c["url"])
            with mock.patch.object(fc, "answer_comment", return_value=None) as contract:
                self.assertIsNone(t.answer_link(issue, view))
        contract.assert_called_once()


def kept_record(*lines):
    return (f"{TRIAGE}\n## Triage (04.12.2026, automatic, haiku high)\n\n### Summary\n\nAn idea.\n\n"
            "### Owner decisions kept\n\n" + "\n".join(lines) + "\n\n<sub>Changes made: none</sub>")


class TakeCheck(unittest.TestCase):
    TITLE, BODY = "Idea", "Do it.\n\nSource: telegram (outside author)"

    def approval(self, title=TITLE, body=BODY):
        return fc.approval_line("04.12.2026", LINK, fc.text_digest(title, body))

    def test_the_text_digest(self):
        digest = fc.text_digest("Title", "Body\nmore")
        # 128 bits: an outside author who edits the body cannot search for another text with the same digest
        self.assertRegex(digest, r"^[0-9a-f]{32}$")
        short = fc.approval_line("04.12.2026", LINK, digest).replace(digest, digest[:12])
        self.assertIsNone(fc.APPROVAL_RE.fullmatch(short))
        for title, body in (("Title!", "Body\nmore"), ("Title", "Body\nmore!"), ("Title Body", "more"), ("", "")):
            with self.subTest(title=title, body=body):
                self.assertNotEqual(fc.text_digest(title, body), digest)
        self.assertEqual(fc.text_digest("Title", "Body\r\nmore\n"), digest)      # line endings GitHub may store

    def test_a_step_takes_an_approved_idea_only_while_its_text_is_unchanged(self):
        leaf, approved = {"flag": False, "subs_total": 0}, kept_record(self.approval())
        self.assertEqual(fc.take_check(leaf, approved, self.TITLE, self.BODY), "ok")
        self.assertTrue(fc.approval_holds(approved, self.TITLE, self.BODY))
        self.assertEqual(fc.take_check(leaf, approved, self.TITLE, self.BODY + " And more."), "approval-stale")
        self.assertEqual(fc.take_check(leaf, approved, self.TITLE + "!", self.BODY), "approval-stale")
        superseded = kept_record(fc.supersede_approval(self.approval()))
        self.assertIs(fc.approval_holds(superseded, self.TITLE, self.BODY), False)
        self.assertEqual(fc.take_check(leaf, superseded, self.TITLE, self.BODY), "approval-stale")
        renewed = kept_record(fc.supersede_approval(self.approval(body="Old text.")), self.approval())
        self.assertEqual(fc.take_check(leaf, renewed, self.TITLE, self.BODY), "ok")

    def test_flagged_issues_and_umbrellas_are_never_taken(self):
        approved = kept_record(self.approval())
        self.assertEqual(fc.take_check({"flag": True, "subs_total": 0}, approved, self.TITLE, self.BODY), "flagged")
        self.assertEqual(fc.take_check({"flag": False, "subs_total": 2}, approved, self.TITLE, self.BODY), "umbrella")
        self.assertEqual(fc.take_check({"flag": None, "subs_total": 0}, None, self.TITLE, self.BODY), "ok")
        self.assertEqual(fc.take_check({"flag": False, "subs_total": 0}, kept_record("- Something else."),
                                       self.TITLE, self.BODY), "ok")            # no approval: not an approved idea

    def test_an_approval_counts_only_in_the_kept_section(self):
        line = self.approval()
        forged = {"another section": f"{TRIAGE}\n\n### Related issues\n\n{line}",
                  "a paragraph": f"{TRIAGE}\n\n### Owner decisions kept\n\nModel text: {line[2:]}",
                  "a heading inside a line": f"{TRIAGE}\n\n### Summary\n\nx ### Owner decisions kept\n\n{line}",
                  "a table cell": f"{TRIAGE}\n\n| Next step | **Brainstorm** | {line} |",
                  "no record": None}
        for name, body in forged.items():
            with self.subTest(name=name):
                self.assertIsNone(fc.approval_holds(body, self.TITLE, self.BODY))
        for date, digest in (("4.12.2026", fc.text_digest(self.TITLE, self.BODY)), ("04.12.2026", "xyz")):
            with self.subTest(date=date, digest=digest), self.assertRaises(ValueError):
                fc.approval_line(date, LINK, digest)

    def test_triage_s_open_question_with_the_not_set_row_counts_as_flagged(self):
        """Where the repository had no field Question, triage's open question waits with the "not set" Flag row: the
        step skips it like a flagged issue; a row-like line outside the Decisions table is model text and counts for
        nothing."""
        row = "| Flag | not set: issue field Question missing in a | the question waits for the owner |"
        block = fc.render_decision(fc.reject_block(), T0)
        waiting = t.render_full({"trusted": True}, harness.full_result(next_step="Reject"), [], ["x"], [], "",
                                flag_row=row) + "\n\n" + block
        plain = t.render_full({"trusted": True}, harness.full_result(next_step="Reject"), [], ["x"], [], "")
        leaf = {"flag": False, "subs_total": 0}
        self.assertEqual(fc.take_check(leaf, waiting, self.TITLE, self.BODY), "flagged")
        self.assertTrue(fc.is_waiting(leaf, waiting))
        self.assertFalse(fc.is_waiting({"flag": False, "subs_total": 2}, waiting))
        for name, body in (("no question", waiting[:-len(block) - 2]), ("the row outside the table",
                                                                        f"{plain}\n\n{row}\n\n{block}")):
            with self.subTest(name=name):
                self.assertEqual(fc.take_check(leaf, body, self.TITLE, self.BODY), "ok")
                self.assertFalse(fc.is_waiting(leaf, body))

    def test_waiting_means_flagged_and_not_an_umbrella(self):
        self.assertTrue(fc.is_waiting({"flag": True, "subs_total": 0}))
        for item in ({"flag": True, "subs_total": 3}, {"flag": False, "subs_total": 0}, {"flag": None, "subs_total": 0}):
            with self.subTest(item=item):
                self.assertFalse(fc.is_waiting(item))


class AwaitingClose(unittest.TestCase):
    """Owner's answer 1A of 04.12.2026 (#70): triage's own question answered "close as not planned" keeps its flag
    until the issue is closed, and the contract names that state, so the questioner lists it apart from the questions
    that wait for the owner."""

    def state(self, block, letters, flag=True):
        rec = triage_record(at(0), block)
        comments = [rec, relayed(rec, letters, at(2))] if letters else [rec]
        decision = fc.parse_decision(rec["body"])
        return fc.question_state({"flag": flag, "subs_total": 0}, None, decision, settle(comments, flag=flag))

    def test_a_close_answer_awaits_the_closing(self):
        for block, letter in ((fc.reject_block(), fc.REJECT_CLOSE), (fc.outside_idea_block(), fc.OUTSIDE_CLOSE)):
            with self.subTest(kind=block[0]["kind"]):
                self.assertEqual(self.state(block, {1: letter}), fc.AWAITING_CLOSE)
                self.assertEqual(self.state(block, {1: letter}, flag=False), fc.AWAITING_CLOSE)
                self.assertTrue(fc.awaits_close(fc.parse_decision(triage_record(at(0), block)["body"]),
                                                fc.Settlement(fc.ANSWERED, {1: letter}, None)))

    def test_other_answers_are_settled_and_an_open_question_waits(self):
        self.assertEqual(self.state(fc.reject_block(), {1: fc.REJECT_DECLINE}), fc.SETTLED)
        self.assertEqual(self.state(fc.outside_idea_block(), {1: fc.OUTSIDE_APPROVE}), fc.SETTLED)
        self.assertEqual(self.state(fc.reject_block(), {}), fc.WAITING)
        self.assertEqual(self.state(fc.reject_block(), {}, flag=False), fc.SETTLED)       # cleared by hand
        rec = triage_record(at(0))
        decision, open_ = fc.parse_decision(rec["body"]), settle([rec], flag=None)
        self.assertIsNone(fc.question_state({"flag": None, "subs_total": 0}, None, decision, open_))
        self.assertIsNone(fc.question_state({"flag": False, "subs_total": 0}, None, (None, []), None))

    def test_a_step_s_question_never_awaits_a_closing(self):
        rec = record(PARSED, at(0))
        comments = [rec, relayed(rec, {1: "a", 2: "a"}, at(2))]
        decision = fc.parse_decision(rec["body"])
        self.assertFalse(fc.awaits_close(decision, settle(comments)))
        self.assertEqual(fc.question_state({"flag": True, "subs_total": 0}, None, decision, settle(comments)),
                         fc.SETTLED)
        self.assertEqual(fc.question_state({"flag": True, "subs_total": 0}, None, decision, settle([rec])),
                         fc.WAITING)

    def test_an_umbrella_is_neither(self):
        rec = triage_record(at(0))
        comments = [rec, relayed(rec, {1: fc.REJECT_CLOSE}, at(2))]
        self.assertIsNone(fc.question_state({"flag": True, "subs_total": 2}, None, fc.parse_decision(rec["body"]),
                                            settle(comments)))


class StepResume(unittest.TestCase):
    """Owner's answer 2A of 04.12.2026 (#70, doc review F2): a step that finds its question without answers re-parks a
    record whose flag was never set after its stamp (a park that crashed between the record and the flag); a flag the
    owner cleared by hand after it was set means "everything as recommended", which the step writes into
    `## Decided`. Whoever cleared it counts as the owner (3B: anyone with write access, no actor check)."""

    def event(self, kind, when, field="Question"):
        return {"__typename": kind, "id": f"E{next(_ids)}", "createdAt": iso(when), "issueField": {"name": field}}

    def resume(self, comments, flag, events):
        rec = fc.newest_step_record(comments, OWNER)
        answers, own = fc.answers_after(rec, comments, OWNER)
        return fc.step_resume(fc.parse_decision(rec["body"]), answers, own, flag, events,
                              fc.decision_stamp(rec["body"], rec))

    def test_the_flag_set_since_the_stamp(self):
        set_, cleared = self.event("IssueFieldAddedEvent", at(1)), self.event("IssueFieldRemovedEvent", at(3))
        self.assertTrue(fc.flag_set_since([set_, cleared], at(0)))
        self.assertTrue(fc.flag_set_since([self.event("IssueFieldAddedEvent", at(0))], at(0)))  # the same second
        self.assertTrue(fc.flag_set_since([self.event("IssueFieldChangedEvent", at(2))], at(0)))
        self.assertFalse(fc.flag_set_since([set_, cleared], at(2)))                 # set before this question
        self.assertFalse(fc.flag_set_since([cleared], at(0)))
        self.assertFalse(fc.flag_set_since([self.event("IssueFieldAddedEvent", at(5), field="Bundle")], at(0)))
        self.assertFalse(fc.flag_set_since([], at(0)))

    def test_answers_resume_the_step(self):
        rec = record(PARSED, at(0))
        r = self.resume([rec, relayed(rec, {1: "b", 2: "a"}, at(2))], False, [])
        self.assertEqual((r.action, r.letters), (fc.RESUME, {1: "b", 2: "a"}))
        own = comment("Take (b) for both.", at(2))
        r = self.resume([rec, own], True, [])
        self.assertEqual((r.action, r.letters, r.settled.comment), (fc.RESUME, {}, own))

    def test_a_park_whose_flag_was_never_set_is_parked_again(self):
        rec = record(PARSED, at(0))
        for events in ([], [self.event("IssueFieldAddedEvent", at(-5)), self.event("IssueFieldRemovedEvent", at(-4))]):
            with self.subTest(events=len(events)):
                self.assertEqual(self.resume([rec], False, events).action, fc.REPARK)

    def test_a_flag_cleared_by_hand_takes_every_recommendation(self):
        rec = record(PARSED, at(0))
        events = [self.event("IssueFieldAddedEvent", at(0, 1)), self.event("IssueFieldRemovedEvent", at(9))]
        r = self.resume([rec], False, events)
        self.assertEqual((r.action, r.letters), (fc.AS_RECOMMENDED, {1: "a", 2: "c"}))
        partly = self.resume([rec, relayed(rec, {2: "b"}, at(2))], False, events)       # a recorded answer stays
        self.assertEqual((partly.action, partly.letters), (fc.AS_RECOMMENDED, {1: "a", 2: "b"}))
        self.assertEqual(fc.as_recommended_lines(fc.parse_decision(rec["body"]), partly, "04.12.2026"), [
            "- Q1 (a) Counts only: one line and the re-ask button. As recommended: the flag was cleared by hand on "
            "04.12.2026, which counts as the owner's decision \"everything as recommended\"."])

    def test_a_set_flag_or_a_repository_without_the_field_waits(self):
        rec = record(PARSED, at(0))
        self.assertEqual(self.resume([rec], True, [self.event("IssueFieldAddedEvent", at(1))]).action, fc.WAIT)
        self.assertEqual(self.resume([rec], None, []).action, fc.WAIT)

    def test_an_unparsable_question_is_reported_never_taken_as_recommended(self):
        bad = comment(f"{BRAINSTORM}\n\n## Decision\n\nWhat now?", at(0))
        for flag, events in ((False, [self.event("IssueFieldAddedEvent", at(1))]), (False, []), (True, [])):
            with self.subTest(flag=flag, events=len(events)):
                self.assertEqual(self.resume([bad], flag, events).action, fc.BROKEN)
        own = comment("Do (a).", at(2))
        self.assertEqual(self.resume([bad, own], False, []).action, fc.RESUME)

    def test_triage_s_own_questions_are_not_a_step_s(self):
        rec = triage_record(at(0))
        with self.assertRaises(ValueError):
            self.resume([rec], False, [])

    def test_the_flag_events_reader_keeps_the_question_field_only(self):
        mine, other = self.event("IssueFieldAddedEvent", at(1)), self.event("IssueFieldAddedEvent", at(2), "Bundle")
        gql = FakeGql({"node": {"timelineItems": {"nodes": [mine, other, None]}}})
        self.assertEqual(fc.flag_events(gql, "I-1"), [mine])
        self.assertEqual(gql.calls, [(fc.FLAG_EVENTS_Q, {"id": "I-1"})])
        self.assertEqual(fc.flag_events(FakeGql({"node": None}), "I-1"), [])


class KeptDecline(unittest.TestCase):
    """A declined Reject is kept as a line with the title-and-body digest; triage proposes no Reject
    while a kept decline has the current digest. The questioner writes the same line (66-R8)."""
    TITLE, BODY = "Parser drops comments", "The parser drops comments."

    def decline(self, title=TITLE, body=BODY):
        return fc.decline_line("04.12.2026", LINK, fc.text_digest(title, body))

    def test_the_line_reads_back(self):
        self.assertEqual(self.decline(), f"- Reject declined on 04.12.2026 ({LINK}); not proposed again until the "
                                         f"title or body changes (digest {fc.text_digest(self.TITLE, self.BODY)})")
        for date, digest in (("4.12.2026", fc.text_digest(self.TITLE, self.BODY)), ("04.12.2026", "xyz")):
            with self.subTest(date=date, digest=digest), self.assertRaises(ValueError):
                fc.decline_line(date, LINK, digest)

    def test_a_decline_holds_while_the_title_and_body_are_unchanged(self):
        kept = kept_record(self.decline())
        self.assertTrue(fc.decline_holds(kept, self.TITLE, self.BODY))
        self.assertFalse(fc.decline_holds(kept, self.TITLE, self.BODY + " Also in strings."))
        self.assertFalse(fc.decline_holds(kept, self.TITLE + "!", self.BODY))
        older = kept_record(self.decline(body="Old text."), self.decline())
        self.assertTrue(fc.decline_holds(older, self.TITLE, self.BODY))           # any kept decline of this text
        self.assertFalse(fc.decline_holds(None, self.TITLE, self.BODY))
        self.assertFalse(fc.decline_holds(kept_record(TakeCheck().approval(self.TITLE, self.BODY)),
                                          self.TITLE, self.BODY))

    def test_a_decline_counts_only_in_the_kept_section(self):
        line = self.decline()
        for body in (f"{TRIAGE}\n\n### Related issues\n\n{line}", f"{TRIAGE}\n\n| Next step | **Brainstorm** | {line} |",
                     f"{TRIAGE}\n\n### Owner decisions kept\n\nModel text: {line[2:]}"):
            with self.subTest(body=body):
                self.assertFalse(fc.decline_holds(body, self.TITLE, self.BODY))

    def test_the_non_approval_lines_read_back(self):
        """An outside idea whose question the owner cleared by hand is not approved; a second time,
        while his decline of the Reject holds, it is left in Next step Reject for him to close by hand. The
        questioner's daily summary lists the second kind while its digest matches (66-R8: one reading)."""
        digest = fc.text_digest(self.TITLE, self.BODY)
        self.assertEqual(fc.not_approved_line("04.12.2026"), "- Outside idea not approved on 04.12.2026 (flag "
                                                             "cleared by hand); not taken into any step")
        again = fc.not_approved_again_line("04.12.2026", digest)
        self.assertEqual(again, f"- Outside idea not approved again on 04.12.2026 (flag cleared by hand) while the "
                                f"Reject decline holds (digest {digest}); left in Next step Reject without the flag "
                                "for the owner to close by hand")
        for bad in (lambda: fc.not_approved_line("4.12.2026"), lambda: fc.not_approved_again_line("04.12.2026", "x"),
                    lambda: fc.not_approved_again_line("4.12.2026", digest)):
            with self.assertRaises(ValueError):
                bad()
        kept = kept_record(self.decline(), again)
        self.assertTrue(fc.not_approved_again_holds(kept, self.TITLE, self.BODY))
        self.assertFalse(fc.not_approved_again_holds(kept, self.TITLE, self.BODY + " Edited."))
        self.assertFalse(fc.not_approved_again_holds(kept_record(fc.not_approved_line("04.12.2026")), self.TITLE,
                                                     self.BODY))
        self.assertFalse(fc.not_approved_again_holds(f"{TRIAGE}\n\n### Related issues\n\n{again}", self.TITLE,
                                                     self.BODY))
        self.assertFalse(fc.not_approved_again_holds(None, self.TITLE, self.BODY))

    def test_the_letters_of_the_script_built_questions(self):
        """⭐ goes on close for a Reject and on approve for an outside idea (the owner's choice); the letters say which
        answer is which, for triage's guards and the questioner's closing."""
        reject, idea = fc.reject_block()[0], fc.outside_idea_block()[0]
        self.assertEqual(fc.recommended_letter(reject), fc.REJECT_CLOSE)
        self.assertIn("decline", next(o["title"] for o in reject["options"] if o["letter"] == fc.REJECT_DECLINE))
        self.assertEqual(fc.recommended_letter(idea), fc.OUTSIDE_APPROVE)
        self.assertIn("Close", next(o["title"] for o in idea["options"] if o["letter"] == fc.OUTSIDE_CLOSE))
        self.assertEqual({fc.REJECT_CLOSE, fc.REJECT_DECLINE}, {o["letter"] for o in reject["options"]})
        self.assertEqual({fc.OUTSIDE_APPROVE, fc.OUTSIDE_CLOSE}, {o["letter"] for o in idea["options"]})


class FakeGql:
    def __init__(self, answer):
        self.answer, self.calls = answer, []

    def __call__(self, query, **variables):
        self.calls.append((query, variables))
        return self.answer


class FlagWriters(unittest.TestCase):
    def sent(self, gql, name):
        (query, variables), = gql.calls
        self.assertEqual(harness.MUTATION_RE.match(query).group(1), name)        # the fake GitHub's dispatch
        return re.sub(r"\s+", "", query), variables

    def test_set_flag_sends_the_verified_mutation(self):
        gql = FakeGql({"setIssueFieldValue": {"clientMutationId": None}})
        fc.set_flag(gql, "I_1", "IFSS_1", "IFSSO_1")
        query, variables = self.sent(gql, "setIssueFieldValue")
        m = re.search(r"setIssueFieldValue\(input:\{issueId:\$(\w+),issueFields:\[\{fieldId:\$(\w+),"
                      r"singleSelectOptionId:\$(\w+)\}\]\}\)", query)
        self.assertTrue(m, query)
        self.assertEqual([variables[v] for v in m.groups()], ["I_1", "IFSS_1", "IFSSO_1"])

    def test_clear_flag_sends_the_verified_mutation(self):
        gql = FakeGql({"deleteIssueFieldValue": {"clientMutationId": None}})
        fc.clear_flag(gql, "I_1", "IFSS_1")
        query, variables = self.sent(gql, "deleteIssueFieldValue")
        m = re.search(r"deleteIssueFieldValue\(input:\{issueId:\$(\w+),fieldId:\$(\w+)\}\)", query)
        self.assertTrue(m, query)
        self.assertEqual([variables[v] for v in m.groups()], ["I_1", "IFSS_1"])

    def test_the_writers_raise_on_an_error_payload(self):
        for answer in ({"setIssueFieldValue": None, "deleteIssueFieldValue": None}, {}, None,
                       {"errors": [{"message": "no"}]}):
            for name, write in (("set", lambda g: fc.set_flag(g, "I", "F", "O")),
                                ("clear", lambda g: fc.clear_flag(g, "I", "F"))):
                with self.subTest(answer=answer, name=name), self.assertRaises(RuntimeError):
                    write(FakeGql(answer))

    def test_the_flag_is_read_from_the_issue_field_values(self):
        def node(*values):
            return {"issueFieldValues": {"nodes": list(values)}}
        waiting, bundle = {"name": "Waiting", "field": {"name": "Question"}}, {"field": {"name": "Bundle"}}
        self.assertTrue(fc.flag_value(node(bundle, {}, waiting)))
        for name, n in (("another field", node(bundle)), ("no values", node()), ("not read", {}),
                        ("another option", node({"name": "Later", "field": {"name": "Question"}}))):
            with self.subTest(name=name):
                self.assertFalse(fc.flag_value(n))
        self.assertIn("issueFieldValues", fc.FIELD_VALUES)


class Loading(unittest.TestCase):
    def test_the_triage_script_uses_the_repo_copy(self):
        self.assertIs(t.flow_contract, sys.modules["flow_contract"])
        self.assertIs(t.flow_contract, fc)
        self.assertEqual(os.path.realpath(fc.__file__), os.path.realpath(harness.CONTRACT))

    def test_the_loader_takes_the_copy_next_to_the_script(self):
        saved = sys.modules.pop("flow_contract")
        try:
            loaded = t.load_contract()
            self.assertIsNot(loaded, saved)
            self.assertIs(sys.modules["flow_contract"], loaded)
            self.assertEqual(os.path.realpath(loaded.__file__),
                             os.path.realpath(os.path.join(os.path.dirname(harness.SCRIPT), "flow_contract.py")))
            self.assertIs(t.load_contract(), loaded)
        finally:
            sys.modules["flow_contract"] = saved

    def test_the_owner_predicate_has_one_definition(self):
        for name in ("owner_comment", "login", "is_duplicate_marking", "MARK_PREFIX", "RELAYED_MARK",
                     "TRUSTED_AUTHORS", "DUPLICATE_MARKING", "DUPLICATE_MARKING_RE", "flag_row", "FLAG_ROW_RE",
                     "FLAG_WAITING", "DECISIONS_RE"):
            with self.subTest(name=name):
                self.assertIs(getattr(t, name), getattr(fc, name))

    def test_the_module_is_standard_library_only_and_has_no_paths(self):
        with open(fc.__file__) as f:
            tree = ast.parse(f.read())
        imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        imported |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        self.assertLessEqual(imported, set(sys.stdlib_module_names))
        for name, value in vars(fc).items():
            if isinstance(value, str) and not name.startswith("__"):
                with self.subTest(name=name):
                    self.assertNotIn(".hermes", value)
                    self.assertFalse(value.startswith(("/", "~")), value)


if __name__ == "__main__":
    unittest.main()
