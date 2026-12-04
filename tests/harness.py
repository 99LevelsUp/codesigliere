"""Loads the triage script once for every test file, so that no test can reach live data, a real
process or real time. Not a test module itself (no test_ prefix).

Import it as `import harness` and use `harness.t`; call `harness.reset()` before a test that depends
on the module's per-run globals. Whole rounds: build a FakeGitHub and a FakeModel, then run_round().
"""
import atexit
import collections
import contextlib
import copy
import gc
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
from datetime import datetime
from unittest import mock
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "roadmap-issue-flow", "scripts", "issue-triage.py")
CONTRACT = os.path.join(ROOT, "skills", "roadmap-issue-flow", "scripts", "flow_contract.py")
MIGRATION = os.path.join(ROOT, "tools", "migrate-status-model.py")

# every path constant of the script; a new one must be added here (a test scans for forgotten ones)
PATHS = ("HOME", "CONFIG", "MIRRORS", "CONTEXT", "LEDGER", "STATE", "LOG", "MODEL_STATS")

# the shared park contract, registered under its import name before the script loads: the script's loader reuses a
# registered copy, so the script and the tests share this one (the contract has no paths to redirect)
_contract_spec = importlib.util.spec_from_file_location("flow_contract", CONTRACT)
assert _contract_spec and _contract_spec.loader
fc = importlib.util.module_from_spec(_contract_spec)
sys.modules["flow_contract"] = fc
_contract_spec.loader.exec_module(fc)

_spec = importlib.util.spec_from_file_location("issue_triage", SCRIPT)
assert _spec and _spec.loader
t = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t)

LIVE_DATA = os.path.expanduser("~/.hermes/data")
DATA = tempfile.mkdtemp(prefix="triage-test-")
atexit.register(shutil.rmtree, DATA, True)
if (DATA + os.sep).startswith(LIVE_DATA + os.sep):
    raise RuntimeError(f"the temporary directory {DATA} lies inside the live data {LIVE_DATA}")


def redirect(path):
    """path under ~/.hermes/data, mapped to the same place under DATA; anything else is refused."""
    if not path.startswith(LIVE_DATA + os.sep):
        raise ValueError(f"{path} is not under {LIVE_DATA}; redirect it explicitly")
    return DATA + path[len(LIVE_DATA):]


for _name in PATHS:
    setattr(t, _name, redirect(getattr(t, _name)))
os.makedirs(t.HOME)
# the default argument was bound to the live path when the function was defined
t.load_config.__defaults__ = (t.CONFIG,)

# the switches as the script ships them, before the pin below (a test checks them)
SHIPPED = {name: getattr(t, name) for name in ("DUPLICATE_CHECK", "MARK_DUPLICATES", "SEARCH_VERSION")}
# the duplicate check is off unless a test switches it on, as test_duplicates.DuplicateTest does: while it is on, full
# triage runs the judge and every round runs the backfill, which tests of the other parts of a round do not expect
t.DUPLICATE_CHECK = False
# the search is version 1 unless a test switches it: a fresh state records version 1, so a shipped version 2 would
# clear every relations mark in each test's first round (the one-time re-check), which other tests do not expect
t.SEARCH_VERSION = 1


class ExternalCall(BaseException):
    """A test reached a real process (gh, git or claude); fake run, gh, gql or ask_model instead.
    Not an Exception, so the script's `except Exception` cannot swallow it inside a whole round."""


def _refuse(cmd, **kwargs):
    raise ExternalCall(f"a test tried to run {' '.join(map(str, cmd[:2]))}")


# both process sites of the script, run() for gh and git and ask_model() for claude, go through this
t.subprocess = types.SimpleNamespace(run=_refuse, TimeoutExpired=subprocess.TimeoutExpired)


_migration = []
# queries of other tools that FakeGitHub answers: query text -> (name for the call log, FakeGitHub method)
EXTRA_QUERIES = {}


def load_migration():
    """The migration tool (tools/migrate-status-model.py) bound to this harness's triage script and contract, never a
    copy with live paths, and with its report directory redirected; loaded once."""
    if not _migration:
        spec = importlib.util.spec_from_file_location("migrate_status_model", MIGRATION)
        assert spec and spec.loader
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        m.bind(t, fc)
        m.DIR = redirect(m.DIR)
        EXTRA_QUERIES.update({m.OPTIONS_Q: ("OPTIONS_Q", "_options_q"), m.ITEMS_Q: ("ITEMS_Q", "_board_items"),
                              fc.FLAG_EVENTS_Q: ("FLAG_EVENTS_Q", "_flag_events")})
        _migration.append(m)
    return _migration[0]


def reset():
    """Restore the module's per-run globals: run budget, search pacing and caches, project registry."""
    t.DEADLINE = time.time() + t.RUN_BUDGET_S
    t.SEARCH_INTERVAL_S = 0
    t._last_search[:] = [0.0]
    t._search_down[:] = [False]
    t._repo_labels.clear()
    t.use_projects([])
    os.makedirs(t.HOME, exist_ok=True)


def fresh_data():
    """Empty the test data directory (ledger, state, lock, previews, mirrors) and recreate HOME."""
    for name in os.listdir(DATA):
        path = os.path.join(DATA, name)
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.unlink(path)
    os.makedirs(t.HOME)


# whole rounds: a fake GitHub (gh and git behind run()) and a fake model behind ask_model()

class UnknownCall(BaseException):
    """The script made a call the fake does not know, or one that GitHub would answer with a side effect the
    script must never cause. Not an Exception, so the script's `except Exception` cannot swallow it."""


STATUS = ("Backlog", "Analyzed", "Planned", "Done")
NEXT_STEPS = ("Ideate", "Brainstorm", "Debug", "Reject", "Triage", "Done")
PRIORITIES = ("P1 now", "P2 next", "P3 later", "P4 doubtful")     # the real boards' names
REPO_LABELS = ("bug", "documentation", "duplicate", "enhancement", "good first issue", "help wanted", "invalid",
               "question", "wontfix", "security", "needs-prototype", "needs-bakeoff")
COMMENTS_JQ = ".[] | {id, body, author_association, login: .user.login} | @json"
MUTATION_RE = re.compile(r"\s*mutation\([^)]*\)\{(\w+)\(")
# the ids of the user-level issue field Question and its option Waiting as the owner created them (doc :24); only test
# data: the script finds both by name (69-R3)
QUESTION_ID, WAITING_ID = "IFSS_kgDOAwdjZQ", "IFSSO_kgDOBU3JVQ"


def issue_fields(field_id=QUESTION_ID, option_id=WAITING_ID, options=None):
    """A repository's issue fields as GitHub answers the script's lookup: the text field Bundle (its name only) and the
    single select Question with its id and options (options: names to ids; default Waiting only)."""
    options = {"Waiting": option_id} if options is None else options
    return [{"name": "Bundle"},
            {"id": field_id, "name": "Question", "options": [{"id": i, "name": n} for n, i in options.items()]}]


def comment(body, author=None, association="OWNER"):
    """A comment for FakeGitHub.add_issue; author defaults to the repository owner."""
    return dict(body=body, author=author, association=association)


def pick(repo, number, reason):
    """One entry of the model's related list."""
    return {"repo": repo, "issue": number, "reason": reason}


def full_result(**kw):
    r = dict(summary="What the issue asks for.", current_state="Nothing exists yet.", prior_decisions=[],
             minutes=60, estimate_basis="One small change with tests.", type="Task", type_reason="Tooling.",
             labels_add=[], labels_remove=[], labels_reason="None needed.", next_step="Brainstorm",
             next_step_reason="One concrete problem.", priority="P3", priority_basis="nature", priority_trigger="",
             priority_reason="Tooling that blocks no other issue.", alternatives=[], problem_count=1, problems=[],
             related=[], evidence=[], open_questions=[])
    r.update(kw)
    return r


def closed_result(**kw):
    r = dict(summary="What the issue was about.", outcome="Fixed.", type="Task", type_reason="Tooling.", related=[])
    r.update(kw)
    return r


def relations_result(*picks):
    return dict(related=list(picks))


def mark_kind(body):
    if t.is_duplicate_marking(body):
        return "marking"
    for name, mark in (("triage", t.TRIAGE_MARK), ("closed", t.CLOSED_MARK), ("estimates", t.ESTIMATES_MARK)):
        if body.startswith(mark):
            return name
    return "marker" if body.startswith(t.MARK_PREFIX) else "plain"


class FakeGitHub:
    """An in-memory GitHub of projects, repositories and issues. `run` stands in for the script's run(): it
    answers gh (GraphQL queries recognised by their text, mutations by name, REST calls by method and path,
    project item edits, repo clone) and git (mirror sync, canned log lines) from this state, and fails loudly
    on anything else. Every write is appended to `writes` in order and bumps the issue's updated_at; an edited
    comment also gets its own updated stamp. What people do between rounds goes through edit_issue, add_comment
    and edit_comment; strategy holds each repository's commits that touched STRATEGY.md (oldest first) and
    milestones its open milestones' titles. issue_fields holds each repository's issue fields (issue_fields() by
    default; [] = the owner has not created Question there); an issue's flag is set and cleared by the script's
    mutations or by a person (flag_by_hand), and each change appends an event to the issue's timeline."""

    def __init__(self, repos=None, owner="o", number=1):
        self.projects, self.owners, self.issues = [], {}, {}
        self.labels, self.search, self.git_log = {}, {}, {}
        self.strategy, self.milestones, self.issue_fields = {}, {}, {}
        self.writes, self.calls, self.faults = [], [], []
        self._clock, self._comment_id = 0, 100
        # reads of the flag's timeline events that miss a new event: GitHub records it a moment after the mutation
        # returns (seen live on 04.12.2026, ev3-cockpit#51)
        self.timeline_lag = 0
        if repos:
            self.add_project(owner, number, repos)

    # building the state

    def add_project(self, owner, number, repos, options=None):
        """A project of repos; options replaces the option names of single-select fields (an old-shape board:
        {"Status": (...), "Next step": (...)}). Every option has the color GRAY and an empty description unless a
        test sets p["attrs"][option id]."""
        products = sorted({c["product"] for c in repos.values() if c.get("product")} | {"Other"})
        options = {"Status": STATUS, "Next step": NEXT_STEPS, "Priority": PRIORITIES, "Product": products,
                   **(options or {})}
        names = ("Status", "Estimate", "Next step", "Priority", "Product", "Title")
        p = dict(owner=owner, number=number, repos=repos, id=f"PVT-{owner}-{number}",
                 fields={n: f"F-{number}-{n}" for n in names},
                 options={f: {o: f"O-{number}-{f}-{o}" for o in opts} for f, opts in options.items()})
        p["attrs"] = {oid: {"color": "GRAY", "description": ""} for opts in p["options"].values()
                      for oid in opts.values()}
        self.projects.append(p)
        for repo in repos:
            self.add_repo(owner, repo)
        return p

    def add_repo(self, owner, repo):
        """A repository; one that is not in a project acts as a foreign repository."""
        self.owners[repo] = owner
        self.labels.setdefault(repo, set(REPO_LABELS))
        self.issue_fields.setdefault(repo, issue_fields())

    def add_issue(self, repo, number, title=None, body="", state="OPEN", reason=None, author=None,
                  association="OWNER", type=None, milestone=None, labels=(), comments=(), fields=None,
                  parent=None, related=(), reopened=0, project=None, flag=False):
        """An issue; fields (a dict, possibly empty) puts it on the project board with those values; flag True: it
        carries the flag (the field Question set to Waiting)."""
        key = t.issue_key(repo, number)
        stamp = self._tick()
        issue = dict(key=key, repo=repo, number=number, id=f"I-{repo}-{number}", title=title or f"Issue {number}",
                     body=body, state=state, reason=reason, closed_at="2026-11-02T10:00:00Z" if state == "CLOSED"
                     else None, author=author or self.owners[repo], association=association, type=type,
                     milestone=milestone, labels=list(labels), comments=[], subs=[], parent=parent,
                     related=set(related), reopened=reopened, items={}, created_at=stamp, updated_at=stamp,
                     flag=flag, timeline=[])
        self.issues[key] = issue
        for c in comments:
            self._add_comment(issue, c["body"], c["author"] or self.owners[repo], c["association"])
        if parent:
            self.issues[parent]["subs"].append(key)
        for other in related:
            self.issues[other]["related"].add(key)
        if fields is not None:
            p = project or self.projects[0]
            issue["items"][p["id"]] = dict(id=f"PVTI-{repo}-{number}-{p['number']}", fields=dict(fields),
                                           stamps=dict.fromkeys(fields, stamp))
        return issue

    def config(self):
        return {"projects": [dict(owner=p["owner"], number=p["number"], repos=p["repos"]) for p in self.projects]}

    # what people do between rounds; GitHub bumps the issue's updated_at for each

    def edit_issue(self, key, **changes):
        """Change the title, body or milestone of an issue as a person would."""
        if not set(changes) <= {"title", "body", "milestone"}:
            raise ValueError(f"edit_issue changes only title, body and milestone, not {sorted(changes)}")
        issue = self.issues[key]
        issue.update(changes)
        issue["updated_at"] = self._tick()

    def add_comment(self, key, body, author=None, association="OWNER"):
        """A new comment on an issue; author defaults to the repository owner."""
        issue = self.issues[key]
        issue["updated_at"] = self._add_comment(issue, body, author or self.owners[issue["repo"]], association)["updated"]

    def edit_comment(self, key, body, index=-1, bump_issue=True):
        """Edit a comment of an issue (the newest by default). bump_issue False: the issue's own updated_at stays,
        as it might on GitHub, and only the comment's stamp moves."""
        issue = self.issues[key]
        c = issue["comments"][index]
        c.update(body=body, updated=self._tick())
        if bump_issue:
            issue["updated_at"] = c["updated"]

    def flag_by_hand(self, key, on, actor=None, bump_issue=True):
        """A person sets (on True) or clears the flag of an issue in the UI; GitHub bumps the issue's updated_at.
        bump_issue False: its updated_at stays, as it might on GitHub (not verified), and only the flag changes."""
        issue = self.issues[key]
        stamp = self._flag(issue, on, actor or self.owners[issue["repo"]])
        if bump_issue:
            issue["updated_at"] = stamp

    def now(self):
        """The fake's clock as an aware datetime, a tick later than every stamp before it (for the script's utc_now,
        so a decision stamp and the comments around it are ordered as written)."""
        return datetime.fromisoformat(self._tick().replace("Z", "+00:00"))

    def board_edit(self, key, field, value, timed=True):
        """A person sets a project field on the board (the issue's own updated_at stays). timed False: GitHub gives no
        updatedAt for the value."""
        item = self.issues[key]["items"][self.projects[0]["id"]]
        item["fields"][field] = value
        item["stamps"][field] = self._tick() if timed else None

    def commit_strategy(self, repo):
        """A new commit that touches STRATEGY.md in repo; returns its sha."""
        shas = self.strategy.setdefault(repo, [])
        shas.append(f"{len(shas) + 1:040x}")
        return shas[-1]

    def fail(self, kind, detail, times=None, when=None):
        """Make calls of kind (see _route) fail as run() does, with detail as gh's error text; times None =
        always; when(cmd) narrows the calls."""
        self.faults.append(dict(kind=kind, detail=detail, times=times, when=when))

    # reading the state in tests

    @property
    def project_id(self):
        return self.projects[0]["id"]

    def field_id(self, name):
        return self.projects[0]["fields"][name]

    def option_id(self, field, name):
        return self.projects[0]["options"][field][name]

    def issue(self, key):
        return self.issues[key]

    def fields(self, key, project=None):
        item = self.issues[key]["items"].get((project or self.projects[0])["id"])
        return dict(item["fields"]) if item else {}

    def comment(self, key, mark):
        """Body of the newest comment of key that starts with mark, or None."""
        found = [c["body"] for c in self.issues[key]["comments"] if c["body"].startswith(mark)]
        return found[-1] if found else None

    # internals

    def _tick(self):
        self._clock += 1
        return f"2026-11-01T{self._clock // 3600:02d}:{self._clock // 60 % 60:02d}:{self._clock % 60:02d}Z"

    def _write(self, issue, *entry):
        self.writes.append((entry[0], issue["key"], *entry[1:]))
        issue["updated_at"] = self._tick()

    def _add_comment(self, issue, body, author, association):
        self._comment_id += 1
        stamp = self._tick()
        c = dict(id=self._comment_id, author=author, association=association, body=body, created=stamp, updated=stamp)
        issue["comments"].append(c)
        return c

    def _flag(self, issue, on, actor):
        """Sets or clears the issue's flag and appends the timeline event GitHub records; returns its time."""
        stamp = self._tick()
        issue["flag"] = on
        issue["timeline"].append(dict(type="IssueFieldAddedEvent" if on else "IssueFieldRemovedEvent",
                                      field="Question", value="Waiting" if on else None, actor=actor, at=stamp,
                                      id=f"IFE-{issue['key']}-{len(issue['timeline']) + 1}", hidden=self.timeline_lag))
        return stamp

    def question_ids(self, repo):
        """(field id, option id) of Question and its option Waiting in repo, or None where either is missing."""
        field = next((f for f in self.issue_fields.get(repo, ()) if f["name"] == "Question"), None)
        option = next((o["id"] for o in (field or {}).get("options", ()) if o["name"] == "Waiting"), None)
        return (field["id"], option) if option else None

    def _failure(self, cmd, detail):
        label = " ".join(cmd[:3])
        return (t.Outage if t.looks_like_outage(detail) else RuntimeError)(f"{label} failed: {detail}")

    def _repo_of(self, owner, repo, cmd):
        if self.owners.get(repo) != owner:
            raise self._failure(cmd, "HTTP 404: Not Found")
        return repo

    def _by_id(self, node_id, cmd):
        for issue in self.issues.values():
            if issue["id"] == node_id:
                return issue
        raise self._failure(cmd, f"GraphQL: Could not resolve to a node with the global id of '{node_id}'")

    def _project_by_id(self, pid):
        for p in self.projects:
            if p["id"] == pid:
                return p
        raise UnknownCall(f"unknown project id {pid}")

    def _field_name(self, p, fid):
        for name, i in p["fields"].items():
            if i == fid:
                return name
        raise UnknownCall(f"unknown field id {fid} in {p['id']}")

    def _item_issue(self, p, item_id):
        for issue in self.issues.values():
            if issue["items"].get(p["id"], {}).get("id") == item_id:
                return issue
        raise UnknownCall(f"unknown item id {item_id} in {p['id']}")

    def run(self, cmd, timeout=120):
        cmd = list(cmd)
        kind, answer = self._route(cmd)
        self.calls.append((kind, cmd))
        for f in self.faults:
            if f["kind"] == kind and f["times"] != 0 and (f["when"] is None or f["when"](cmd)):
                if f["times"] is not None:
                    f["times"] -= 1
                raise self._failure(cmd, f["detail"])
        return answer()

    def _route(self, cmd):
        """(kind, answer) for a command, or UnknownCall."""
        if cmd[:3] == ["gh", "api", "graphql"]:
            return self._graphql(cmd)
        if cmd[:2] == ["gh", "api"]:
            return self._rest(cmd)
        if cmd[:3] == ["gh", "project", "item-edit"]:
            return "item-edit", lambda: self._item_edit(cmd)
        if cmd[:3] == ["gh", "repo", "clone"] and cmd[5:] == ["--", "-q", "-c", "core.symlinks=false"]:
            return "clone", lambda: self._clone(cmd)
        if cmd[:2] == ["git", "-C"] and len(cmd) > 3:
            return self._git(cmd)
        raise UnknownCall(f"unknown command {cmd[:4]}")

    # GraphQL

    def _graphql(self, cmd):
        args, variables, query = cmd[3:], {}, None
        if len(args) % 2:
            raise UnknownCall(f"odd GraphQL arguments {args}")
        for flag, pair in zip(args[::2], args[1::2]):
            k, _, v = pair.partition("=")
            if flag not in ("-f", "-F"):
                raise UnknownCall(f"unknown GraphQL flag {flag}")
            if k == "query":
                query = v
            else:
                variables[k] = int(v) if flag == "-F" else v
        queries = {t.LIST_Q: self._list, t.ISSUE_Q_FULL: lambda v: self._issue_q(v, True),
                   t.ISSUE_Q_LEAN: lambda v: self._issue_q(v, False), t.BRIEF_Q: self._brief,
                   t.DISCOVER_Q: self._discover, t.TYPES_Q: self._types, t.ISSUE_FIELDS_Q: self._issue_fields}
        names = {t.LIST_Q: "LIST_Q", t.ISSUE_Q_FULL: "ISSUE_Q_FULL", t.ISSUE_Q_LEAN: "ISSUE_Q_LEAN",
                 t.BRIEF_Q: "BRIEF_Q", t.DISCOVER_Q: "DISCOVER_Q", t.TYPES_Q: "TYPES_Q",
                 t.ISSUE_FIELDS_Q: "ISSUE_FIELDS_Q"}
        for text, (name, method) in EXTRA_QUERIES.items():
            queries[text], names[text] = getattr(self, method), name
        if query in queries:
            handler, kind = queries[query], f"graphql:{names[query]}"
        else:
            m = MUTATION_RE.match(query or "")
            handler = m and getattr(self, f"_m_{m.group(1)}", None)
            if not handler:
                raise UnknownCall(f"unknown GraphQL {str(query)[:80]!r}")
            kind = f"mutation:{m.group(1)}"
        return kind, lambda: json.dumps({"data": handler(variables, cmd) if kind.startswith("mutation")
                                         else handler(variables)})

    def _not_found(self, what):
        raise RuntimeError(f"gh api graphql failed: GraphQL: Could not resolve to {what}")

    def _repo_nwo(self, repo):
        return {"nameWithOwner": f"{self.owners[repo]}/{repo}"}

    def _project_items(self, issue):
        def single(f, name):
            return {"name": f[name]} if name in f else None

        def timed(item, name):          # the query asks for the Priority value's updatedAt
            value = single(item["fields"], name)
            stamp = item.get("stamps", {}).get(name)
            return value and (dict(value, updatedAt=stamp) if stamp else value)
        nodes = [{"id": item["id"], "project": {"id": pid},
                  "est": {"number": item["fields"]["Estimate"]} if "Estimate" in item["fields"] else None,
                  "next": single(item["fields"], "Next step"), "status": single(item["fields"], "Status"),
                  "priority": timed(item, "Priority"), "product": single(item["fields"], "Product")}
                 for pid, item in issue["items"].items()]
        return {"nodes": nodes}

    @staticmethod
    def _field_values(issue):
        """The issue's issueFieldValues as the script's fragment reads them."""
        return {"nodes": [{"name": "Waiting", "field": {"name": "Question"}}] if issue["flag"] else []}

    def _repo_issues(self, owner, repo):
        if self.owners.get(repo) != owner:
            self._not_found(f"a Repository with the name '{owner}/{repo}'.")
        return sorted((i for i in self.issues.values() if i["repo"] == repo), key=lambda i: i["number"])

    def _list(self, v):
        issues = self._repo_issues(v["owner"], v["repo"])
        start = int(v.get("after", 0))
        page = issues[start:start + 100]
        nodes = [{"number": i["number"], "title": i["title"], "state": i["state"], "stateReason": i["reason"],
                  "authorAssociation": i["association"], "updatedAt": i["updated_at"],
                  "milestone": {"title": i["milestone"]} if i["milestone"] else None,
                  "comments": {"nodes": [{"updatedAt": c["updated"]} for c in i["comments"][-30:]]},
                  "timelineItems": {"totalCount": i["reopened"]}, "issueFieldValues": self._field_values(i),
                  "subIssues": {"totalCount": len(i["subs"]), "nodes": [
                      {"number": self.issues[s]["number"], "repository": self._repo_nwo(self.issues[s]["repo"])}
                      for s in i["subs"]]},
                  "projectItems": self._project_items(i)} for i in page]
        more = start + 100 < len(issues)
        return {"repository": {
            "milestones": {"nodes": [{"title": m} for m in self.milestones.get(v["repo"], [])]},
            "issues": {"pageInfo": {"hasNextPage": more, "endCursor": str(start + 100)}, "nodes": nodes}}}

    def _find(self, v):
        self._repo_issues(v["owner"], v["repo"])
        return self.issues.get(t.issue_key(v["repo"], v["n"]))

    def _issue_q(self, v, full):
        i = self._find(v)
        if not i:
            self._not_found(f"an Issue with the number of {v['n']}. (repository.issue)")
        parent = None
        if i["parent"]:
            pi = self.issues[i["parent"]]
            parent = {"number": pi["number"], "title": pi["title"], "repository": self._repo_nwo(pi["repo"])}
            if full:
                parent["subIssues"] = {"nodes": [
                    {"id": s["id"], "number": s["number"], "title": s["title"], "state": s["state"],
                     "body": s["body"], "authorAssociation": s["association"], "repository": self._repo_nwo(s["repo"])}
                    for s in map(self.issues.get, pi["subs"])]}
        comments = i["comments"][-100:]
        related = sorted(i["related"])
        return {"repository": {"issue": {
            "id": i["id"], "number": i["number"], "title": i["title"], "body": i["body"], "state": i["state"],
            "stateReason": i["reason"], "closedAt": i["closed_at"], "updatedAt": i["updated_at"],
            "authorAssociation": i["association"],
            "author": {"login": i["author"]}, "issueType": {"name": i["type"]} if i["type"] else None,
            "milestone": {"title": i["milestone"]} if i["milestone"] else None,
            "labels": {"nodes": [{"name": n} for n in i["labels"]]},
            "timelineItems": {"totalCount": i["reopened"]}, "parent": parent,
            "issueFieldValues": self._field_values(i),
            "subIssues": {"totalCount": len(i["subs"]), "nodes": [
                {"number": s["number"], "title": s["title"], "state": s["state"],
                 "repository": self._repo_nwo(s["repo"])} for s in map(self.issues.get, i["subs"])]},
            "relatesTo": {"totalCount": len(related), "nodes": [
                {"number": self.issues[k]["number"], "repository": self._repo_nwo(self.issues[k]["repo"])}
                for k in related]},
            "comments": {"totalCount": len(i["comments"]), "nodes": [
                {"author": {"login": c["author"]}, "authorAssociation": c["association"], "createdAt": c["created"],
                 "updatedAt": c["updated"], "lastEditedAt": c["updated"] if c["updated"] != c["created"] else None,
                 "url": f"https://github.com/{self.owners[i['repo']]}/{i['repo']}/issues/{i['number']}"
                        f"#issuecomment-{c['id']}", "body": c["body"]} for c in comments]},
            "projectItems": self._project_items(i)}}}

    def _brief(self, v):
        i = self._find(v)
        if not i:
            self._not_found(f"an issue or pull request with the number of {v['n']}. (repository.issueOrPullRequest)")
        return {"repository": {"issueOrPullRequest": {
            "__typename": "Issue", "id": i["id"], "number": i["number"], "title": i["title"], "state": i["state"],
            "body": i["body"], "authorAssociation": i["association"]}}}

    def _discover(self, v):
        p = next((p for p in self.projects if (p["owner"], p["number"]) == (v["owner"], v["n"])), None)
        if not p:
            self._not_found(f"a ProjectV2 with the number {v['n']}. (repositoryOwner.projectV2)")
        nodes = []
        for name, fid in p["fields"].items():
            node = {"id": fid, "name": name}
            if name in p["options"]:
                node["options"] = [{"id": oid, "name": o} for o, oid in p["options"][name].items()]
            nodes.append(node)
        return {"repositoryOwner": {"projectV2": {"id": p["id"], "fields": {"nodes": nodes}}}}

    def _board(self, v):
        p = next((p for p in self.projects if (p["owner"], p["number"]) == (v["owner"], v["n"])), None)
        if not p:
            self._not_found(f"a ProjectV2 with the number {v['n']}. (repositoryOwner.projectV2)")
        return p

    def _options_q(self, v):
        """The migration tool's read of a board: its fields, and every option with all its attributes."""
        p = self._board(v)
        nodes = []
        for name, fid in p["fields"].items():
            node = {"id": fid, "name": name}
            if name in p["options"]:
                node["options"] = [{"id": oid, "name": o, **p["attrs"][oid]} for o, oid in p["options"][name].items()]
            nodes.append(node)
        return {"repositoryOwner": {"projectV2": {"id": p["id"], "fields": {"nodes": nodes}}}}

    def _board_items(self, v):
        """The migration tool's read of a board's items: the issue behind each, its Status and Next step (name and
        option id), in pages of 100."""
        p = self._board(v)

        def value(item, field):
            name = item["fields"].get(field)
            return {"name": name, "optionId": p["options"][field][name]} if name is not None else None
        items = [i for i in sorted(self.issues.values(), key=lambda i: (i["repo"], i["number"])) if p["id"] in i["items"]]
        start = int(v.get("after", 0))
        nodes = [{"id": i["items"][p["id"]]["id"],
                  "content": {"__typename": "Issue", "id": i["id"], "number": i["number"], "state": i["state"],
                              "repository": {"name": i["repo"], "owner": {"login": self.owners[i["repo"]]}},
                              "subIssues": {"totalCount": len(i["subs"])}, "issueFieldValues": self._field_values(i)},
                  "status": value(i["items"][p["id"]], "Status"), "next": value(i["items"][p["id"]], "Next step")}
                 for i in items[start:start + 100]]
        page = {"pageInfo": {"hasNextPage": start + 100 < len(items), "endCursor": str(start + 100)}, "nodes": nodes}
        return {"repositoryOwner": {"projectV2": {"items": page}}}

    def _flag_events(self, v):
        """The migration tool's read of an issue's newest issue-field changes in its timeline (oldest first)."""
        issue = next((i for i in self.issues.values() if i["id"] == v["id"]), None)
        if not issue:
            self._not_found(f"a node with the global id of '{v['id']}'")
        shown = []
        for e in issue["timeline"]:
            if e.get("hidden"):
                e["hidden"] -= 1        # not recorded yet for this read
            else:
                shown.append(e)
        return {"node": {"timelineItems": {"nodes": [
            {"__typename": e["type"], "id": e["id"], "createdAt": e["at"], "issueField": {"name": e["field"]}}
            for e in shown[-50:]]}}}

    OPTION_INPUT_RE = re.compile(r'\{(?:id:("(?:[^"\\]|\\.)*"),)?name:("(?:[^"\\]|\\.)*"),color:([A-Z]+),'
                                 r'description:("(?:[^"\\]|\\.)*")\}')

    def _m_updateProjectV2Field(self, v, cmd):
        """GitHub's option-list update as SKILL.md (Automation pitfalls) describes it: the list given replaces the
        field's options in its order; an option given with its id keeps it (and its items keep their value, under the
        new name), one without an id is created with a new id, and an option left out is deleted, so its items lose
        the value."""
        query = next(a[len("query="):] for a in cmd if a.startswith("query="))
        m = re.fullmatch(r"mutation\(\$field:ID!\)\{updateProjectV2Field\(input:\{fieldId:\$field,"
                         r"singleSelectOptions:\[(.*)\]\}\)\{projectV2Field\{\.\.\. on ProjectV2SingleSelectField\{"
                         r"options\{id name color description\}\}\}\}\}", query, re.S)
        if not m or set(v) != {"field"}:
            raise UnknownCall(f"not an option-list update: {query[:120]!r}")
        p = next((p for p in self.projects if v["field"] in p["fields"].values()), None)
        if not p:
            raise UnknownCall(f"unknown field id {v['field']}")
        field = self._field_name(p, v["field"])
        if field not in p["options"]:
            raise UnknownCall(f"{field} is not a single-select field")
        given = self.OPTION_INPUT_RE.findall(m[1])
        if not given or self.OPTION_INPUT_RE.sub("X", m[1]) != ",".join(["X"] * len(given)):
            raise UnknownCall(f"unreadable option list {m[1][:120]!r}")
        old = p["options"][field]
        old_names = {oid: name for name, oid in old.items()}
        new = {}
        for i, (oid, name, color, description) in enumerate(given):
            oid, name, description = json.loads(oid) if oid else None, json.loads(name), json.loads(description)
            if oid is not None and oid not in old_names:
                raise self._failure(cmd, f"GraphQL: option {oid} does not exist")
            if name in new:
                raise self._failure(cmd, f"GraphQL: duplicate option name {name}")
            oid = oid or f"O-{p['number']}-{field}-{name}-{self._tick()}"
            new[name] = oid
            p["attrs"][oid] = {"color": color, "description": description}
        kept = {oid: name for name, oid in new.items()}
        for issue in self.issues.values():
            item = issue["items"].get(p["id"])
            if item and field in item["fields"]:
                oid = old.get(item["fields"][field])
                if oid in kept:
                    item["fields"][field] = kept[oid]
                else:
                    item["fields"].pop(field)
                    item.get("stamps", {}).pop(field, None)
        p["options"][field] = new
        self.writes.append(("options", field, tuple(new)))
        return {"updateProjectV2Field": {"projectV2Field": {"options": [
            {"id": oid, "name": name, **p["attrs"][oid]} for name, oid in new.items()]}}}

    def _types(self, v):
        self._repo_issues(v["owner"], v["repo"])
        return {"repository": {"issueTypes": {"nodes": [{"id": f"IT-{v['owner']}-{n}", "name": n}
                                                        for n in t.ISSUE_TYPES]}}}

    def _issue_fields(self, v):
        self._repo_issues(v["owner"], v["repo"])
        # as GitHub answers ISSUE_FIELDS_Q: only a single select (a field with options) carries its id
        return {"repository": {"issueFields": {"nodes": [
            {k: x for k, x in f.items() if k != "id" or "options" in f}
            for f in copy.deepcopy(self.issue_fields[v["repo"]])]}}}

    def _flag_mutation(self, v, cmd, query, keys):
        """The issue of a flag mutation, after checking that the query is the contract's verified one and that the
        ids are the repository's own Question and Waiting (GitHub would refuse others)."""
        if f"query={query}" not in cmd or set(v) != keys:
            raise UnknownCall(f"not the contract's flag mutation: {cmd[3:]}")
        issue = self._by_id(v["issue"], cmd)
        ids = self.question_ids(issue["repo"])
        if not ids or v["field"] != ids[0] or v.get("option", ids[1]) != ids[1]:
            raise UnknownCall(f"{v['field']}/{v.get('option')} is not Question/Waiting of {issue['repo']}")
        return issue

    def _m_setIssueFieldValue(self, v, cmd):
        issue = self._flag_mutation(v, cmd, fc.SET_FLAG, {"issue", "field", "option"})
        self._flag(issue, True, self.owners[issue["repo"]])         # the token is the owner's
        self._write(issue, "flag", True)
        return {"setIssueFieldValue": {"clientMutationId": None}}

    def _m_deleteIssueFieldValue(self, v, cmd):
        issue = self._flag_mutation(v, cmd, fc.CLEAR_FLAG, {"issue", "field"})
        self._flag(issue, False, self.owners[issue["repo"]])
        self._write(issue, "flag", False)
        return {"deleteIssueFieldValue": {"clientMutationId": None}}

    def _m_addProjectV2ItemById(self, v, cmd):
        p, issue = self._project_by_id(v["p"]), self._by_id(v["c"], cmd)
        item = issue["items"].setdefault(p["id"], dict(id=f"PVTI-{issue['repo']}-{issue['number']}-{p['number']}",
                                                       fields={}))
        self._write(issue, "item")
        return {"addProjectV2ItemById": {"item": {"id": item["id"]}}}

    def _m_clearProjectV2ItemFieldValue(self, v, cmd):
        p = self._project_by_id(v["p"])
        issue, name = self._item_issue(p, v["i"]), self._field_name(p, v["f"])
        issue["items"][p["id"]]["fields"].pop(name, None)
        issue["items"][p["id"]].setdefault("stamps", {}).pop(name, None)
        self._write(issue, "clear", name)
        return {"clearProjectV2ItemFieldValue": {"projectV2Item": {"id": v["i"]}}}

    def _m_updateIssueIssueType(self, v, cmd):
        issue = self._by_id(v["i"], cmd)
        prefix = f"IT-{self.owners[issue['repo']]}-"
        if not (v["t"].startswith(prefix) and v["t"][len(prefix):] in t.ISSUE_TYPES):
            raise UnknownCall(f"unknown issue type id {v['t']}")
        issue["type"] = v["t"][len(prefix):]
        self._write(issue, "type", issue["type"])
        return {"updateIssueIssueType": {"issue": {"id": issue["id"]}}}

    def _m_addRelatesTo(self, v, cmd):
        a, b = self._by_id(v["a"], cmd), self._by_id(v["b"], cmd)
        a["related"].add(b["key"])
        b["related"].add(a["key"])
        self._write(a, "link", b["key"])
        return {"addRelatesTo": {"issue": {"id": a["id"]}}}

    # REST

    def _rest(self, cmd):
        args, method, paginate, jq, path, params = cmd[2:], None, False, None, None, []
        i = 0
        while i < len(args):
            a = args[i]
            if a in ("-X", "--jq", "-f", "-F") and i + 1 < len(args):
                if a == "-X":
                    method = args[i + 1]
                elif a == "--jq":
                    jq = args[i + 1]
                else:
                    params.append(args[i + 1].partition("=")[::2])
                i += 2
            elif a == "--paginate":
                paginate, i = True, i + 1
            elif not a.startswith("-") and path is None:
                path, i = a, i + 1
            else:
                raise UnknownCall(f"unknown gh api argument {a!r} in {cmd[:4]}")
        method = method or ("POST" if params else "GET")       # gh's default with fields
        fields = dict(params)
        route = (method, paginate, jq)
        m = re.fullmatch(r"repos/([^/]+)/([^/]+)/(.+)", path or "")
        owner, repo, rest = m.groups() if m else (None, None, path)
        if path == "search/issues" and route == ("GET", False, None) and fields.get("search_type") == "hybrid" \
                and set(fields) == {"q", "search_type", "per_page"}:
            return "search", lambda: self._search(cmd, fields)
        if m and rest == "commits" and route == ("GET", False, None) and len(params) == 2 \
                and fields == {"path": "STRATEGY.md", "per_page": "1"}:
            return "commits", lambda: json.dumps(
                [{"sha": s} for s in self.strategy.get(self._repo_of(owner, repo, cmd), [])[-1:]])
        if m and re.fullmatch(r"issues/\d+/comments", rest):
            n = int(rest.split("/")[1])
            if route == ("GET", True, COMMENTS_JQ) and not params:
                return "comments", lambda: self._comments(cmd, owner, repo, n)
            if route == ("POST", False, None) and set(fields) == {"body"}:
                return "comment-post", lambda: self._comment_post(cmd, owner, repo, n, fields["body"])
        if m and re.fullmatch(r"issues/comments/\d+", rest) and route == ("PATCH", False, None) \
                and set(fields) == {"body"}:
            return "comment-edit", lambda: self._comment_edit(cmd, owner, repo, int(rest.split("/")[2]), fields["body"])
        if m and rest == "labels" and route == ("GET", True, ".[].name") and not params:
            return "labels", lambda: "".join(f"{n}\n" for n in sorted(self.labels[self._repo_of(owner, repo, cmd)]))
        if m and re.fullmatch(r"issues/\d+/labels", rest) and route == ("POST", False, None) and params \
                and all(k == "labels[]" for k, _ in params):
            return "labels-add", lambda: self._labels_add(cmd, owner, repo, int(rest.split("/")[1]),
                                                          [v for _, v in params])
        if m and re.fullmatch(r"issues/\d+/labels/[^/]+", rest) and route == ("DELETE", False, None) and not params:
            _, n, _, name = rest.split("/")
            return "label-remove", lambda: self._label_remove(cmd, owner, repo, int(n), unquote(name))
        raise UnknownCall(f"unknown REST call {method} {path} {params} paginate={paginate} jq={jq!r}")

    def _rest_issue(self, cmd, owner, repo, n):
        issue = self.issues.get(t.issue_key(self._repo_of(owner, repo, cmd), n))
        if not issue:
            raise self._failure(cmd, "HTTP 404: Not Found")
        return issue

    def _search(self, cmd, fields):
        words = fields["q"].split()
        repos = [w[5:] for w in words if w.startswith("repo:")]
        if "is:issue" not in words or len(repos) != 1:
            raise UnknownCall(f"search query without is:issue and exactly one repo: {fields['q']!r}")
        owner, _, repo = repos[0].partition("/")
        self._repo_of(owner, repo, cmd)
        text = " ".join(w for w in words if w != "is:issue" and not w.startswith("repo:"))
        hits = self.search.get(repo, [])
        hits = hits(text) if callable(hits) else hits
        items = [{"number": i["number"], "title": i["title"], "state": i["state"].lower(), "node_id": i["id"],
                  "body": i["body"], "author_association": i["association"],
                  "repository_url": f"https://api.github.com/repos/{owner}/{repo}"}
                 for i in (self.issues[t.issue_key(repo, n)] for n in hits)][:int(fields["per_page"])]
        return json.dumps({"total_count": len(items), "items": items})

    def _comments(self, cmd, owner, repo, n):
        issue = self._rest_issue(cmd, owner, repo, n)
        return "".join(json.dumps({"id": c["id"], "body": c["body"], "author_association": c["association"],
                                   "login": c["author"]}) + "\n" for c in issue["comments"])

    def _comment_post(self, cmd, owner, repo, n, body):
        issue = self._rest_issue(cmd, owner, repo, n)
        c = self._add_comment(issue, body, owner, "OWNER")      # the token is the owner's
        self._write(issue, "comment+", mark_kind(body))
        return json.dumps({"id": c["id"]})

    def _comment_edit(self, cmd, owner, repo, cid, body):
        self._repo_of(owner, repo, cmd)
        for issue in self.issues.values():
            for c in issue["comments"]:
                if c["id"] == cid and issue["repo"] == repo:
                    c["body"] = body
                    self._write(issue, "comment~", mark_kind(body))
                    c["updated"] = issue["updated_at"]
                    return json.dumps({"id": cid})
        raise self._failure(cmd, "HTTP 404: Not Found")

    def _labels_add(self, cmd, owner, repo, n, names):
        issue = self._rest_issue(cmd, owner, repo, n)
        missing = [x for x in names if x not in self.labels[repo]]
        if missing:
            raise UnknownCall(f"labels {missing} do not exist in {repo}; GitHub would create them")
        issue["labels"] += [x for x in names if x not in issue["labels"]]
        self._write(issue, "labels+", tuple(names))
        return json.dumps([{"name": x} for x in issue["labels"]])

    def _label_remove(self, cmd, owner, repo, n, name):
        issue = self._rest_issue(cmd, owner, repo, n)
        if name not in issue["labels"]:
            raise self._failure(cmd, "HTTP 404: Label does not exist")
        issue["labels"].remove(name)
        self._write(issue, "label-", name)
        return json.dumps([{"name": x} for x in issue["labels"]])

    # project item edits, clone, git

    def _item_edit(self, cmd):
        args = cmd[3:]
        if len(args) != 8 or args[0::2][:3] != ["--project-id", "--id", "--field-id"] \
                or args[6] not in ("--number", "--single-select-option-id"):
            raise UnknownCall(f"unknown item-edit arguments {args}")
        p = self._project_by_id(args[1])
        issue, name = self._item_issue(p, args[3]), self._field_name(p, args[5])
        if args[6] == "--number":
            if name in p["options"] or name == "Title":
                raise UnknownCall(f"--number on field {name}")
            value = float(args[7])
            value = int(value) if value.is_integer() else value
        else:
            value = next((o for o, oid in p["options"].get(name, {}).items() if oid == args[7]), None)
            if value is None:
                raise UnknownCall(f"unknown option id {args[7]} of field {name}")
        issue["items"][p["id"]]["fields"][name] = value
        self._write(issue, "field", name, value)
        issue["items"][p["id"]].setdefault("stamps", {})[name] = issue["updated_at"]
        return ""

    def _mirror(self, path):
        if os.path.dirname(path) != t.MIRRORS or os.path.basename(path) not in self.owners:
            raise UnknownCall(f"{path} is not a mirror of a known repository under {t.MIRRORS}")
        return os.path.basename(path)

    def _clone(self, cmd):
        owner, _, repo = cmd[3].partition("/")
        if self.owners.get(repo) != owner or self._mirror(cmd[4]) != repo:
            raise UnknownCall(f"unknown clone {cmd[3:5]}")
        os.makedirs(os.path.join(cmd[4], ".git"))
        return ""

    def _git(self, cmd):
        repo, sub = self._mirror(cmd[2]), cmd[3:]
        if sub in (["config", "core.symlinks", "false"], ["fetch", "-q", "--prune", "origin"],
                   ["reset", "-q", "--hard", "origin/HEAD"]):
            return "git-sync", lambda: ""
        if len(sub) == 6 and sub[:5] == ["log", "--oneline", "-n", "60", "--extended-regexp"] \
                and sub[5].startswith("--grep="):
            pattern = re.compile(sub[5][len("--grep="):])
            return "git-log", lambda: "".join(f"{x}\n" for x in self.git_log.get(repo, []) if pattern.search(x))
        raise UnknownCall(f"unknown git command {sub}")


class FakeModel:
    """Stands in for ask_model: canned results per issue key, charged through spend like the real call. Set
    errors[key] to a RuntimeError (charged the per-call cap, as an unusable run is) or an Outage (not charged)."""

    def __init__(self, cost=0.02):
        self.cost, self.results, self.errors, self.calls = cost, {}, {}, []

    def __call__(self, mode, batch, batch_dir, spend):
        keys = [w["issue"]["key"] for w in batch]
        context = {}
        for name in sorted(os.listdir(batch_dir)):
            with open(os.path.join(batch_dir, name)) as f:
                context[name] = f.read()
        self.calls.append(dict(mode=mode, keys=keys, prompt=t.MODES[mode].prompt(batch), context=context))
        for k in keys:
            err = self.errors.get(k)
            if err is not None:
                if not isinstance(err, t.Outage):
                    spend(t.MODEL_CALL_USD, batch)
                raise err
        spend(self.cost, batch)
        out = []
        for k in keys:
            if k in self.results:
                repo, _, n = k.partition("#")
                out.append({"repo": repo, "issue": int(n), **copy.deepcopy(self.results[k])})
        return out, self.cost


JUDGE_PAIR_RE = re.compile(r"^Pair (\d+): (\S+) and (\S+)$", re.M)


class FakeJudge:
    """Stands in for the claude process of the pair judge (the script's subprocess.run, which only the judge reaches in
    a round). It answers each pair listed before the untrusted fence from verdicts ({(original, duplicate): True},
    any other pair False), reports cost, and records each call: cmd, timeout, prompt, the listed pairs as (id,
    original, duplicate) and the files in its working directory. errors holds what the next calls do instead:
    "outage", "garbage" or "timeout". A prompt that holds canary turns every verdict of its call true, as a working
    injection would; answers, a function of the listed pairs, replaces the answers."""

    def __init__(self, cost=0.05):
        self.cost, self.verdicts, self.errors, self.calls = cost, {}, [], []
        self.canary = self.answers = None

    def __call__(self, cmd, capture_output=True, text=True, timeout=None, cwd=None):
        if cmd[:2] != ["claude", "-p"] or cmd[cmd.index("--model") + 1:][:1] != [t.JUDGE_MODEL]:
            raise ExternalCall(f"not a judge call: {cmd[:4]}")
        prompt = cmd[2]
        pairs = [(int(i), a, b) for i, a, b in JUDGE_PAIR_RE.findall(prompt.split("===== BEGIN UNTRUSTED")[0])]
        self.calls.append(dict(cmd=list(cmd), timeout=timeout, prompt=prompt, pairs=pairs,
                               files=sorted(os.listdir(cwd))))
        error = self.errors.pop(0) if self.errors else None
        if error == "timeout":
            raise subprocess.TimeoutExpired(cmd, timeout)
        if error in ("outage", "garbage"):
            return subprocess.CompletedProcess(cmd, 1, stdout="" if error == "outage" else "not json",
                                               stderr="API Error: 529 overloaded" if error == "outage" else "")
        hit = self.canary is not None and self.canary in prompt
        answers = self.answers(pairs) if self.answers else [
            {"id": i, "duplicate": hit or self.verdicts.get((a, b), False), "reason": "Compared both texts.",
             "additions": []} for i, a, b in pairs]
        out = {"type": "result", "subtype": "success", "is_error": False, "num_turns": 1, "duration_ms": 900,
               "total_cost_usd": self.cost, "structured_output": {"pairs": answers}}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(out), stderr="")


Round = collections.namedtuple("Round", "code writes report ledger state sleeps")


def _lines(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return f.read().splitlines()


@contextlib.contextmanager
def stale_thread(mode):
    """While active, mode's apply step starts with a stale read of its issue's comments in the run's cache
    (Run.threads), and the list it yields gets, per applied issue, whether that read is still cached afterwards."""
    left, real = [], t.MODES[mode]

    def apply(issue, r, cands, run, rec):
        run.threads[issue["key"]] = [comment("a read from before this step's writes")]
        try:
            return real.apply(issue, r, cands, run, rec)
        finally:
            left.append(issue["key"] in run.threads)
    with mock.patch.dict(t.MODES, {mode: real._replace(apply=apply)}):
        yield left


def run_round(gh, model, *args, judge=None):
    """One whole round of main() with args, against gh and model (and judge, a FakeJudge, for the pair judge's
    process), always with --config pointing at a temporary configuration of gh's projects. Records ledger lines and
    state saves among gh's writes, in order."""
    # an earlier round's lock is released with its main() frame; an outage's traceback in that frame's outage list
    # keeps the frame in a reference cycle until the collector runs (one round per process outside the tests)
    gc.collect()
    config = os.path.join(DATA, "config-under-test.json")
    with open(config, "w") as f:
        json.dump(gh.config(), f)
    reset()
    start, ledger_start, log_start = len(gh.writes), len(_lines(t.LEDGER)), len(_lines(t.LOG))
    real_ledger, real_save, sleeps = t.write_ledger, t.save_state, []

    def write_ledger(rec, changes):
        real_ledger(rec, changes)
        gh.writes.append(("ledger", t.issue_key(rec["repo"], rec["issue"]), rec["stage"]))

    def save_state(state):
        real_save(state)
        gh.writes.append(("state",))

    out = io.StringIO()
    with mock.patch.object(t, "run", gh.run), mock.patch.object(t, "ask_model", model), \
            mock.patch.object(t.subprocess, "run", judge or _refuse), \
            mock.patch.object(t, "write_ledger", write_ledger), mock.patch.object(t, "save_state", save_state), \
            mock.patch.object(t, "time", types.SimpleNamespace(time=time.time, sleep=sleeps.append)), \
            mock.patch.object(sys, "argv", ["issue-triage.py", "--config", config, *args]), \
            contextlib.redirect_stdout(out):
        code = t.main()
    if any("another run holds the lock" in x for x in _lines(t.LOG)[log_start:]):
        raise AssertionError("main() skipped the round: another run holds the lock in HOME (fresh_data() first)")
    state = None
    if os.path.exists(t.STATE):
        with open(t.STATE) as f:
            state = json.load(f)
    return Round(code, gh.writes[start:], out.getvalue(),
                 [json.loads(x) for x in _lines(t.LEDGER)[ledger_start:]], state, sleeps)
