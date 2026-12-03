"""Tests of the model prompts' wording (#58): framework-neutral stages and indicative minutes.

Every prompt builder of the script is found by its `prompt_` prefix (KTD17 of the bundle-46 plan),
so a prompt added later is covered without editing this file. A builder whose signature does not fit
the fake batch fails loudly here; extend the fixture then, never skip it.

Standard library only: python3 -m unittest discover -s tests
"""
import re
import unittest
from unittest import mock

import harness

t = harness.t

# a workflow framework's skill name, e.g. ce-brainstorm; fixture strings must never contain one
FRAMEWORK_SKILL = re.compile(r"\bce-[a-z]")
# anchors of the record rule (58-R3) and of the indicative-minutes statement (58-R5a)
STAGE_RULE = ("name the next step by its stage", "never tell the next agent to run a particular framework's")
INDICATIVE = ("only an indicative number", "compare the complexity of issues with each other")


def builders():
    return {name: fn for name, fn in vars(t).items() if name.startswith("prompt_") and callable(fn)}


def fake_batch(mode):
    """One issue of the registered project per mode, the shape make_batches hands to a builder."""
    return [{"issue": {"repo": "a", "key": t.issue_key("a", 1), "title": "t", "trusted": True},
             "context": f"{mode}-a-1.md"}]


def fake_pairs():
    """One trusted pair, the shape the duplicate check hands to the judge's builder."""
    def side(n):
        return {"key": t.issue_key("a", n), "number": n, "title": "t", "text": "x", "outside": False,
                "analysed": False}
    return [{"id": 1, "original": side(1), "duplicate": side(2), "only_reported": False, "outside": False,
             "words": ["w"], "verdict": None}]


def arguments(name, mode):
    """What a builder takes: the judge's builder takes pairs, every other one a mode's batch."""
    return (fake_pairs(),) if name == "prompt_judge" else (fake_batch(mode),)


def skill_names(text):
    return FRAMEWORK_SKILL.findall(text)


class Prompts(unittest.TestCase):
    def setUp(self):
        harness.reset()
        t.use_projects([t.Project("o", 1, {"a": {"product": "P", "labels": {"needs-brick": "hardware"}}})])

    def tearDown(self):
        t.use_projects([])

    def rendered(self):
        """(mode, builder name, text) for every prompt builder called with every mode's batch."""
        return [(mode, name, fn(*arguments(name, mode))) for mode in t.MODES
                for name, fn in sorted(builders().items())]

    def test_every_mode_prompt_carries_the_prefix(self):
        found = set(builders().values())
        for mode, m in t.MODES.items():
            self.assertIn(m.prompt, found, f"the {mode} prompt builder lacks the prompt_ prefix (KTD17)")

    def test_no_prompt_names_a_framework_skill(self):
        for mode, name, text in self.rendered():
            with self.subTest(mode=mode, builder=name):
                self.assertEqual(skill_names(text), [])

    def test_checker_sees_a_skill_name_put_back(self):
        # the mutation of 58-R8, kept as a test: one parenthesis back makes the full prompt fail
        with mock.patch.object(t, "rules", lambda project: "- Decide (ce-pov): a question for the owner."):
            self.assertEqual(skill_names(t.prompt_full(fake_batch("full"))), ["ce-p"])

    def test_brainstorm_rule_uses_no_tier_word(self):
        self.assertNotIn("lightweight", t.rules(t.proj("a")).lower())

    def test_value_names_stay(self):
        text = t.rules(t.proj("a"))
        for value in ("Ideate", "Brainstorm", "Decide", "Debug", "Reject"):
            self.assertRegex(text, rf"\n- {value}:")

    def test_record_names_stages(self):
        for anchor in STAGE_RULE:
            self.assertIn(anchor, t.RECORD)
            self.assertIn(anchor, t.prompt_full(fake_batch("full")))

    def test_minutes_are_indicative(self):
        texts = {"EFFORT_RULES": t.EFFORT_RULES, "prompt_full": t.prompt_full(fake_batch("full")),
                 "ESTIMATE_HEADER": t.ESTIMATE_HEADER}
        for where, text in texts.items():
            for anchor in INDICATIVE:
                with self.subTest(where=where, anchor=anchor):
                    self.assertIn(anchor, text)

    def test_effort_scale_keeps_its_anchor(self):
        self.assertIn("an AI coding agent (Claude Code class)", t.EFFORT_RULES)

    def test_estimate_header_still_ends_with_the_table(self):
        self.assertTrue(t.ESTIMATE_HEADER.startswith(t.ESTIMATES_MARK + "\n## Estimate history\n\n"))
        self.assertTrue(t.ESTIMATE_HEADER.endswith(
            "\n\n| Date | Step | Estimate (min) | Change | Basis |\n|---|---|---|---|---|"))


if __name__ == "__main__":
    unittest.main()
