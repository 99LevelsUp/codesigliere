"""The candidate search's query builder by search version, and tools/search-recall.py, which measures the search's
recall against a reference list (#8, #39).

Standard library only: python3 -m unittest discover -s tests
"""
import ast
import contextlib
import fcntl
import importlib.util
import io
import json
import os
import re
import unittest
from unittest import mock

import harness
from test_triage_safety import SafetyTest, issue_for_context

t = harness.t
TOOL = os.path.join(harness.ROOT, "tools", "search-recall.py")

LONG_TITLE = "Cockpit battery gauge shows stale level after reconnect"
LONG_BODY = """## What

The battery gauge of the cockpit keeps the level it had before the brick dropped the connection. See
`gauge.refresh()` and https://example.com/docs/gauge for the API: it NOT updates OR redraws until a restart.

## Why

Pilots misjudge the remaining flight time, and the 2026 firmware logs 3 warnings per minute in /var/log/brick.

Source: owner, Telegram 01.12.2026
"""


def queries(title, body="", version=2):
    return t.search_queries({"title": title, "body": body}, version)


def sets(title, body=""):
    """Version 2's short term sets alone (term_sets), which search_queries adds to today's two queries."""
    return t.term_sets({"title": title, "body": body})


def operators(q):
    return re.findall(r"\b(?:OR|AND|NOT)\b", q)


class QueryBuilder(SafetyTest):
    def test_version_2_sends_today_s_queries_first_then_the_term_sets(self):
        # the recall table of 02.12.2026 on #39: today's queries 47/65, the term sets alone 34/65, both 51/65
        today = queries(LONG_TITLE, LONG_BODY, version=1)
        self.assertEqual(len(today), 2)
        self.assertEqual(queries(LONG_TITLE, LONG_BODY),
                         [*today, "cockpit battery gauge shows stale", "keeps brick dropped connection",
                          "see api updates redraws"])

    def test_a_term_set_equal_to_one_of_today_s_queries_is_not_sent_twice(self):
        self.assertEqual(queries("Parser drops comments"), ["Parser drops comments"])
        self.assertEqual(queries("Fix crash", "parser drops comments today"),
                         ["Fix crash", "parser drops comments today", "fix crash parser", "drops comments today"])

    def test_at_most_search_queries_per_repository(self):
        self.assertEqual(t.SEARCH_QUERIES, 5)
        body = " ".join(f"word{c}" for c in "abcdefghijklmnopqrstuvwxyz")
        with mock.patch.object(t, "SEARCH_SETS", 6):
            got = queries("Alpha bravo charlie delta", body)
        self.assertEqual(len(got), t.SEARCH_QUERIES)
        self.assertEqual(got[:2], queries("Alpha bravo charlie delta", body, version=1))

    def test_version_2_carries_no_qualifier_path_operator_code_or_url(self):
        for q in queries(LONG_TITLE + " OR repo:x/y", LONG_BODY + "\nAND NOT -excluded `code span` www.a.b/c"):
            with self.subTest(query=q):
                self.assertNotRegex(q, r"[:/`]")
                self.assertEqual(operators(q), [])
                self.assertNotIn("http", q)
                self.assertNotIn("example", q)
                self.assertNotIn("code span", q)

    def test_a_long_title_and_body_give_two_or_three_sets_of_three_to_five_terms(self):
        sets_ = sets(LONG_TITLE, LONG_BODY)
        self.assertIn(len(sets_), (2, 3))
        for q in sets_:
            with self.subTest(query=q):
                self.assertTrue(3 <= len(q.split()) <= 5, q)

    def test_no_term_set_carries_search_syntax_code_or_urls(self):
        for q in sets(LONG_TITLE + " OR repo:x/y", LONG_BODY + "\nAND NOT -excluded `code span` www.a.b/c"):
            with self.subTest(query=q):
                self.assertNotRegex(q, r"[:/`]")
                self.assertNotRegex(q, r"(?i)\b(or|and|not)\b")
                self.assertNotIn("http", q)
                self.assertNotIn("example", q)
                self.assertNotIn("gauge.refresh", q)
                self.assertNotIn("refresh", q)
                self.assertNotIn("code", q)
                self.assertFalse(any(w.startswith("-") for w in q.split()), q)     # a leading - negates a word

    def test_title_terms_come_first_and_terms_are_unique(self):
        got = sets("Parser drops Parser comments", "The parser drops comments in nested blocks of macro files.")
        self.assertEqual(got[0].split()[:3], ["parser", "drops", "comments"])
        words = " ".join(got).split()
        self.assertEqual(len(words), len(set(words)), got)

    def test_terms_are_case_folded_without_stop_words_short_words_or_numbers(self):
        self.assertEqual(sets("The Parser IS dropping 42 comments in v2 of it since 2026"),
                         ["parser dropping comments since"])

    def test_code_spans_urls_and_a_leading_hyphen_give_no_terms(self):
        self.assertEqual(sets("Parser drops comments", "See `parse_tree()` at https://example.com/path -excluded today"),
                         ["parser drops comments", "see excluded today"])

    def test_a_short_title_only_issue_gives_one_set(self):
        self.assertEqual(sets("Parser drops comments"), ["parser drops comments"])
        self.assertEqual(sets("Fix crash"), ["fix crash"])

    def test_sets_follow_the_terms_in_order(self):
        body = " ".join(f"word{c}" for c in "abcdefghijklmn")
        self.assertEqual(sets("Alpha bravo charlie delta", body),
                         ["alpha bravo charlie delta", "worda wordb wordc wordd", "worde wordf wordg wordh"])

    def test_the_title_s_three_to_five_terms_are_the_first_set(self):
        self.assertEqual(sets("Parser drops comments", "nested blocks macro files"),
                         ["parser drops comments", "nested blocks macro files"])
        self.assertEqual(sets("Alpha bravo charlie delta echo", "foxtrot golf hotel"),
                         ["alpha bravo charlie delta echo", "foxtrot golf hotel"])

    def test_a_title_of_more_than_five_terms_gives_its_first_five(self):
        self.assertEqual(sets("Alpha bravo charlie delta echo foxtrot", "golf hotel india"),
                         ["alpha bravo charlie delta echo", "golf hotel india"])

    def test_a_title_of_fewer_than_three_terms_takes_the_body_s_first_terms(self):
        self.assertEqual(sets("Fix crash", "parser drops comments today"), ["fix crash parser", "drops comments today"])

    def test_a_last_body_set_of_one_or_two_terms_gives_its_first_term_to_the_set_before(self):
        title = "Alpha bravo charlie delta"
        self.assertEqual(sets(title, "echo foxtrot golf hotel india"),
                         ["alpha bravo charlie delta", "echo foxtrot golf hotel india"])
        self.assertEqual(sets(title, "echo foxtrot golf hotel india juliet"),
                         ["alpha bravo charlie delta", "echo foxtrot golf hotel india"])
        self.assertEqual(sets(title, "echo foxtrot golf"), ["alpha bravo charlie delta", "echo foxtrot golf"])

    def test_one_or_two_body_terms_alone_give_no_set(self):
        self.assertEqual(sets("Alpha bravo charlie delta", "echo foxtrot"), ["alpha bravo charlie delta"])

    def test_the_source_line_gives_no_terms(self):
        self.assertEqual(sets("Parser drops comments", "Source: owner, Telegram 01.12.2026"),
                         ["parser drops comments"])

    def test_version_1_gives_today_s_queries(self):
        body = "Some `code` and https://x.y/z: the parser OR lexer drops it.\n" + "word " * 60
        self.assertEqual(queries("Parser: drops / comments", body, version=1),
                         ["Parser drops comments", ("Some and the parser lexer drops it " + "word " * 60)[:200]])
        self.assertEqual(queries("Same text", "Same text", version=1), ["Same text"])
        self.assertEqual(queries("Title only", "", version=1), ["Title only"])


class Search(SafetyTest):
    """find_candidates sends the queries of the switched-on search version to every repository of the project."""

    def search(self, issue, version, fail=None):
        calls = []

        def gh(*args, **kw):
            q = next(a[2:] for a in args if a.startswith("q="))
            calls.append(q)
            if fail and fail(len(calls)):
                raise fail(len(calls))("search/issues failed: HTTP 502: Bad Gateway")
            return json.dumps({"items": []})
        with mock.patch.object(t, "gh", gh), mock.patch.object(t, "SEARCH_VERSION", version, create=True), \
                mock.patch.object(t, "log", lambda msg: None):
            cands, complete = t.find_candidates(issue)
        return calls, complete

    def test_version_2_sends_today_s_queries_and_each_term_set_to_each_repository(self):
        issue = issue_for_context(key="a#1", number=1, title=LONG_TITLE, body=LONG_BODY)
        calls, complete = self.search(issue, 2)
        sets_ = ["cockpit battery gauge shows stale", "keeps brick dropped connection", "see api updates redraws"]
        today = t.search_queries(issue, 1)
        self.assertEqual(calls, [f"is:issue repo:o/{repo} {q}" for repo in ("a", "b") for q in [*today, *sets_]])
        self.assertTrue(complete)

    def test_version_1_sends_today_s_two_queries(self):
        issue = issue_for_context(key="a#1", number=1, title="Parser: drops comments", body="It drops `x` them.")
        calls, complete = self.search(issue, 1)
        self.assertEqual(calls, [f"is:issue repo:o/{repo} {q}" for repo in ("a", "b")
                                 for q in ("Parser drops comments", "It drops them")])

    def test_after_a_failed_search_searching_stops_for_the_rest_of_the_run(self):
        for version in (1, 2):
            with self.subTest(version=version):
                harness.reset()
                t.use_projects([t.Project("o", 1, {"a": {}, "b": {}})])
                issue = issue_for_context(key="a#1", number=1, title=LONG_TITLE, body=LONG_BODY)
                calls, complete = self.search(issue, version, fail=lambda n: t.Outage)
                self.assertEqual((len(calls), complete), (1, False))
                other = issue_for_context(key="a#9", number=9, title="Parser drops comments", body="More words here.")
                calls, complete = self.search(other, version, fail=lambda n: t.Outage)
                self.assertEqual((calls, complete), ([], False))

    def test_the_switch_ships_with_the_term_sets(self):
        # on since 02.12.2026 (owner's decision after 39-R22: version 1 47/65, version 2 51/65)
        self.assertEqual(harness.SHIPPED["SEARCH_VERSION"], 2)



def shipped(name):
    """A module constant as the script ships it: the harness sets SEARCH_INTERVAL_S to 0 for the tests."""
    with open(harness.SCRIPT) as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                names = target.elts if isinstance(target, ast.Tuple) else [target]
                values = node.value.elts if isinstance(target, ast.Tuple) else [node.value]
                for n, v in zip(names, values):
                    if isinstance(n, ast.Name) and n.id == name:
                        return ast.literal_eval(v)
    raise KeyError(name)


class Pace(unittest.TestCase):
    """The search's pace and what it leaves of a round (RUN_BUDGET_S)."""

    def test_searches_are_paced_clear_of_github_s_secondary_limit(self):
        # the recall measurement of 02.12.2026 hit the secondary rate limit twice at 6.5 s; at 20 s, 114 searches ran
        self.assertGreaterEqual(shipped("SEARCH_INTERVAL_S"), 20)

    def test_one_issue_s_searches_past_the_loading_stop_leave_the_first_wave_room(self):
        # loading starts no issue after DEADLINE - MODEL_TIMEOUT_S, and no wave starts after DEADLINE -
        # MIN_MODEL_CALL_S - CALL_MARGIN_S - JUDGE_TIMEOUT_S (model_call_fits): the searches of the last issue,
        # version 2 in a project of two repositories, fit between
        one_issue = shipped("SEARCH_INTERVAL_S") * 2 * shipped("SEARCH_QUERIES")
        wave_room = shipped("MIN_MODEL_CALL_S") + shipped("CALL_MARGIN_S") + shipped("JUDGE_TIMEOUT_S")
        self.assertLess(one_issue, shipped("MODEL_TIMEOUT_S") - wave_room)

def load_tool():
    spec = importlib.util.spec_from_file_location("search_recall", TOOL)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


class RecallTool(unittest.TestCase):
    """tools/search-recall.py on the fake GitHub, whose hybrid search here returns the issues whose title holds every
    word of the query, as GitHub's does (SKILL.md, the hybrid search pitfall)."""

    def setUp(self):
        harness.fresh_data()
        self.addCleanup(harness.fresh_data)
        harness.reset()
        self.addCleanup(harness.reset)
        self.tool = load_tool()
        self.gh = harness.FakeGitHub(repos={"a": {}, "b": {}})
        self.gh.add_issue("a", 1, title="Cockpit battery gauge stale after reconnect",
                          body="The gauge keeps the old level when the brick reconnects over bluetooth.")
        self.gh.add_issue("a", 2, title="Cockpit battery gauge stale reconnect level")
        self.gh.add_issue("b", 3, title="Brick keeps old level reconnects")
        self.gh.add_issue("a", 4, title="Parser drops comments")
        self.gh.add_issue("a", 5, title="Unrelated thing")
        for repo in ("a", "b"):
            self.gh.search[repo] = self.every_word(repo)
        self.config = os.path.join(harness.DATA, "recall-config.json")
        with open(self.config, "w") as f:
            json.dump(self.gh.config(), f)

    def every_word(self, repo):
        def hits(text):
            words = text.casefold().split()
            return [i["number"] for i in self.gh.issues.values()
                    if i["repo"] == repo and words and all(w in i["title"].casefold().split() for w in words)]
        return hits

    def reference(self, text):
        path = os.path.join(harness.DATA, "reference.txt")
        with open(path, "w") as f:
            f.write(text)
        return path

    def run_tool(self, *args):
        out = io.StringIO()
        with mock.patch.object(t, "run", self.gh.run), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = self.tool.main(["--config", self.config, *args], t)
        return code, out.getvalue()

    def searches(self):
        return [next(a[2:] for a in cmd if a.startswith("q=")) for kind, cmd in self.gh.calls if kind == "search"]

    def test_prints_one_table_for_two_sample_pairs(self):
        path = self.reference("# sample pairs\na#1 a#2 b#3\n\na#4 a#5   # a pair the search misses\n")
        code, out = self.run_tool(path)
        self.assertEqual(code, 0)
        rows = [line for line in out.splitlines() if line.startswith("|")]
        ref = t.ref
        self.assertEqual(rows, [
            "| Searched | Expected | Version 1 | Version 2 |",
            "|---|---|---|---|",
            f"| {ref('a#1')} | {ref('a#2')} | no | yes |",
            f"| {ref('a#1')} | {ref('b#3')} | no | yes |",
            f"| {ref('a#4')} | {ref('a#5')} | no | no |",
            "| Recall | | 0/3 | 2/3 |"])
        # every query went to the expected issue's repository, through the script's own search
        self.assertTrue(all(re.match(r"is:issue repo:o/[ab] ", q) for q in self.searches()), self.searches())
        self.assertEqual(len(self.searches()), len(set(self.searches())), "a query was searched twice")

    def test_a_query_is_searched_once_per_repository(self):
        code, out = self.run_tool(self.reference("a#1 a#2\na#1 a#5\n"))
        self.assertIn(f"| {t.ref('a#1')} | {t.ref('a#5')} | no | no |", out)
        self.assertEqual(len(self.searches()), len(set(self.searches())), self.searches())

    def test_a_failed_search_counts_as_failed_never_as_not_found(self):
        # version 2's only query for a#4 is version 1's, so both fail on the same search; a#1's second line comes after
        # the outage and is not searched
        path = self.reference("a#1 a#2\na#4 a#5\na#1 b#3\n")
        self.gh.fail("search", "HTTP 502: Bad Gateway", when=lambda cmd: any("repo:o/a parser" in a.lower() for a in cmd))
        code, out = self.run_tool(path)
        rows = [line for line in out.splitlines() if line.startswith("|")]
        self.assertIn(f"| {t.ref('a#4')} | {t.ref('a#5')} | failed | failed |", rows)
        self.assertIn(f"| {t.ref('a#1')} | {t.ref('b#3')} | not searched | not searched |", rows)
        self.assertIn("| Recall | | 0/1 | 1/1 |", rows)
        self.assertIn("2 failed, 2 not searched", out)
        failed_at = next(i for i, q in enumerate(self.searches()) if "repo:o/a parser" in q.lower())
        self.assertEqual(len(self.searches()), failed_at + 1, "searching went on after the outage")

    def test_holds_the_triage_lock_and_waits_for_no_round(self):
        path = self.reference("a#1 a#2\n")
        os.makedirs(t.HOME, exist_ok=True)
        with open(os.path.join(t.HOME, ".lock"), "w") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            code, out = self.run_tool(path)
        self.assertEqual(code, 1)
        self.assertIn("another run holds the triage lock", out)
        self.assertEqual(self.gh.calls, [])
        seen = []
        real = self.tool.measure

        def measure(*a, **k):
            with open(os.path.join(t.HOME, ".lock"), "w") as probe, self.assertRaises(BlockingIOError):
                fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
            seen.append(True)
            return real(*a, **k)
        with mock.patch.object(self.tool, "measure", measure):
            self.assertEqual(self.run_tool(path)[0], 0)
        self.assertEqual(seen, [True])
        with open(os.path.join(t.HOME, ".lock"), "w") as after:
            fcntl.flock(after, fcntl.LOCK_EX | fcntl.LOCK_NB)      # released when the tool ends

    def test_a_reference_line_outside_the_configuration_is_refused_before_any_search(self):
        for text in ("a#1\n", "x#1 a#2\n", "a#1 a#two\n", "a#1 a#1\n"):
            with self.subTest(reference=text):
                self.gh.calls.clear()
                code, out = self.run_tool(self.reference(text))
                self.assertEqual(code, 2)
                self.assertIn("reference line 1", out)
                self.assertEqual(self.gh.calls, [])

    def test_issue_text_never_reaches_the_output(self):
        code, out = self.run_tool(self.reference("a#1 a#2\n"))
        self.assertNotIn("bluetooth", out)
        self.assertNotIn("Cockpit", out)


if __name__ == "__main__":
    unittest.main()
