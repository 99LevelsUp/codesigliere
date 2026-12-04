#!/usr/bin/env python3
"""Moves the roadmap boards to the flag model of bundle #70 (69-R9, the Migration Runbook of docs/plans/bundle-70.md).

    tools/migrate-status-model.py COMMAND [--apply] [--config PATH]

Every command is a dry run that writes nothing (no GitHub write, no file) unless --apply is given; read its report
first. The commands, in the runbook's order:
  snapshot  the Status and Next step options of every configured project with all their attributes, every item's
            Status, Next step, flag, repository, number and node ids, and the triage records `move` will edit. A new
            snapshot replaces the last one until the migration starts (rename or move); then it is refused, so the
            reference of diff and restore cannot be lost.
  rename    Ready -> Analyzed and In progress -> Planned (option ids kept), Next step + Triage; one option-list update
            per field with every option and its id (SKILL.md, Automation pitfalls), checked afterwards.
  move      every item in an old option at this moment, by the runbook's step 4:
              (a) Needs decision, answered after its newest step record's decision (relayed, with or without the
                  skeleton) -> Backlog, Next step kept, no flag;
              (b) Reject proposed -> Backlog, Next step Reject, the Reject question in the triage record, the flag;
              (c) Needs decision with the outside-idea note -> Backlog, Next step Triage, the outside-idea question,
                  the flag;
              (d) any other leaf in Needs decision -> Backlog, Next step kept, the flag only when its newest step
                  record holds an Open `## Decision` (otherwise listed for the owner);
              (e) umbrellas in Needs decision are not moved (the first round recomputes them) and are listed;
              (f) Next step Decide -> Triage;
              (g) open leaves with Next step Reject and no question -> the Reject question and the flag (every Reject
                  carries the flag until settled, 69-R5).
            Per item: the record first (its question with a fresh stamp, its Flag row and its Next step row as on the
            board), the flag, Status, and Next step last (the crash-safe order: a park is complete only once Next
            step is written); each write goes into moves.jsonl before it is made,
            so restore knows what the migration wrote. An item that fits no rule is listed, never guessed. A second
            run finds nothing, and one after a failed write finishes what the first started; a failed run names
            the items it left unfinished, which must be finished before the cron resumes.
  remove    drops Status Needs decision and Reject proposed and Next step Decide; refused while any item holds one.
  diff      the snapshot against now, as a table for the owner; fails when an item lost its Status or left the board,
            or while an item's move is unfinished.
  restore   the rollback: the old options back (renamed back with their ids, removed ones re-created with their
            attributes), then each item move wrote put back to the snapshot as one unit (Status, Next step, flag and
            triage record), only while every one of its writes still holds what move wrote (the flag: while its
            newest change in the timeline is move's own write); an item with any of them changed since is listed
            for the owner and nothing of it is put back. Then Triage is removed while no item holds it. Everything
            else changed since is listed for the owner and left as it is. A finished restore ends the attempt: the
            next snapshot may start another one.
Writes are paced at one a second; the first failed write stops the command, and its report so far is kept.
Snapshots and reports live in DIR. The tool reuses the triage script's GitHub access, configuration and project
registry and the park contract; it runs with the cron paused (runbook step 1).
"""
import argparse
import importlib.util
import json
import os
import re
import sys
import time
from collections import namedtuple
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "roadmap-issue-flow", "scripts")
DIR = os.path.expanduser("~/.hermes/data/hermes-flow/migration-70")
SNAPSHOT, MOVES, OPTIONS_LOG = "snapshot.json", "moves.jsonl", "options.jsonl"
PACE_S = 1                 # seconds after each write: a slow, steady bulk job (SKILL.md, Automation pitfalls)
sleep = time.sleep

FIELDS = ("Status", "Next step")
NEEDS_DECISION, REJECT_PROPOSED, DECIDE, TRIAGE, REJECT, BACKLOG = (
    "Needs decision", "Reject proposed", "Decide", "Triage", "Reject", "Backlog")
OLD_STATUS = (NEEDS_DECISION, REJECT_PROPOSED)
RENAMES = {"Status": {"Ready": "Analyzed", "In progress": "Planned"}}
ADDED = {"Next step": ({"name": TRIAGE, "color": "PURPLE",
                        "description": "A full re-triage after the owner's answer; set by scripts or a step's take check, "
                                       "never the model"},)}
REMOVED = {"Status": OLD_STATUS, "Next step": (DECIDE,)}
# the note the script before bundle #70 put at the top of an outside idea's triage record
OLD_OUTSIDE_IDEA_NOTE = ("**Idea from an outside author: it waits in Needs decision for the owner to approve it "
                         "(or close it) before any further work.**")
REJECT_REASON = ("the board held Next step Reject when the flag replaced the Status Reject proposed; the owner decides "
                 "the Reject")

_OPTIONS_SEL = ("id fields(first:100){nodes{... on ProjectV2FieldCommon{id name} "
                "... on ProjectV2SingleSelectField{options{id name color description}}}}")


def _owner_query(selection, args="$owner:String!,$n:Int!"):
    return (f"query({args}){{repositoryOwner(login:$owner){{... on User{{projectV2(number:$n){{{selection}}}}} "
            f"... on Organization{{projectV2(number:$n){{{selection}}}}}}}}}")


# the script's DISCOVER_Q reads only ids and names; the snapshot and restore need every attribute
OPTIONS_Q = _owner_query(_OPTIONS_SEL)
# the flag's changes in an issue's timeline come from the contract (flow_contract.flag_events): restore reverts the flag
# only while the newest change of Question is the event of the migration's own write. GitHub records that event a
# moment after the mutation returns (ev3-cockpit#51 on 04.12.2026: the move read the timeline at once and found
# nothing), so the move reads it up to FLAG_EVENT_READS times, PACE_S apart, until a new event shows up.
FLAG_EVENT_READS = 5
ITEMS_Q = None             # needs the contract's FIELD_VALUES: bind() builds it

t = fc = None              # the triage script and the park contract, bound by bind()


def load(name, path):
    """A module by path, or the copy already registered under name (a process that loads both shares one)."""
    module = sys.modules.get(name)
    if module is None:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            del sys.modules[name]
            raise
    return module


def bind(triage=None, contract=None):
    """Binds the triage script and the contract (the repo copies by default; the tests pass their own)."""
    global t, fc, ITEMS_Q
    fc = contract or load("flow_contract", os.path.join(SCRIPTS, "flow_contract.py"))
    t = triage or load("issue_triage", os.path.join(SCRIPTS, "issue-triage.py"))
    value = "... on ProjectV2ItemFieldSingleSelectValue{name optionId}"
    ITEMS_Q = _owner_query(
        "items(first:100,after:$after){pageInfo{hasNextPage endCursor} nodes{id content{__typename ... on Issue{id "
        f"number state repository{{name owner{{login}}}} subIssues{{totalCount}} {fc.FIELD_VALUES}}}}} "
        f'status:fieldValueByName(name:"Status"){{{value}}} next:fieldValueByName(name:"Next step"){{{value}}}}}}}',
        "$owner:String!,$n:Int!,$after:String")


class Refused(Exception):
    """A precondition of a command does not hold; nothing was written."""


# reading the boards

def discover(project):
    """Fills in the ids of a project as the script's discover does, without requiring the new options (the tool runs
    before the rename), plus every option's attributes (project.attrs) and the flag field of each repository."""
    owner = t.lookup(str(project), OPTIONS_Q, owner=project.owner, n=project.number).get("repositoryOwner") or {}
    board = owner.get("projectV2")
    if not board:
        raise t.ConfigError(f"{project}: project not found or not readable with this token")
    project.id, project.fields, project.options, project.attrs = board["id"], {}, {}, {}
    for node in board["fields"]["nodes"]:
        if node.get("name"):
            project.fields[node["name"]] = node["id"]
            if "options" in node:
                project.options[node["name"]] = {o["name"]: o["id"] for o in node["options"]}
                project.attrs[node["name"]] = [{"id": o["id"], "name": o["name"], "color": o.get("color") or "GRAY",
                                                "description": o.get("description") or ""} for o in node["options"]]
    missing = [f for f in FIELDS if f not in project.attrs]
    if missing:
        raise t.ConfigError(f"{project}: single-select field {', '.join(missing)} is missing")
    for repo in project.repos:
        project.questions[repo] = t.repo_question(project.owner, repo)


def configure(path):
    projects = t.load_config(path)
    for p in projects:
        discover(p)
    t.use_projects(projects)
    return projects


def _value(v):
    return {"id": v["optionId"], "name": v["name"]} if v and v.get("name") else None


def board(project):
    """Every item of a board: its key (repo#N for an issue of a configured repository), item and issue node ids,
    whether it is open and an umbrella, its Status and Next step ({id, name} or None) and its flag (None where the
    repository has no field Question or is not configured)."""
    items, after = [], None
    while True:
        page = t.gql(ITEMS_Q, owner=project.owner, n=project.number, **({"after": after} if after else {}))
        page = page["repositoryOwner"]["projectV2"]["items"]
        for n in page["nodes"]:
            c = n.get("content") or {}
            repository = c.get("repository") or {}
            repo, login = repository.get("name"), (repository.get("owner") or {}).get("login")
            ours = c.get("__typename") == "Issue" and login == project.owner and repo in project.repos
            key = (t.issue_key(repo, c["number"]) if ours else
                   f"{login}/{repo}#{c['number']}" if c.get("number") else f"item {n['id']}")
            items.append(dict(key=key, project=str(project), item=n["id"], issue=c.get("id"),
                              repo=repo if ours else None, number=c.get("number"), open=c.get("state") == "OPEN",
                              umbrella=bool((c.get("subIssues") or {}).get("totalCount")),
                              status=_value(n.get("status")), next=_value(n.get("next")),
                              flag=fc.flag_value(c) if ours and project.question(repo) else None))
        if not page["pageInfo"]["hasNextPage"]:
            return items
        after = page["pageInfo"]["endCursor"]


def name(v):
    return (v or {}).get("name")


def flag_event(issue_id):
    """The id of the newest change of the flag field (Question) in an issue's timeline, or None without one."""
    mine = fc.flag_events(t.gql, issue_id)
    return mine[-1]["id"] if mine else None


def new_flag_event(issue_id, before):
    """The id of the flag change the write just made: the newest one once it differs from before (the newest one
    before the write), read up to FLAG_EVENT_READS times; None when it never showed up."""
    for i in range(FLAG_EVENT_READS):
        if i:
            sleep(PACE_S)
        now = flag_event(issue_id)
        if now and now != before:
            return now
    return None


# files and writes

def path(name):
    return os.path.join(DIR, name)


def read_lines(name):
    if not os.path.exists(path(name)):
        return []
    with open(path(name)) as f:
        return [json.loads(x) for x in f if x.strip()]


def append(name, entry):
    """One line of a report, flushed to disk before the write it describes."""
    os.makedirs(DIR, exist_ok=True)
    with open(path(name), "a") as f:
        f.write(json.dumps(dict(entry, ts=datetime.now(timezone.utc).isoformat(timespec="seconds")),
                           ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def load_snapshot():
    if not os.path.exists(path(SNAPSHOT)):
        return None
    with open(path(SNAPSHOT)) as f:
        return json.load(f)


def paced(write, *args, **kwargs):
    result = write(*args, **kwargs)
    sleep(PACE_S)
    return result


def set_item(project, item, field, option):
    t.gh("project", "item-edit", "--project-id", project.id, "--id", item, "--field-id", project.field(field),
         "--single-select-option-id", project.options[field][option])


def clear_item(project, item, field):
    t.gql("mutation($p:ID!,$i:ID!,$f:ID!){clearProjectV2ItemFieldValue(input:{projectId:$p,itemId:$i,fieldId:$f})"
          "{projectV2Item{id}}}", p=project.id, i=item, f=project.field(field))


def update_options(project, field, options):
    """Replaces a field's option list (updateProjectV2Field): every option keeps its id when given one; the input is
    inlined, because the script's gql passes only scalar variables. Returns the options GitHub answers."""
    parts = []
    for o in options:
        if not re.fullmatch(r"[A-Z]+", o["color"]):
            raise RuntimeError(f"option {o['name']!r} has no valid color: {o['color']!r}")
        parts.append("{" + ",".join(([f"id:{json.dumps(o['id'])}"] if o.get("id") else []) + [
            f"name:{json.dumps(o['name'], ensure_ascii=False)}", f"color:{o['color']}",
            f"description:{json.dumps(o['description'] or '', ensure_ascii=False)}"]) + "}")
    query = ("mutation($field:ID!){updateProjectV2Field(input:{fieldId:$field,singleSelectOptions:[%s]}){projectV2Field"
             "{... on ProjectV2SingleSelectField{options{id name color description}}}}}" % ",".join(parts))
    return paced(t.gql, query, field=project.field(field))["updateProjectV2Field"]["projectV2Field"]["options"]


def write_options(run, command, project, field, wanted):
    """One option-list update, logged first, then checked against a fresh read: every option given with an id keeps
    it under its new name, every other one exists by name, and nothing else is left."""
    before = project.attrs[field]
    run.say(f"{project} {field}: {', '.join(o['name'] for o in before)} -> {', '.join(o['name'] for o in wanted)}")
    if not run.apply:
        return
    append(OPTIONS_LOG, dict(command=command, project=str(project), field=field, before=before, wrote=wanted))
    update_options(project, field, [dict(o) for o in wanted])
    discover(project)
    now = {o["name"]: o["id"] for o in project.attrs[field]}
    if set(now) != {o["name"] for o in wanted} or any(o.get("id") and now[o["name"]] != o["id"] for o in wanted):
        raise RuntimeError(f"{project} {field}: the options read back as {now}, not as written")


def attempt():
    """The lines of moves.jsonl of this attempt: a finished restore ends an attempt, so only the moves after it count
    (a new snapshot may start another)."""
    lines = read_lines(MOVES)
    last = max((i for i, x in enumerate(lines) if x.get("restored")), default=-1)
    return lines[last + 1:]


def unfinished(moves):
    """The items whose move started but did not finish (a failed write): key -> the plan it followed."""
    out = {}
    for x in moves:
        if "plan" in x:
            out[x["key"]] = x["plan"]
        elif x.get("done"):
            out.pop(x["key"], None)
    return out


def unfinished_line(keys):
    return (f"{len(keys)} item{'s' * (len(keys) != 1)} unfinished ({', '.join(sorted(keys))}): re-run move before "
            "resuming the cron")


class Run:
    def __init__(self, projects, apply):
        self.projects, self.apply, self.out = projects, apply, []
        try:
            with open(t.STATE) as f:
                self.state = json.load(f)
        except FileNotFoundError:
            self.state = {}
        self.moves = attempt()
        self.unfinished = unfinished(self.moves)
        # the record move wrote per item, and the items restore started to put back (a stopped restore finishes them)
        self.wrote = {x["key"]: x["wrote"] for x in self.moves if x.get("write") == "record"}
        self.restoring = {x["key"] for x in self.moves if x.get("restoring")}

    def say(self, line):
        self.out.append(line)
        print(line)

    def project(self, owner, number):
        return next(p for p in self.projects if (p.owner, p.number) == (owner, number))


def need_snapshot(run):
    if run.apply and load_snapshot() is None:
        raise Refused(f"no snapshot in {DIR}: run `snapshot --apply` first")


def started(run):
    """Why the migration counts as started (rename or move done), or None."""
    for p in run.projects:
        for field in FIELDS:
            names = set(p.options[field])
            new = [x for x in (*RENAMES.get(field, {}).values(), *(o["name"] for o in ADDED.get(field, ()))) if x in names]
            if new:
                return f"{p} {field} already has {', '.join(new)}"
    if run.moves:
        return f"{path(MOVES)} exists"
    return None


# snapshot

def cmd_snapshot(run):
    why = started(run)
    if why:
        raise Refused(f"the migration has started ({why}); the snapshot taken before it stays the reference")
    data = dict(taken=datetime.now(timezone.utc).isoformat(timespec="seconds"), projects=[], records={})
    for p in run.projects:
        items = board(p)
        data["projects"].append(dict(owner=p.owner, number=p.number, id=p.id, items=items, fields={
            f: dict(id=p.field(f), options=p.attrs[f]) for f in FIELDS}))
        for b in items:
            plan = plan_item(run, p, b)
            if plan and plan.body is not None:
                data["records"][b["key"]] = dict(comment=plan.comment, body=plan.before)
        run.say(f"{p}: {len(items)} items; " + "; ".join(
            f"{f}: {', '.join(o['name'] for o in p.attrs[f])}" for f in FIELDS))
    run.say(f"{len(data['records'])} triage records that move will edit: {', '.join(sorted(data['records'])) or 'none'}")
    if run.apply:
        os.makedirs(DIR, exist_ok=True)
        if os.path.exists(path(SNAPSHOT)):
            os.replace(path(SNAPSHOT), path(f"snapshot-{stamp()}.json"))
        tmp = path(SNAPSHOT + ".tmp")
        with open(tmp, "w") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path(SNAPSHOT))
        run.say(f"snapshot written to {path(SNAPSHOT)}")
    return 0


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


# rename

def cmd_rename(run):
    need_snapshot(run)
    for p in run.projects:
        for field in FIELDS:
            current, renames = p.attrs[field], RENAMES.get(field, {})
            names = [o["name"] for o in current]
            clash = [f"{old} and {new}" for old, new in renames.items() if old in names and new in names]
            if clash:
                raise Refused(f"{p} {field} has both {', '.join(clash)}; the owner decides")
            wanted = [dict(o, name=renames.get(o["name"], o["name"])) for o in current] + [
                dict(o) for o in ADDED.get(field, ()) if o["name"] not in names]
            if wanted != current:
                write_options(run, "rename", p, field, wanted)
    return 0


# move

Plan = namedtuple("Plan", "key rules park status next_step flag comment before body listed resume")


def header_end(body):
    return (body or "").find("\n\n### ")


def outside_note(body):
    """Whether a triage record's header (the paragraphs before its first section) ends in the outside-idea note, as the
    old script or today's wrote it; a note-like text anywhere else is model text."""
    at = header_end(body)
    top = body[:at] if at >= 0 else ""
    return any(top.endswith("\n\n" + note) for note in (OLD_OUTSIDE_IDEA_NOTE, t.OUTSIDE_IDEA_NOTE))


def with_note(body):
    """The record with the old outside-idea note replaced by today's, which names the flag, not Needs decision."""
    at = header_end(body)
    top = body[:at]
    if top.endswith("\n\n" + OLD_OUTSIDE_IDEA_NOTE):
        top = top[:-len(OLD_OUTSIDE_IDEA_NOTE)] + t.OUTSIDE_IDEA_NOTE
    return top + body[at:]


def park_body(issue, view, park):
    """The owner's newest triage record with the park worked in by the script's own settlement writer: its Next step row
    as the board will be, its Flag row with the digest of the title and body it asks about, the kept decisions carried,
    and the fixed question with a fresh stamp as its last section. Raises RuntimeError for a record triage did not
    write."""
    body = with_note(view.body) if park == "outside-idea" else view.body
    step = t.PARK_STEPS[park]
    row = t.next_row(body)
    reason = None if row and row[1] == step else t.OUTSIDE_REASON if park == "outside-idea" else REJECT_REASON
    o = t.Outcome(kept=list(view.kept), step=step, reason=reason, question=park, row=t.park_flag_row(issue), note=None,
                  flag=True, what="migration")
    return t.settled_body(issue, view._replace(body=body, kind=None), o)


def step_question(issue, owner):
    """Rules (a) and (d): (rule, flag, why it is listed or None) from the newest step record's `## Decision` and what
    the owner said after it. The flag counts as unknown, so an empty one never reads as a hand-clear."""
    record = fc.newest_step_record(issue["comments"], owner)
    if record is None:
        return "d", None, "no step record holds a `## Decision`: not flagged"
    series, own = fc.answers_after(record, issue["comments"], owner)
    s = fc.settlement(fc.parse_decision(record["body"]), series, own, None, False)
    if s.state == fc.OPEN:
        return "d", True, None
    if s.state in (fc.ANSWERED, fc.OWN_COMMENT) and (
            series or any((c["body"] or "").startswith(fc.RELAYED_MARK) for c in own)):
        return "a", None, None
    if s.state == fc.OWN_COMMENT:
        return "d", None, "the owner answered in his own comment: not flagged"
    return "d", None, "its `## Decision` does not parse: not flagged"


def plan_item(run, p, b):
    """What move does with a board item, or None for nothing. Status and Next step are targets (None keeps them),
    flag True sets it (None leaves it), body is the triage record to write (comment id, before, after)."""
    key, rules, listed = b["key"], [], []
    resume = run.unfinished.get(key)
    status_name, next_name = name(b["status"]), name(b["next"])
    old = status_name in OLD_STATUS
    leaf = bool(b["repo"]) and b["open"] and not b["umbrella"]
    status = next_step = flag = park = None
    decide = next_name == DECIDE
    if decide:
        rules.append("f")
        next_step = TRIAGE

    def plan(**kw):
        values = dict(key=key, rules=rules, park=park, status=status, next_step=next_step, flag=flag, comment=None,
                      before=None, body=None, listed=listed, resume=bool(resume))
        values.update(kw)
        return Plan(**values)

    def unmatched(why):         # listed, and nothing written but (f)
        return plan(status=None, next_step=TRIAGE if decide else None, flag=None, park=None, listed=listed + [why])
    if old and not leaf:
        if not b["repo"]:
            listed.append(f"Status {status_name}: not an issue of a configured repository; fits no rule")
        elif not b["open"]:
            listed.append(f"a closed issue in Status {status_name}; fits no rule, the owner decides")
        else:
            rules.append("e")
            listed.append(f"an umbrella in Status {status_name}: not moved; the first round after the resume "
                          "recomputes its phase")
        return plan()
    if not (leaf and (old or resume or next_name == REJECT)):
        return plan() if rules else None
    issue = t.load_issue(b["repo"], b["number"], lean=True)
    view = t.park_view(issue, run)
    if resume:
        rules, park, status, next_step, flag = (resume["rules"], resume["park"], resume["status"],
                                                resume["next_step"], resume["flag"])
    elif status_name == REJECT_PROPOSED:
        rules, park, status, next_step = ["b"], "reject", BACKLOG, REJECT
    elif status_name == NEEDS_DECISION and view.body and outside_note(view.body):
        rules, park, status, next_step = ["c"], "outside-idea", BACKLOG, TRIAGE
    elif status_name == NEEDS_DECISION:
        rule, flag, why = step_question(issue, p.owner)
        rules.insert(0, rule)
        status = BACKLOG
        listed += [why] if why else []
    if not resume and park is None and (next_step or next_name) == REJECT:
        if fc.not_approved_again_holds(view.body or "", issue["title"], issue["body"]):
            pass                    # not approved twice while his decline holds: Next step Reject, no flag, on purpose
        elif fc.parse_decision(view.body or "") == (None, []):
            rules.append("g")
            park, flag = "reject", True
    if not park:
        return plan() if rules else None
    flag = True
    if view.record is None:
        return unmatched("no triage record of the owner's account to carry the question; fits no rule")
    link = fc.COMMENT_LINK_RE.fullmatch(view.record.get("url") or "")
    if view.kind == park:
        if run.wrote.get(key) == view.body or view.settled.state == fc.OPEN:
            return plan()           # the question is there already (an earlier move, or triage between the steps)
        return unmatched("its question is settled already; the next triage round handles it")
    if fc.parse_decision(view.body) != (None, []) or not link:
        return unmatched("its triage record holds another `## Decision`; fits no rule")
    try:
        body = park_body(issue, view, park)
    except (RuntimeError, ValueError) as e:
        return unmatched(f"{e}; fits no rule")
    return plan(comment=int(link[1]), before=view.body, body=body)


QUESTIONS = {"reject": "the Reject question", "outside-idea": "the outside-idea question"}


def changes(plan, b):
    out = []
    if plan.body is not None:
        out.append(f"record: {QUESTIONS[plan.park]} added")
    if plan.flag and b["flag"] is not True:
        out.append("flag set")
    if plan.status and plan.status != name(b["status"]):
        out.append(f"Status {name(b['status'])}->{plan.status}")
    if plan.next_step and plan.next_step != name(b["next"]):
        out.append(f"Next step {name(b['next'])}->{plan.next_step}")
    return out


def execute(run, p, b, plan):
    """The writes of one item in the crash-safe order: record, flag, Status, Next step last; each logged first."""
    entry = dict(key=b["key"], project=str(p), item=b["item"], issue=b["issue"])
    if not plan.resume:
        append(MOVES, dict(entry, plan=dict(rules=plan.rules, park=plan.park, status=plan.status,
                                            next_step=plan.next_step, flag=plan.flag)))
    issue = {"repo": b["repo"], "number": b["number"]}
    if plan.body is not None:
        found = t.find_comment(issue, t.TRIAGE_MARK)
        if not found or found[0] != plan.comment or found[1] != plan.before:
            raise RuntimeError(f"{b['key']}: the triage record changed while it was read")
        append(MOVES, dict(entry, write="record", comment=plan.comment, before=plan.before, wrote=plan.body))
        paced(t.patch_comment, issue, plan.comment, plan.body)
    if plan.flag and b["flag"] is not True:
        before = flag_event(b["issue"])
        append(MOVES, dict(entry, write="flag", before=b["flag"], wrote=True))
        paced(fc.set_flag, t.gql, b["issue"], *p.question(b["repo"]))
        # the timeline event of this write: restore reverts the flag only while it is still the newest change
        append(MOVES, dict(entry, flag_event=new_flag_event(b["issue"], before)))
    for field, target, now in (("Status", plan.status, b["status"]), ("Next step", plan.next_step, b["next"])):
        if target and target != name(now):
            append(MOVES, dict(entry, write=field, before=now, wrote={"id": p.options[field][target], "name": target}))
            paced(set_item, p, b["item"], field, target)
    append(MOVES, dict(entry, done=True))


def cmd_move(run):
    need_snapshot(run)
    missing = [f"{repo} ({p})" for p in run.projects for repo in p.repos if not p.question(repo)]
    if missing:
        raise Refused(f"the issue field Question with its option Waiting is missing in {', '.join(missing)}; only the "
                      "owner can create it (69-R3)")
    pending = [k for k in ("dup_pending", "park_pending") if run.state.get(k)]
    if pending:
        raise Refused(f"triage's state holds {' and '.join(pending)} entries; let the rounds finish them first")
    for p in run.projects:
        lacking = [f"Status {BACKLOG}"] * (BACKLOG not in p.options["Status"]) + [
            f"Next step {o}" for o in (REJECT, TRIAGE) if o not in p.options["Next step"]]
        if lacking:
            raise Refused(f"{p} lacks the options {', '.join(lacking)}: run `rename --apply` first")
    moved = listed = 0
    try:
        for p in run.projects:
            for b in board(p):
                plan = plan_item(run, p, b)
                if plan is None:
                    continue
                done = changes(plan, b)
                if not (done or plan.listed or plan.resume):
                    continue
                rules = " ".join(f"({r})" for r in plan.rules)
                text = "; ".join(done + [f"listed for the owner: {why}" for why in plan.listed]) or "finished"
                run.say(f"{b['key']} {rules}: {text}" if rules else f"{b['key']}: {text}")
                moved, listed = moved + bool(done), listed + bool(plan.listed)
                if run.apply and (done or plan.resume):
                    execute(run, p, b, plan)
    except RuntimeError:
        # a park left between its record and Next step reads as a hand-clear to the new script: never resume before
        left = unfinished(attempt())
        if left:
            run.say(unfinished_line(left))
        raise
    run.say(f"move: {moved} items {'moved' if run.apply else 'to move'}, {listed} listed for the owner")
    return 0


# remove

def holders(run, field_names):
    return [b for p in run.projects for b in board(p)
            if name(b["status"]) in field_names["Status"] or name(b["next"]) in field_names["Next step"]]


def cmd_remove(run):
    need_snapshot(run)
    held = holders(run, REMOVED)
    if held:
        raise Refused(f"{len(held)} items still hold an old option: " + ", ".join(
            f"{b['key']} ({name(b['status'])}, {name(b['next'])})" for b in held))
    for p in run.projects:
        for field in FIELDS:
            wanted = [o for o in p.attrs[field] if o["name"] not in REMOVED[field]]
            if wanted != p.attrs[field]:
                write_options(run, "remove", p, field, wanted)
    return 0


# diff and restore

def written(run):
    """What move wrote last per (key, field): Status and Next step as {id, name}, flag True; per key the triage
    record writes as (comment, the body before the first, the body of the last); and per key the timeline event of its
    flag write (None when move stopped before reading it)."""
    out, records, events = {}, {}, {}
    for x in run.moves:
        if x.get("write") == "record":
            before = records[x["key"]][1] if x["key"] in records else x["before"]
            records[x["key"]] = (x["comment"], before, x["wrote"])
        elif x.get("write"):
            out[(x["key"], x["write"])] = x["wrote"]
            if x["write"] == "flag":
                events[x["key"]] = None
        elif "flag_event" in x:
            events[x["key"]] = x["flag_event"]
    return out, records, events


def flag_by_migration(events, key, b):
    """Whether the item's flag is the one move set: it is set, and its newest change in the timeline is the event of
    move's write (a flag cleared and set again since, by hand or by a step's park, is not). A move that logged no
    event (a log written before the move waited for it) counts while the timeline holds one change of the flag, a
    set: the snapshot had no flag, so that set is the move's and nothing changed it since."""
    if b["flag"] is not True or key not in events:
        return False
    if events[key] is not None:
        return flag_event(b["issue"]) == events[key]
    mine = fc.flag_events(t.gql, b["issue"])
    return len(mine) == 1 and mine[0].get("__typename") in fc.FLAG_SET_EVENTS


def cmd_diff(run):
    snap = load_snapshot()
    if snap is None:
        raise Refused(f"no snapshot in {DIR}")
    wrote, _, events = written(run)
    rows, problems = [], 0
    for sp in snap["projects"]:
        p = run.project(sp["owner"], sp["number"])
        now = {b["item"]: b for b in board(p)}
        for field in FIELDS:
            before = {o["id"]: o["name"] for o in sp["fields"][field]["options"]}
            after = {o["id"]: o["name"] for o in p.attrs[field]}
            renamed = [f"{n}->{after[i]}" for i, n in before.items() if i in after and after[i] != n]
            gone = [n for i, n in before.items() if i not in after]
            added = [n for i, n in after.items() if i not in before]
            old = [n for n in after.values() if n in REMOVED[field]]
            run.say(f"{p} {field}: renamed (ids kept) {', '.join(renamed) or 'none'}; removed {', '.join(gone) or 'none'};"
                    f" added {', '.join(added) or 'none'}; old options left {', '.join(old) or 'none'}")
        for s in sp["items"]:
            key, b = s["key"], now.get(s["item"])
            if b is None:
                rows.append((key, "item", "on the board", "gone", "lost"))
                problems += 1
                continue
            for field, k in (("Status", "status"), ("Next step", "next")):
                a, c = s[k], b[k]
                if (a or {}).get("id") == (c or {}).get("id"):
                    continue
                if field == "Status" and a and not c:
                    kind = "lost"
                    problems += 1
                elif by_migration(wrote, key, field, c):
                    kind = "move"
                elif (key, field) in wrote:
                    kind = "changed after the move"
                else:
                    kind = "not by the migration"
                rows.append((key, field, name(a) or "none", name(c) or "none", kind))
            if s["flag"] != b["flag"]:
                kind = ("move" if (key, "flag") in wrote and flag_by_migration(events, key, b) else
                        "changed after the move" if (key, "flag") in wrote else "not by the migration")
                rows.append((key, "flag", str(s["flag"]), str(b["flag"]), kind))
    run.say("| Item | Field | Snapshot | Now | Change |")
    run.say("|---|---|---|---|---|")
    for row in rows:
        run.say("| " + " | ".join(row) + " |")
    run.say(f"diff: {len(rows)} changes, {problems} items lost their Status or left the board")
    if run.unfinished:
        run.say(unfinished_line(run.unfinished))
    return 1 if problems or run.unfinished else 0


def by_migration(wrote, key, field, now):
    """Whether the board's value now of an item's field is the one the migration wrote there."""
    return bool(now) and (wrote.get((key, field)) or {}).get("id") == now["id"]


def restored_options(p, field, snap_options):
    """The option list that puts the snapshot's options back: renamed ones back under their old names (ids kept),
    removed ones re-created with their attributes, anything added left at the end until no item holds it."""
    current = p.attrs[field]
    by_id, by_name = {o["id"]: o for o in current}, {o["name"]: o for o in current}
    wanted, notes = [], []
    for o in snap_options:
        c = by_id.get(o["id"])
        if c and c["name"] in (o["name"], RENAMES.get(field, {}).get(o["name"])):
            wanted.append(dict(c, name=o["name"]))
        elif c:
            wanted.append(c)
            notes.append(f"{p} {field}: the option {o['name']} is named {c['name']} now, not by the migration")
        elif o["name"] in by_name:
            wanted.append(by_name[o["name"]])
        else:
            wanted.append({k: o[k] for k in ("name", "color", "description")})
    ids, names = {o.get("id") for o in wanted}, {o["name"] for o in wanted}
    return wanted + [c for c in current if c["id"] not in ids and c["name"] not in names], notes


def restore_item(run, s, b, wrote, records, events):
    """The rollback of one item, as a unit: (the writes that put it back, why it is listed instead, the changes since
    the snapshot that are not the migration's). The migration's writes (Status, Next step, the flag, the triage record)
    are put back together and only while every one of them still holds what move wrote, so a rollback never undoes a
    Reject or a question the owner or a step settled since; a write a stopped restore already put back counts as held.
    The other changes are listed one by one and left as they are."""
    key, back = s["key"], s["key"] in run.restoring
    writes, changed, others = [], [], []
    for field, k in (("Status", "status"), ("Next step", "next")):
        a, c = s[k], b[k]
        same = (a or {}).get("id") == (c or {}).get("id")
        if (key, field) in wrote:
            if by_migration(wrote, key, field, c):
                writes.append((field, c, a))
            elif not (back and same):
                changed.append(f"{field} is {name(c) or 'none'}, not {wrote[(key, field)]['name']} as the move wrote it")
        elif not same:
            others.append((field, f"{key}: {field} is {name(c) or 'none'} (snapshot: {name(a) or 'none'}), changed "
                                  "since the snapshot and not by the migration"))
    if (key, "flag") in wrote:
        if flag_by_migration(events, key, b):
            writes.append(("flag",))
        elif not (back and b["flag"] == s["flag"]):
            changed.append("its flag was cleared or set again after the move")
    elif s["flag"] != b["flag"]:
        others.append(("flag", f"{key}: flag {b['flag']} (snapshot: {s['flag']}), changed since the snapshot and not "
                               "by the migration"))
    if key in records and b["repo"]:
        comment, before, after = records[key]
        issue = {"repo": b["repo"], "number": b["number"]}
        body = next((c["body"].replace("\r\n", "\n") for c in t.issue_comments(issue) if c["id"] == comment), None)
        if body == after:
            writes.append(("record", issue, comment, before))
        elif not (back and body == before):
            changed.append("its triage record changed after the move")
    return writes, changed, others


def cmd_restore(run):
    snap = load_snapshot()
    if snap is None:
        raise Refused(f"no snapshot in {DIR}")
    wrote, records, events = written(run)
    reverted = listed = 0

    def leave(text):
        nonlocal listed
        listed += 1
        run.say(f"{text}; listed for the owner, not overwritten")
    for sp in snap["projects"]:
        p = run.project(sp["owner"], sp["number"])
        for field in FIELDS:
            wanted, notes = restored_options(p, field, sp["fields"][field]["options"])
            for note in notes:
                leave(note)
            if wanted != p.attrs[field]:
                write_options(run, "restore", p, field, wanted)
        now = {b["item"]: b for b in board(p)}
        snapped = {s["item"] for s in sp["items"]}
        keep = set()                # (item, field) whose value is not put back
        for s in sp["items"]:
            key, b = s["key"], now.get(s["item"])
            if b is None:
                leave(f"{key}: no longer on the board")
                continue
            writes, changed, others = restore_item(run, s, b, wrote, records, events)
            for field, text in others:
                keep.add((b["item"], field))
                leave(text)
            if changed:
                keep.update((b["item"], field) for field in FIELDS)
                leave(f"{key}: {'; '.join(changed)}: none of the migration's writes on it is put back, check it by hand")
                continue
            if writes and run.apply and key not in run.restoring:
                append(MOVES, dict(key=key, restoring=True))
                run.restoring.add(key)
            for w in writes:
                reverted += 1
                if w[0] == "flag":
                    run.say(f"{key}: flag cleared")
                    if run.apply:
                        paced(fc.clear_flag, t.gql, b["issue"], p.question(b["repo"])[0])
                elif w[0] == "record":
                    run.say(f"{key}: triage record written back")
                    if run.apply:
                        paced(t.patch_comment, *w[1:])
                else:
                    field, c, a = w
                    run.say(f"{key}: {field} {name(c)}->{name(a) or 'none'}")
                    if run.apply:
                        if a:
                            paced(set_item, p, b["item"], field, a["name"])
                        else:
                            paced(clear_item, p, b["item"], field)
        for field, options in ADDED.items():
            for o in options:
                if o["name"] in {x["name"] for x in sp["fields"][field]["options"]} or o["name"] not in p.options[field]:
                    continue
                k = "next" if field == "Next step" else "status"
                # after the writes the board says who holds it; a dry run counts those it would not put back
                fresh = board(p) if run.apply else now.values()
                held = [b["key"] for b in fresh if name(b[k]) == o["name"] and (
                    run.apply or (b["item"], field) in keep or b["item"] not in snapped)]
                if held:
                    leave(f"{p} {field}: the option {o['name']} stays, held by {', '.join(held)}")
                else:
                    write_options(run, "restore", p, field, [x for x in p.attrs[field] if x["name"] != o["name"]])
    run.say(f"restore: {reverted} values {'put back' if run.apply else 'to put back'}, {listed} listed for the owner")
    if run.apply and run.moves:
        append(MOVES, {"restored": True})
    return 0


COMMANDS = {"snapshot": cmd_snapshot, "rename": cmd_rename, "move": cmd_move, "remove": cmd_remove, "diff": cmd_diff,
            "restore": cmd_restore}


def main(argv=None):
    if t is None:
        bind()
    parser = argparse.ArgumentParser(description="Migration of the roadmap boards to the flag model (bundle #70).")
    parser.add_argument("command", choices=sorted(COMMANDS))
    parser.add_argument("--apply", action="store_true", help="write (without it: a dry run that writes nothing)")
    parser.add_argument("--config", help="the triage configuration (default: the live one)")
    args = parser.parse_args(argv)
    t.DEADLINE = time.time() + 12 * 3600       # the script's gh retries outages only within its run budget
    try:
        projects = configure(args.config or t.CONFIG)
    except (t.ConfigError, RuntimeError) as e:
        print(f"refused: {e}")
        return 2
    run = Run(projects, args.apply)
    try:
        return COMMANDS[args.command](run)
    except Refused as e:
        run.say(f"refused: {e}")
        return 1
    except RuntimeError as e:           # the script's Outage included
        run.say(f"stopped at the first failure: {e}")
        return 1
    finally:
        if args.apply and run.out:
            os.makedirs(DIR, exist_ok=True)
            with open(path(f"{args.command}-{stamp()}.txt"), "w") as f:
                f.write("\n".join(run.out) + "\n")


if __name__ == "__main__":
    sys.exit(main())
