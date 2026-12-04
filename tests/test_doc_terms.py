"""The documents speak the flag model (69-R10, bundle #70): no text of the skill, the README, AGENTS.md or the triage
script's docstring names Needs decision or Reject proposed as a Status, Ready or In progress as current names, or Decide
as a step, and none keeps the exception "outside Bugs go through the flow" (every outside Bug needs the owner's
approval, whoever filed it). A short allow-list keeps the historical mentions that say when the names went. SKILL.md
also shows the `## Decision` grammar as its single example, and that example must parse with the shared contract.

The plans and brainstorms under docs/ are history and are not scanned.

Standard library only: python3 -m unittest discover -s tests
"""
import ast
import glob
import os
import re
import unittest

import harness

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_DIR = os.path.join(ROOT, "skills", "roadmap-issue-flow")
SKILL = os.path.join(SKILL_DIR, "SKILL.md")
SCRIPT = os.path.join(SKILL_DIR, "scripts", "issue-triage.py")

# case-sensitive whole words: "a ready `## Decision`" and "## Decided" are no old names; the documents are hard-wrapped,
# so the words of a term may stand on two lines
OLD_TERMS = [
    ("Needs decision as a Status", re.compile(r"\bNeeds\s+decision\b")),
    ("Reject proposed as a Status", re.compile(r"\bReject\s+proposed\b")),
    ("Ready as a current name", re.compile(r"\bReady\b")),
    ("In progress as a current name", re.compile(r"\bIn\s+progress\b")),
    ("Decide as a step", re.compile(r"\bDecide\b")),
    ("the exception for outside Bugs", re.compile(r"outside\s+Bugs\s+go\s+through\s+the\s+flow", re.I)),
]
# the historical mentions the documents may keep, word for word: each says when the old names went
ALLOWED = [
    "(owner's decision of 03.12.2026, #69: Ready and In progress were renamed to Analyzed and Planned, and the Status "
    "options Needs decision and Reject proposed and the Next step Decide were removed)",
]


def old_terms(text, allowed=ALLOWED):
    """Every old term in text outside the allowed mentions, as (line number, rule, snippet)."""
    for phrase in allowed:
        text = text.replace(phrase, re.sub(r"[^\n]", " ", phrase))
    found = []
    for rule, pattern in OLD_TERMS:
        for m in pattern.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            snippet = " ".join(text[max(0, m.start() - 50):m.end() + 50].split())
            found.append((line, rule, snippet))
    return sorted(found)


def documents():
    """(name, text) of every scanned document: SKILL.md, its references, README.md, AGENTS.md and the script's
    docstring (read without importing the script)."""
    paths = [SKILL, *sorted(glob.glob(os.path.join(SKILL_DIR, "references", "*.md"))),
             os.path.join(ROOT, "README.md"), os.path.join(ROOT, "AGENTS.md")]
    for path in paths:
        with open(path, encoding="utf-8") as f:
            yield os.path.relpath(path, ROOT), f.read()
    with open(SCRIPT, encoding="utf-8") as f:
        yield os.path.relpath(SCRIPT, ROOT) + " (docstring)", ast.get_docstring(ast.parse(f.read()))


class Scanner(unittest.TestCase):
    """The scanner itself, on samples: what it must flag and what it must leave."""

    def test_it_flags_every_old_term(self):
        for sample in ("Next step Decide (ce-pov)", "moves it to Needs decision", "Backlog -> Reject proposed",
                       "take the top of Ready", "Status In progress", "outside Bugs go through the flow",
                       "Outside bugs go through the flow", "moves it to Needs\ndecision", "Status In\n  progress",
                       "Backlog -> Reject\nproposed", "outside Bugs go\nthrough the flow"):
            with self.subTest(sample=sample):
                self.assertEqual(len(old_terms(sample)), 1, sample)

    def test_it_leaves_words_that_only_look_alike(self):
        for sample in ("writes `## Decided` and runs the closing triage", "A ready `## Decision` alone",
                       "the work is in progress", "it needs decision support", "Decided on 03.12.2026"):
            with self.subTest(sample=sample):
                self.assertEqual(old_terms(sample), [], sample)

    def test_an_allowed_mention_passes_and_keeps_the_line_numbers(self):
        text = "Statuses " + ALLOWED[0] + ".\nNext step Decide"
        self.assertEqual([(line, rule) for line, rule, _ in old_terms(text)], [(2, "Decide as a step")])

    def test_every_allowed_mention_is_still_used(self):
        texts = [text for _, text in documents()]
        for phrase in ALLOWED:
            with self.subTest(phrase=phrase[:60]):
                self.assertTrue(any(phrase in text for text in texts), "drop it from ALLOWED")


class Documents(unittest.TestCase):
    def test_no_document_names_the_old_model(self):
        report = [f"{name}:{line}: {rule}: ...{snippet}..." for name, text in documents()
                  for line, rule, snippet in old_terms(text)]
        self.assertEqual(report, [], "\n" + "\n".join(report))

    def test_skill_shows_the_decision_grammar_once_and_it_parses(self):
        with open(SKILL, encoding="utf-8") as f:
            blocks = re.findall(r"^```[^\n]*\n(.*?)^```", f.read(), re.M | re.S)
        examples = [b for b in blocks if re.search(r"^## Decision$", b, re.M)]
        self.assertEqual(len(examples), 1, "SKILL.md shows the `## Decision` grammar as its single example")
        questions, errors = harness.fc.parse_decision(examples[0])
        self.assertEqual(errors, [])
        self.assertTrue(questions)
        self.assertTrue(all(q["kind"] is None for q in questions), "Kind lines belong to triage's blocks only")


if __name__ == "__main__":
    unittest.main()
