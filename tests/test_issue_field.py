"""The flag (bundle #70, unit U3): triage finds each repository's issue field Question and its option Waiting by name,
reads every issue's flag from issueFieldValues and writes it only where the field exists (69-R2, 69-R3).

Standard library only: python3 -m unittest discover -s tests
"""
import json
import os
import re
import time
import types
import unittest
from datetime import datetime, timedelta
from unittest import mock

import harness

t, fc = harness.t, harness.fc
R = harness.full_result


class Tomorrow(datetime):
    """The script's clock a day later (only now() moves)."""

    @classmethod
    def now(cls, tz=None):
        return datetime.now(tz) + timedelta(days=1)


class Base(unittest.TestCase):
    def setUp(self):
        harness.fresh_data()
        self.addCleanup(harness.fresh_data)
        self.addCleanup(t.use_projects, [])
        self.gh = harness.FakeGitHub(repos={"a": {}, "b": {}})
        self.state = {"config_noticed": {}}

    def configure(self):
        """configure() against the fake GitHub, as a round starts, without real back-off sleeps; returns the
        notices."""
        path = os.path.join(harness.DATA, "config-under-test.json")
        with open(path, "w") as f:
            json.dump(self.gh.config(), f)
        harness.reset()
        notices = []
        with mock.patch.object(t, "run", self.gh.run), \
                mock.patch.object(t, "time", types.SimpleNamespace(time=time.time, sleep=lambda s: None)):
            t.configure(path, self.state, notices)
        return notices

    def project(self):
        return t.REPO_PROJECT["a"]


class Lookup(Base):
    """69-R3: the field and its option are looked up per repository, by name, at start."""

    def test_found_by_name_whatever_its_id(self):
        self.gh.issue_fields["a"] = harness.issue_fields("IFSS_other", options={"Later": "IFSSO_x", "Waiting": "IFSSO_y"})
        self.configure()
        self.assertEqual(self.project().question("a"), ("IFSS_other", "IFSSO_y"))
        self.assertEqual(self.project().question("b"), (harness.QUESTION_ID, harness.WAITING_ID))
        self.assertTrue(any(kind == "graphql:ISSUE_FIELDS_Q" for kind, _ in self.gh.calls))

    def test_the_lookup_asks_only_for_what_github_has(self):
        """GitHub refuses id on IssueFieldCommon ("Field 'id' doesn't exist on type 'IssueFieldCommon'", live
        04.12.2026): the query asks for the name there and for the id on the single select only."""
        for name, text in ((name, text) for module in (t, fc) for name, text in vars(module).items()
                           if isinstance(text, str) and "IssueFieldCommon" in text):
            for selection in re.findall(r"IssueFieldCommon\{([^{}]*)\}", text):
                with self.subTest(query=name):
                    self.assertNotIn("id", selection.split())
        self.assertIn("... on IssueFieldCommon{name} ... on IssueFieldSingleSelect{id options{id name}}",
                      " ".join(t.ISSUE_FIELDS_Q.split()))

    def test_the_id_comes_from_the_single_select(self):
        """As GitHub answers the lookup: only the single select carries an id, a text field only its name."""
        nodes = [{"name": "Bundle"}, {"name": "Question", "id": "F", "options": [{"id": "O", "name": "Waiting"}]}]
        self.assertEqual(t.question_ids(nodes), ("F", "O"))
        self.assertIsNone(t.question_ids([{"name": "Question"}]))     # a text field of that name

    def test_ids_are_never_hard_coded(self):
        with open(harness.SCRIPT) as f:
            script = f.read()
        self.assertNotRegex(script, r"IFSS")

    def test_a_missing_field_or_option_skips_only_the_flag(self):
        for fields in ([], [{"id": "IFT_bundle", "name": "Bundle"}],
                       harness.issue_fields(options={}), harness.issue_fields(options={"Later": "IFSSO_x"}),
                       [{"id": "IFT_q", "name": "Question"}]):        # a text field of that name
            with self.subTest(fields=fields):
                self.gh.issue_fields["b"] = fields
                self.state = {"config_noticed": {}}
                self.configure()
                self.assertEqual([str(p) for p in t.PROJECTS], ["o/projects/1"])     # the project still runs
                self.assertIsNone(self.project().question("b"))
                self.assertIsNotNone(self.project().question("a"))

    def test_a_project_built_without_discovery_has_no_field(self):
        self.assertIsNone(t.Project("o", 1, {"a": {}}).question("a"))

    def test_an_error_of_the_lookup_is_not_a_missing_field(self):
        self.gh.fail("graphql:ISSUE_FIELDS_Q", "HTTP 502: Bad Gateway")
        with self.assertRaises(t.Outage):
            self.configure()


class Notice(Base):
    """69-R3 and KTD6: the chat line names a repository without the field once a day; the others go on."""

    def test_once_a_day_and_silent_when_present(self):
        self.gh.issue_fields["b"] = []
        notices = self.configure()
        self.assertEqual(len(notices), 1)
        self.assertIn("o/b", notices[0])
        self.assertIn("Question", notices[0])
        self.assertNotIn("o/a", notices[0])
        self.assertEqual(self.configure(), [])                         # the same day: silent
        with mock.patch.object(t, "datetime", Tomorrow):
            self.assertEqual(len(self.configure()), 1)                 # the next day: once more
        self.gh.issue_fields["b"] = harness.issue_fields()
        self.assertEqual(self.configure(), [])
        self.assertEqual(self.state["config_noticed"], {})             # fixed: forgotten

    def test_no_notice_where_every_repository_has_it(self):
        self.assertEqual(self.configure(), [])
        self.assertEqual(self.state["config_noticed"], {})


class RoundWithoutTheField(unittest.TestCase):
    """A whole round: the repository without the field is triaged like the other, without any flag write."""

    def test_both_repositories_are_triaged_and_the_owner_hears_once(self):
        harness.fresh_data()
        self.addCleanup(harness.fresh_data)
        gh = harness.FakeGitHub(repos={"a": {}, "b": {}})
        gh.issue_fields["b"] = []
        model = harness.FakeModel()
        gh.add_issue("a", 1, title="Parser drops comments", body="The parser drops comments.")
        gh.add_issue("b", 1, title="Lexer drops tabs", body="The lexer drops tabs.")
        model.results["a#1"] = R()
        model.results["b#1"] = R()
        r = harness.run_round(gh, model)
        self.assertEqual(r.code, 0)
        for key in ("a#1", "b#1"):
            self.assertIn(("comment+", key, "triage"), r.writes)
            self.assertEqual(gh.fields(key)["Next step"], "Brainstorm")
        self.assertFalse([w for w in r.writes if w[0] == "flag"])
        self.assertEqual(len(re.findall(r"issue field Question", r.report)), 1, r.report)
        self.assertIn("o/b", r.report)
        again = harness.run_round(gh, model)
        self.assertNotIn("Question", again.report)


class Read(Base):
    """69-R2: the flag is read from the issue's issueFieldValues: True, False, or None where the field is missing."""

    def setUp(self):
        super().setUp()
        self.gh.issue_fields["b"] = []
        self.gh.add_issue("a", 1, flag=True, fields={"Status": "Backlog"})
        self.gh.add_issue("a", 2, fields={"Status": "Backlog"})
        self.gh.add_issue("b", 1, fields={"Status": "Backlog"})
        self.configure()

    def test_the_queries_read_the_issue_s_field_values(self):
        for name in ("LIST_Q", "ISSUE_Q_FULL", "ISSUE_Q_LEAN"):
            query = getattr(t, name)
            with self.subTest(query=name):
                self.assertEqual(query.count(fc.FIELD_VALUES), 1)
                # on the issue node itself (next to its timelineItems), not on its parent, sub-issues or items
                self.assertRegex(query, r"timelineItems\(itemTypes:\[REOPENED_EVENT\]\)\{totalCount\}\s*"
                                 + re.escape(fc.FIELD_VALUES))

    def test_index_and_issue_carry_the_flag(self):
        with mock.patch.object(t, "run", self.gh.run):
            index, _ = t.list_index()
            loaded = {f"{repo}#{n}": t.load_issue(repo, n)["flag"] for repo, n in (("a", 1), ("a", 2), ("b", 1))}
            lean = t.load_issue("a", 1, lean=True)["flag"]
        self.assertEqual({k: index[k]["flag"] for k in ("a#1", "a#2", "b#1")},
                         {"a#1": True, "a#2": False, "b#1": None})
        self.assertEqual(loaded, {"a#1": True, "a#2": False, "b#1": None})
        self.assertIs(lean, True)

    def test_a_hand_cleared_flag_reads_false(self):
        self.gh.flag_by_hand("a#1", False)
        with mock.patch.object(t, "run", self.gh.run):
            self.assertIs(t.load_issue("a", 1)["flag"], False)
        self.assertEqual([e["type"] for e in self.gh.issue("a#1")["timeline"]], ["IssueFieldRemovedEvent"])


class Write(Base):
    """69-R2: the flag is written through the contract's verified mutations with the ids found by name; never where
    the repository has no field (69-R3); a dry run plans the write."""

    def setUp(self):
        super().setUp()
        self.gh.issue_fields["a"] = harness.issue_fields("IFSS_found", "IFSSO_found")
        self.gh.issue_fields["b"] = []
        self.gh.add_issue("a", 1, fields={"Status": "Backlog"})
        self.gh.add_issue("b", 1, fields={"Status": "Backlog"})
        self.configure()

    def load(self, key):
        repo, _, n = key.partition("#")
        with mock.patch.object(t, "run", self.gh.run):
            return t.load_issue(repo, int(n))

    def write(self, fn, issue, dry=False):
        changes, start = [], len(self.gh.calls)
        with mock.patch.object(t, "run", self.gh.run):
            done = fn(issue, dry, changes)
        return done, changes, self.gh.calls[start:]

    def test_set_and_clear_use_the_verified_mutations(self):
        issue = self.load("a#1")
        done, changes, calls = self.write(t.set_flag, issue)
        self.assertTrue(done)
        self.assertEqual([kind for kind, _ in calls], ["mutation:setIssueFieldValue"])
        cmd = calls[0][1]
        self.assertIn(f"query={fc.SET_FLAG}", cmd)
        self.assertIn("singleSelectOptionId:$option", fc.SET_FLAG)
        for arg in ("issue=I-a-1", "field=IFSS_found", "option=IFSSO_found"):
            self.assertIn(arg, cmd)
        self.assertIs(issue["flag"], True)
        self.assertTrue(self.gh.issue("a#1")["flag"])
        self.assertEqual(len(changes), 1)
        self.assertIn("flag", changes[0])

        done, changes, calls = self.write(t.clear_flag, issue)
        self.assertTrue(done)
        self.assertEqual([kind for kind, _ in calls], ["mutation:deleteIssueFieldValue"])
        self.assertIn(f"query={fc.CLEAR_FLAG}", calls[0][1])
        self.assertIn("deleteIssueFieldValue(input:{issueId:$issue,fieldId:$field})", fc.CLEAR_FLAG)
        self.assertIs(issue["flag"], False)
        self.assertFalse(self.gh.issue("a#1")["flag"])
        self.assertEqual([e["type"] for e in self.gh.issue("a#1")["timeline"]],
                         ["IssueFieldAddedEvent", "IssueFieldRemovedEvent"])
        self.assertEqual(self.gh.writes, [("flag", "a#1", True), ("flag", "a#1", False)])

    def test_no_write_without_the_field(self):
        issue = self.load("b#1")
        for fn in (t.set_flag, t.clear_flag):
            for dry in (False, True):
                with self.subTest(fn=fn.__name__, dry=dry):
                    self.assertEqual(self.write(fn, issue, dry), (False, [], []))
        self.assertIsNone(issue["flag"])
        self.assertEqual(self.gh.writes, [])

    def test_a_dry_run_plans_the_write(self):
        issue = self.load("a#1")
        done, changes, calls = self.write(t.set_flag, issue, dry=True)
        self.assertEqual((done, calls), (True, []))
        self.assertEqual(len(changes), 1)
        self.assertEqual(self.gh.writes, [])

    def test_an_error_payload_raises(self):
        issue = self.load("a#1")
        self.gh.fail("mutation:setIssueFieldValue", "GraphQL: Field Question is not available for this issue type")
        with self.assertRaises(RuntimeError):
            self.write(t.set_flag, issue)
        self.assertIs(issue["flag"], False)

    def test_status_and_next_step_stay(self):
        issue = self.load("a#1")
        before = self.gh.fields("a#1")
        self.write(t.set_flag, issue)
        self.write(t.clear_flag, issue)
        self.assertEqual(self.gh.fields("a#1"), before)


if __name__ == "__main__":
    unittest.main()
