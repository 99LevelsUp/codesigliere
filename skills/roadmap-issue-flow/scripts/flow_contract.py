"""The park contract of the roadmap flow (#66): one place that says what "waiting", "answered", "park" and "clear"
mean, so triage, the questioner and the dispatcher cannot read the owner's questions and answers differently (66-R8).

A step that needs the owner parks: it writes its step record (a comment with its marker) ending in a `## Decision`
section, sets the issue field `Question` to `Waiting` (the flag) and leaves Status and Next step alone. The owner
answers over Telegram (a relayed comment the questioner writes), in his own comment on the issue, or by clearing the
flag by hand. This module holds:
  - the `## Decision` grammar (parse_decision, render_decision) and its decision stamp, which binds answers to the
    questions they answer, because records are edited in place;
  - the fixed questions triage asks itself (reject_block, outside_idea_block);
  - the skeleton of a relayed comment (render_relayed, parse_relayed);
  - which record holds the current decision (newest_step_record), the answers after it (answers_after), whether
    it is settled (settlement) and which relayed comment holds the answer that counts (answer_comment);
  - the owner's own words (owner_comment) and what a step checks before it takes an issue (is_waiting, take_check,
    with the approval line of an outside idea and its text digest);
  - the flag's writers and reader (set_flag, clear_flag, flag_value).

Standard library only, no I/O at import and no paths: the scripts load it by path from their own directory, and the
GitHub writers take the caller's gql, so this module never holds a token. Comments have the shape the triage script's
load_issue reads (GraphQL): author{login}, authorAssociation, createdAt, body, and for the contract also lastEditedAt
and url.
"""
import hashlib
import json
import re
from collections import namedtuple
from datetime import datetime, timezone

MARK_PREFIX = "<!-- roadmap-issue-flow:"
RELAYED_MARK = MARK_PREFIX + "relayed -->"
TRUSTED_AUTHORS = ("OWNER", "MEMBER", "COLLABORATOR")
# GitHub's duplicate marking: a comment that reads "Duplicate of #N" marks its issue as a duplicate of #N in the same
# repository. Triage posts it bare from DUPLICATE_MARKING, the one exception to the marker rule: GitHub ignores the
# marking behind a marker line (39-R16's test, owner's decision of 02.12.2026). A comment that reads so (any case,
# surrounding blanks ignored), bare or behind a marker line as triage posted it before, by anyone working on the
# repository is triage's own write: never a step record, the owner's words or a mention. The owner writing the same
# text himself is read the same way.
DUPLICATE_MARKING = "Duplicate of #{number}"
DUPLICATE_MARKING_RE = re.compile(r"(?:%s[\w-]+ -->\s*)?Duplicate of #(\d+)" % re.escape(MARK_PREFIX), re.I)

# the flag: the user-level issue field and its one option (empty = nothing waits for the owner)
FLAG_FIELD, FLAG_OPTION = "Question", "Waiting"
# hex digits of a decision's or a question's fingerprint (in the stamp and, cut to six, in Telegram's button data)
FINGERPRINT_HEX = 12
# hex digits of the title-and-body digest in the kept decisions and the Flag row: 128 bits, so an outside author who
# controls the text cannot search for another text with the same digest (48 bits took hours on one GPU)
TEXT_DIGEST_HEX = 32

OPEN, ANSWERED, OWN_COMMENT, HAND_CLEARED, UNPARSABLE = "Open", "Answered", "OwnComment", "HandCleared", "Unparsable"
# state: one of the five above; letters: the recorded answers so far, question number -> option letter;
# comment: the owner's comment that settled it (OwnComment only)
Settlement = namedtuple("Settlement", "state letters comment")
# when a decision was written (aware UTC datetime) and the fingerprint of its questions
Stamp = namedtuple("Stamp", "time fingerprint")

LINE_BREAK_RE = re.compile(r"[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]")      # every break a renderer may treat as a line end
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
TIME_RE = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ"
DATE_RE = re.compile(r"\d\d\.\d\d\.\d{4}")
COMMENT_LINK_RE = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/issues/\d+#issuecomment-(\d+)")


def login(user):
    return (user or {}).get("login", "ghost")


def is_duplicate_marking(body):
    """Whether a comment is GitHub's duplicate marking as triage posts it (bare) or posted it before 39-R16's test
    (behind the duplicate marker line)."""
    return bool(DUPLICATE_MARKING_RE.fullmatch((body or "").strip()))


def owner_comment(c, owner):
    """Whether a comment of a loaded issue holds the owner's own words: his login, no marker, not the duplicate
    marking."""
    return (c["authorAssociation"] in TRUSTED_AUTHORS and login(c["author"]) == owner
            and not c["body"].startswith(MARK_PREFIX) and not is_duplicate_marking(c["body"]))


def by_owner(c, owner):
    """Whether a comment was posted by the owner's account (agents post his records and relayed answers with it)."""
    return c.get("authorAssociation") in TRUSTED_AUTHORS and login(c.get("author")) == owner


def _text(body):
    return (body or "").replace("\r\n", "\n")


def _time(value):
    """A GitHub timestamp ("2026-12-04T10:00:00Z") as an aware datetime."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _written_time(value):
    """A time written into a comment body (a decision stamp, a relayed header) as an aware datetime, or None when the
    date does not exist (2026-02-30): such a stamp or header reads as unparsable for that comment only, so one typo in
    a hand-built comment never stops the round."""
    try:
        return _time(value)
    except ValueError:
        return None


def _utc(when):
    if not isinstance(when, datetime) or when.tzinfo is None:
        raise ValueError("a decision stamp needs an aware datetime")
    return when.astimezone(timezone.utc).replace(microsecond=0)


def _hex(value, digits):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()[:digits]


# the `## Decision` grammar (owner's decisions of 03.12.2026, #66): the section runs from the last `## Decision` heading
# of a comment to the next `## ` heading or the end; `## Decided` is another heading and never a decision
#
#   ## Decision
#   <!-- decision-stamp: 2026-12-04T10:00:00Z 0123456789ab -->
#
#   ### Q1. How should the daily summary show waiting issues?
#   Settles: 111-R3
#   - (a) Counts only: one line and the re-ask button. **(recommended: stays one line at any volume)**
#   - (b) Counts plus up to five issue numbers.
#
# Questions are numbered 1..n, Settles (requirement ids or `none`) is required, Kind (reject, outside-idea) only in the
# blocks triage builds, options run (a), (b), ... with at least two, exactly one option carries the recommended marker
# at its end, and no text is empty. Any other line in the section is an error, so a malformed option never drops out
# unseen. Model text cannot write the heading: the triage script's neutralise() folds it into one paragraph and strips
# every leading marker.
DECISION_HEADING = "## Decision"
STAMP_RE = re.compile(r"<!-- decision-stamp: (%s) ([0-9a-f]{%d}) -->" % (TIME_RE, FINGERPRINT_HEX))
QUESTION_RE = re.compile(r"### Q([1-9]\d*)\.(?:[ \t]+(.*))?")
OPTION_RE = re.compile(r"- \(([a-z])\)(?:[ \t]+(.*))?")
RECOMMENDED_MARK = "**(recommended:"
RECOMMENDED_RE = re.compile(r"(.*?)[ \t]*\*\*\(recommended:(.*)\)\*\*")
FIELD_LINE_RE = re.compile(r"(Settles|Kind):(.*)")
KINDS = ("reject", "outside-idea")


def _section(body):
    """(1-based number of the last `## Decision` heading line, the lines of its section), or None."""
    lines = _text(body).split("\n")
    heads = [i for i, line in enumerate(lines) if line.rstrip() == DECISION_HEADING]
    if not heads:
        return None
    start = heads[-1]
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start + 1, lines[start + 1:end]


def _stamp_line(lines):
    """The section's first non-blank line, when it is meant as the stamp (its index), else None."""
    i = next((i for i, line in enumerate(lines) if line.strip()), None)
    return i if i is not None and lines[i].startswith("<!-- decision-stamp:") else None


def parse_decision(body):
    """The `## Decision` of a comment body as (questions, errors). No heading: (None, []). Each question is
    {number, title, settles, kind, options}, each option {letter, title, reason}, reason being the recommendation's
    reason or None; errors name the line and the broken rule, and a block with any error is not asked."""
    found = _section(body)
    if found is None:
        return None, []
    heading, lines = found
    questions, errors, q = [], [], None

    def error(n, rule):
        errors.append((n, f"line {n}: {rule}"))

    def finish(q):
        if q is None:
            return
        if q["settles"] is None:
            error(q["line"], f"no Settles line in Q{q['number']}")
        if len(q["options"]) < 2:
            error(q["line"], f"fewer than two options in Q{q['number']}")
        if not q["recommended"]:
            error(q["line"], f"no recommended option in Q{q['number']}")
        for n in q["recommended"][1:]:
            error(n, f"several recommended options in Q{q['number']}")

    stamp_at = _stamp_line(lines)
    for i, raw in enumerate(lines):
        n, line = heading + 1 + i, raw.rstrip()
        if not line.strip():
            continue
        if i == stamp_at:
            if not STAMP_RE.fullmatch(line):
                error(n, "malformed decision stamp")
            continue
        m = QUESTION_RE.fullmatch(line)
        if m:
            finish(q)
            number, title = int(m[1]), (m[2] or "").strip()
            if number != len(questions) + 1:
                error(n, f"number gap: Q{number} where Q{len(questions) + 1} belongs")
            if not title:
                error(n, "empty text")
            q = dict(number=number, title=title, settles=None, kind=None, options=[], line=n, recommended=[])
            questions.append(q)
            continue
        m = OPTION_RE.fullmatch(line) if q else None
        if m:
            letter, text, reason = m[1], (m[2] or "").strip(), None
            expected = chr(ord("a") + len(q["options"]))
            if letter != expected:
                error(n, f"letter gap: ({letter}) where ({expected}) belongs")
            if RECOMMENDED_MARK in text:
                r = RECOMMENDED_RE.fullmatch(text)
                if r is None:
                    error(n, "the recommended marker must end the option line")
                else:
                    text, reason = r[1].strip(), r[2].strip()
                    q["recommended"].append(n)
                    if not reason:
                        error(n, "empty text")
            if not text:
                error(n, "empty text")
            q["options"].append({"letter": letter, "title": text, "reason": reason})
            continue
        m = FIELD_LINE_RE.fullmatch(line) if q else None
        if m:
            name, value = m[1].lower(), m[2].strip()
            if q["options"]:
                error(n, f"{m[1]} comes before the options")
            elif q[name] is not None:
                error(n, f"a second {m[1]} line in Q{q['number']}")
            elif not value:
                error(n, "empty text")
                q[name] = ""
            elif name == "kind" and value not in KINDS:
                error(n, f"unknown Kind (one of {', '.join(KINDS)})")
                q[name] = ""
            else:
                q[name] = value
            continue
        error(n, "not part of the decision grammar")
    finish(q)
    if not questions:
        error(heading, "no questions")
    out = [{"number": q["number"], "title": q["title"], "settles": q["settles"], "kind": q["kind"] or None,
            "options": q["options"]} for q in questions]
    return out, [text for _, text in sorted(errors)]


def recommended_letter(q):
    """The letter of the option a question recommends (⭐ and 👍 follow it), or None."""
    return next((o["letter"] for o in q["options"] if o.get("reason") is not None), None)


def _norm(text):
    return " ".join(str(text or "").split())


def _core(q):
    """What a question asks, normalised: its text, its options' letters and texts, and the recommended letter, which ⭐
    and 👍 follow; not the reason, Settles or Kind."""
    return [_norm(q["title"]), [[o["letter"], _norm(o["title"])] for o in q["options"]], recommended_letter(q)]


def question_fingerprint(q):
    return _hex(_core(q), FINGERPRINT_HEX)


def decision_fingerprint(questions):
    return _hex([[q["number"], *_core(q)] for q in questions], FINGERPRINT_HEX)


def stamp_text(stamp):
    return f"{stamp.time.astimezone(timezone.utc).strftime(TIME_FORMAT)} {stamp.fingerprint}"


def render_decision(questions, now, old_stamp=None):
    """The `## Decision` section for questions, with its decision stamp right under the heading. The stamp keeps
    old_stamp's time when the questions are unchanged (pass the stamp of the block it replaces only while that block is
    still open, so a rewrite never drops an answer given meanwhile); otherwise it is now. Raises ValueError for
    questions that would not read back as given."""
    fingerprint = decision_fingerprint(questions)
    when = old_stamp.time if old_stamp and old_stamp.fingerprint == fingerprint else now
    lines = [DECISION_HEADING, f"<!-- decision-stamp: {stamp_text(Stamp(_utc(when), fingerprint))} -->"]
    for q in questions:
        lines += ["", f"### Q{q['number']}. {q['title']}", f"Settles: {q['settles']}"]
        if q.get("kind"):
            lines.append(f"Kind: {q['kind']}")
        for o in q["options"]:
            mark = f" **(recommended: {o['reason']})**" if o.get("reason") is not None else ""
            lines.append(f"- ({o['letter']}) {o['title']}{mark}")
    text = "\n".join(lines)
    parsed, errors = parse_decision(text)
    given = [{"number": q["number"], "title": q["title"], "settles": q["settles"], "kind": q.get("kind"),
              "options": [{"letter": o["letter"], "title": o["title"], "reason": o.get("reason")}
                          for o in q["options"]]} for q in questions]
    if errors or parsed != given:
        raise ValueError(f"not a valid decision: {'; '.join(errors) or 'it would not read back as given'}")
    return text


def decision_stamp(body, comment):
    """The stamp of the comment's `## Decision` (None without one). A block without a valid stamp of its own questions
    (written by hand, or edited after stamping) dates from the comment's last edit (lastEditedAt, else createdAt) with
    the fingerprint of what it holds now (None when it does not parse)."""
    found = _section(body)
    if found is None:
        return None
    questions, errors = parse_decision(body)
    fingerprint = None if errors else decision_fingerprint(questions)
    i = _stamp_line(found[1])
    m = STAMP_RE.fullmatch(found[1][i].rstrip()) if i is not None else None
    when = _written_time(m[1]) if m else None
    if when and fingerprint and m[2] == fingerprint:
        return Stamp(when, fingerprint)
    return Stamp(_time(comment.get("lastEditedAt") or comment["createdAt"]), fingerprint)


# the letters of the script-built questions' answers, for triage's guards and the questioner's closing
REJECT_CLOSE, REJECT_DECLINE = "a", "b"
OUTSIDE_APPROVE, OUTSIDE_CLOSE = "a", "b"


def _question(kind, title, recommended, reason, other):
    return [{"number": 1, "title": title, "settles": "none", "kind": kind,
             "options": [{"letter": "a", "title": recommended, "reason": reason},
                         {"letter": "b", "title": other, "reason": None}]}]


def reject_block():
    """Triage's fixed question for its Reject (69-R5); "close" is recommended (the owner's choice of 03.12.2026).
    No outside text: the questioner may show it as it is."""
    return _question("reject", "Close this issue as not planned, as triage proposes?", "Close as not planned.",
                     "triage gives its reason for the Reject in this record", "Keep the issue (decline the Reject).")


def outside_idea_block():
    """Triage's fixed question for an idea from an outside author (69-R6); "approve" is recommended (the owner's
    choice of 03.12.2026). No outside text."""
    return _question("outside-idea", "Approve this idea from an outside author for the flow?",
                     "Approve for the flow.", "an outside idea reaches no step without the owner's approval",
                     "Close as not planned.")


# the skeleton of a relayed comment (#114; one that does not parse is still the owner's decision): the marker, a fixed
# heading, the step record and the decision stamp it answers, and one line per answer. Only the meaning is model text:
# the caller neutralises it (the triage script's neutralise), and no field may hold a line break, so no answer can write
# a line of its own.
#
#   <!-- roadmap-issue-flow:relayed -->
#   ## Owner's answers (relayed by Codesigliere)
#
#   Answers to https://github.com/o/r/issues/7#issuecomment-1 (decision stamp 2026-12-04T10:00:00Z 0123456789ab)
#
#   - Q1 (a) Close as not planned. · Telegram · 04.12.2026 · sender 4242: Close it, it repeats #12.
RELAYED_HEADING = "## Owner's answers (relayed by Codesigliere)"
RELAYED_HEADER_RE = re.compile(r"Answers to (%s) \(decision stamp (%s) ([0-9a-f]{%d})\)"
                               % (COMMENT_LINK_RE.pattern, TIME_RE, FINGERPRINT_HEX))
ANSWER_RE = re.compile(r"- Q([1-9]\d*) \(([a-z])\) (.+?) · ([A-Za-z]+) · (\d\d\.\d\d\.\d{4}) · sender (\d+): (.+)")


def parse_relayed(body):
    """A relayed comment in the skeleton as {record, stamp, answers}, each answer {q, letter, title, channel, date,
    sender, meaning}; None for anything else (the owner's decision in an unverified form)."""
    lines = [line.rstrip() for line in _text(body).rstrip().split("\n")]
    if len(lines) < 6 or lines[:3] != [RELAYED_MARK, RELAYED_HEADING, ""] or lines[4] != "":
        return None
    header = RELAYED_HEADER_RE.fullmatch(lines[3])
    answers = [ANSWER_RE.fullmatch(line) for line in lines[5:]]
    when = header and _written_time(header[3])
    if when is None or not all(answers):
        return None
    return {"record": header[1], "stamp": Stamp(when, header[4]),
            "answers": [{"q": int(m[1]), "letter": m[2], "title": m[3], "channel": m[4], "date": m[5],
                         "sender": m[6], "meaning": m[7]} for m in answers]}


def unreadable_time(body):
    """Whether a decision stamp or a relayed header in body names a time whose date does not exist (read as
    unparsable; the caller logs it)."""
    text = _text(body)
    return any(_written_time(m[1]) is None for m in re.finditer(r"<!-- decision-stamp: (%s) " % TIME_RE, text)) or any(
        _written_time(m[3]) is None for m in RELAYED_HEADER_RE.finditer(text))


def render_relayed(series):
    """The body of a relayed comment for series {record: link to the step record's comment, stamp: the decision stamp
    it answers, answers: [{q, letter, title, channel, date, sender, meaning}]}. Raises ValueError for a field with a
    line break or anything that would not read back as given."""
    fields = [series["record"], *(str(a.get(k, "")) for a in series["answers"] for k in
                                  ("letter", "title", "channel", "date", "sender", "meaning"))]
    if any(LINE_BREAK_RE.search(str(f)) for f in fields):
        raise ValueError("a relayed field holds a line break")
    for a in series["answers"]:
        if not (type(a["q"]) is int and a["q"] > 0 and DATE_RE.fullmatch(a["date"]) and a["meaning"]):
            raise ValueError("a relayed answer needs a question number, a date dd.mm.yyyy and a meaning")
    body = "\n".join([RELAYED_MARK, RELAYED_HEADING, "",
                      f"Answers to {series['record']} (decision stamp {stamp_text(series['stamp'])})", "",
                      *(f"- Q{a['q']} ({a['letter']}) {a['title']} · {a['channel']} · {a['date']} · "
                        f"sender {a['sender']}: {a['meaning']}" for a in series["answers"])])
    expected = {"record": series["record"], "stamp": Stamp(_utc(series["stamp"].time), series["stamp"].fingerprint),
                "answers": [{k: a[k] for k in ("q", "letter", "title", "channel", "date", "sender", "meaning")}
                            for a in series["answers"]]}
    if parse_relayed(body) != expected:
        raise ValueError("the relayed answers would not read back as given")
    return body


def _comment_number(link):
    m = COMMENT_LINK_RE.fullmatch(link or "")
    return int(m[1]) if m else None


def newest_step_record(comments, owner, marks=None):
    """Of the comments of the owner's account that start with one of marks (default: any marker but relayed) and hold
    a `## Decision`, the one whose decision was written last by its stamp, not by its position: records are edited in
    place. None when there is none."""
    best = None
    for i, c in enumerate(comments):
        body = _text(c.get("body"))
        if (not by_owner(c, owner) or body.startswith(RELAYED_MARK)
                or not body.startswith(tuple(marks) if marks else MARK_PREFIX)):
            continue
        stamp = decision_stamp(body, c)
        if stamp is not None and (best is None or (stamp.time, i) > best[0]):
            best = (stamp.time, i), c
    return best and best[1]


def answers_after(record, comments, owner):
    """What the owner said after the decision of record, as (series, own comments). Series: his relayed series that
    point to the record and name its current stamp (a series naming another stamp of it is ignored). Own comments: his
    own words, and his relayed comments without the skeleton or about another record (still his decision),
    created after the stamp's time. Other accounts never count."""
    series, own = _answers(record, comments, owner)
    return [s for s, _ in series], own


def _answers(record, comments, owner):
    """answers_after with each series paired with the comment that holds it."""
    stamp = decision_stamp(record["body"], record)
    if stamp is None:
        return [], []
    target = _comment_number(record.get("url"))
    series, own = [], []
    for c in comments:
        if not by_owner(c, owner):
            continue
        after = _time(c["createdAt"]) > stamp.time
        if _text(c.get("body")).startswith(RELAYED_MARK):
            found = parse_relayed(c["body"])
            if found is not None and target is not None and _comment_number(found["record"]) == target:
                if found["stamp"] == stamp:
                    series.append((found, c))
            elif after:
                own.append(c)
        elif after and owner_comment(c, owner):
            own.append(c)
    return series, own


def _first_answers(decision, series):
    """({question: (letter, comment)}, valid letters per question): the first valid answer to each question of
    decision ((questions, errors) of parse_decision) among series, (series, comment) pairs in order."""
    questions, errors = decision
    valid = {q["number"]: {o["letter"] for o in q["options"]} for q in questions or ()} if not errors else {}
    first = {}
    for s, c in series:
        for a in s["answers"]:
            if a["letter"] in valid.get(a["q"], ()):
                first.setdefault(a["q"], (a["letter"], c))
    return first, valid


def answer_comment(decision, record, comments, owner, question=1):
    """The owner's relayed comment that holds the answer settlement counts for question of record's decision (the
    first valid one), or None."""
    first, _ = _first_answers(decision, _answers(record, comments, owner)[0])
    return first.get(question, (None, None))[1]


def settlement(decision, answers, own_comments, flag, park_complete):
    """Whether a decision ((questions, errors) of parse_decision) is settled (66-R4), from GitHub's evidence only:
    Answered when every question has a valid answer in the series (the first answer of a question wins), else
    OwnComment when the owner wrote after it, else HandCleared when the flag is empty (False, not None: a repository
    without the field never clears it) on a complete park, else Unparsable or Open. The evidence comes first because the
    job that settles a question clears the flag itself."""
    first, valid = _first_answers(decision, ((s, None) for s in answers))
    letters = {q: letter for q, (letter, _) in first.items()}
    if valid and len(letters) == len(valid):
        return Settlement(ANSWERED, letters, None)
    if own_comments:
        return Settlement(OWN_COMMENT, letters, min(own_comments, key=lambda c: _time(c["createdAt"])))
    if flag is False and park_complete:
        return Settlement(HAND_CLEARED, letters, None)
    return Settlement(UNPARSABLE if not valid else OPEN, letters, None)


# a step's own question when the step comes back to it (owner's answers 2A and 3B of 04.12.2026, #70): a park is
# complete once the flag was set after the decision's stamp (the issue's timeline holds the event); a record whose flag
# was never set (the step stopped between the record and the flag) is parked again, and a flag cleared after it was set,
# by anyone with write access, is the owner's decision "everything as recommended". Triage's own questions (a Kind
# line) are settled by triage, never here.
RESUME, AS_RECOMMENDED, REPARK, WAIT, BROKEN = "resume", "as-recommended", "re-park", "wait", "unparsable"
# action: one of the five above; letters: question number -> option letter the step works in (RESUME: the recorded
# answers, possibly none after his own comment; AS_RECOMMENDED: the recorded ones plus the recommended option of every
# other question); settled: the Settlement it rests on
Resume = namedtuple("Resume", "action letters settled")
FLAG_SET_EVENTS = ("IssueFieldAddedEvent", "IssueFieldChangedEvent")
# the issue's newest issue-field changes (oldest first): IssueFieldAddedEvent when the flag is set, Removed when cleared
FIELD_EVENT = "id createdAt issueField{... on IssueFieldCommon{name}}"
FLAG_EVENTS_Q = ("query($id:ID!){node(id:$id){... on Issue{timelineItems(last:50,itemTypes:[ISSUE_FIELD_ADDED_EVENT,"
                 "ISSUE_FIELD_CHANGED_EVENT,ISSUE_FIELD_REMOVED_EVENT]){nodes{__typename "
                 f"... on IssueFieldAddedEvent{{{FIELD_EVENT}}} ... on IssueFieldChangedEvent{{{FIELD_EVENT}}} "
                 f"... on IssueFieldRemovedEvent{{{FIELD_EVENT}}}}}}}}}}}}}")


def flag_events(gql, issue_id):
    """The flag's changes in an issue's timeline, oldest first, as FLAG_EVENTS_Q returns them (__typename, id,
    createdAt, issueField); gql(query, **variables) returns GraphQL's data."""
    nodes = (((((gql(FLAG_EVENTS_Q, id=issue_id) or {}).get("node") or {}).get("timelineItems") or {}).get("nodes"))
             or ())
    return [n for n in nodes if ((n or {}).get("issueField") or {}).get("name") == FLAG_FIELD]


def flag_set_since(events, when):
    """Whether the flag was set at or after when (an aware datetime; GitHub's times have whole seconds, like a
    decision stamp) by one of events (FLAG_EVENTS_Q nodes)."""
    return any((e or {}).get("__typename") in FLAG_SET_EVENTS and ((e.get("issueField") or {}).get("name")
                                                                    == FLAG_FIELD)
               and _time(e["createdAt"]) >= when for e in events or ())


def step_resume(decision, answers, own_comments, flag, events, stamp):
    """What a step does with its own newest question when it comes back to it: decision is (questions, errors) of
    parse_decision, answers and own_comments come from answers_after, flag is the issue's flag (None where the
    repository has no field Question), events its flag events (flag_events) and stamp the decision's stamp. RESUME
    with the answers (a relayed series for every question, or his own comment, which settles the whole series), else
    BROKEN for a question that does not parse, WAIT while the flag is set or cannot be, REPARK when the flag was never
    set after the stamp, AS_RECOMMENDED when it was set and is cleared now. Raises ValueError for triage's own
    questions."""
    questions, errors = decision
    if any(q.get("kind") for q in questions or ()):
        raise ValueError("triage's own questions are settled by triage, not by a step")
    complete = bool(stamp) and flag_set_since(events, stamp.time)
    s = settlement(decision, answers, own_comments, flag, complete)
    if s.state in (ANSWERED, OWN_COMMENT):
        return Resume(RESUME, s.letters, s)
    if errors or not questions:
        return Resume(BROKEN, s.letters, s)
    if s.state == HAND_CLEARED:
        letters = {q["number"]: s.letters.get(q["number"]) or recommended_letter(q) for q in questions}
        return Resume(AS_RECOMMENDED, letters, s)
    return Resume(REPARK if flag is False else WAIT, s.letters, s)


def as_recommended_lines(decision, resume, date):
    """The `## Decided` lines of the questions a hand-clear settled as recommended (not those with a recorded answer):
    one per question, its option and the reason, date dd.mm.yyyy of the clear."""
    questions, _ = decision
    if resume.action != AS_RECOMMENDED or not DATE_RE.fullmatch(date):
        raise ValueError("not a hand-clear, or not a date dd.mm.yyyy")
    out = []
    for q in questions:
        if q["number"] in resume.settled.letters:
            continue
        letter = resume.letters[q["number"]]
        title = next(o["title"] for o in q["options"] if o["letter"] == letter)
        out.append(f"- Q{q['number']} ({letter}) {title} As recommended: the flag was cleared by hand on {date}, "
                   "which counts as the owner's decision \"everything as recommended\".")
    return out


# a triage record's Decisions table and its Flag row: triage's own question waits with the flag it set, or, where the
# repository had no field Question, with the "not set" row, and that open question counts as waiting like a flagged one
DECISIONS_RE = re.compile(r"(?:(?<=\n\n)|\A)### Decisions of this triage\n\n((?:\|[^\n]*\n)+)")
FLAG_WAITING = "Waiting (set by triage)"
FLAG_NOT_SET = "not set: issue field Question missing in "
FLAG_ROW_RE = re.compile(r"^\| Flag \| (Waiting \(set by triage\)|not set: issue field Question missing in \S+) \| "
                         r"(.*) \|$", re.M)


def flag_row(body):
    """The Flag row of a triage record's Decisions table, or None: a row-like line elsewhere is model text, so it can
    never say "not set" and hide a flag cleared by hand."""
    m = DECISIONS_RE.search(body or "")
    return m and FLAG_ROW_RE.search(body, m.start(1), m.end(1))


def unflagged_question(record_body):
    """Whether a triage record holds triage's own question with the "not set" Flag row: the issue waits for the owner
    with an empty flag, until triage settles the question."""
    body = _text(record_body)
    row = flag_row(body)
    questions, errors = parse_decision(body)
    return bool(row and row[1].startswith(FLAG_NOT_SET) and questions and not errors and len(questions) == 1
                and questions[0]["kind"] in KINDS)


def is_waiting(item, record_body=None):
    """Whether an issue waits for the owner: the flag is set, or its newest triage record (record_body) holds triage's
    own question with the "not set" Flag row; and it is not an umbrella (umbrellas are never flagged)."""
    return (item.get("flag") is True or unflagged_question(record_body)) and not item.get("subs_total")


# what a question asks of whoever lists the owner's questions (the questioner's summary, triage's chat line): it waits
# for him, it was answered "close as not planned" and waits to be closed (the flag stays until the issue is closed,
# owner's answer 1A of 04.12.2026, #70), or it is settled
WAITING, AWAITING_CLOSE, SETTLED = "waiting", "answered, waiting to be closed", "answered"
CLOSE_LETTERS = {"reject": REJECT_CLOSE, "outside-idea": OUTSIDE_CLOSE}


def awaits_close(decision, settled):
    """Whether a decision ((questions, errors) of parse_decision) is triage's own question (a Reject or an outside
    idea) whose settlement is the answer "close as not planned": the issue keeps its flag until it is closed."""
    questions, errors = decision
    return bool(questions and not errors and len(questions) == 1 and questions[0]["kind"] in CLOSE_LETTERS
                and settled and settled.state == ANSWERED
                and settled.letters.get(1) == CLOSE_LETTERS[questions[0]["kind"]])


def question_state(item, record_body, decision, settled):
    """How an issue's newest question stands: AWAITING_CLOSE (awaits_close), SETTLED (answered, by a relayed series,
    his own comment or the flag cleared by hand), WAITING (is_waiting and not settled), or None (nothing waits, or an
    umbrella). record_body is the newest triage record's body; decision and settled (a Settlement or None) belong to
    the newest step record."""
    if item.get("subs_total"):
        return None
    if settled is not None and awaits_close(decision, settled):
        return AWAITING_CLOSE
    if settled is not None and settled.state in (ANSWERED, OWN_COMMENT, HAND_CLEARED):
        return SETTLED
    return WAITING if is_waiting(item, record_body) else None


def text_digest(title, body):
    """The digest of an issue's title and body that kept decisions carry (triage writes it, steps check it)."""
    def norm(text):
        return (text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    return _hex([norm(title), norm(body)], TEXT_DIGEST_HEX)


# the owner's settled answers that triage carries forward in every later triage record, one bullet each, in a section of
# their own; only a line inside it counts (model text in a record is one neutralised paragraph and can start neither a
# heading nor a bullet). The approval of an outside idea holds while its digest matches the title and body (the owner's
# decision of 04.12.2026: a changed idea is asked about again); triage marks it superseded after a change.
KEPT_HEADING = "### Owner decisions kept"
KEPT_RE = re.compile(r"(?:(?<=\n\n)|\A)%s\n\n((?:- [^\n]*(?:\n|\Z))+)" % re.escape(KEPT_HEADING))
SUPERSEDED = "; superseded by a change of the title or body"
APPROVAL_RE = re.compile(r"- Outside idea approved on (\d\d\.\d\d\.\d{4}) \(([^()\s]+)\); valid while the title and body "
                         r"are unchanged \(digest ([0-9a-f]{%d})\)(%s)?" % (TEXT_DIGEST_HEX, re.escape(SUPERSEDED)))


def approval_line(date, link, digest):
    """The kept line of an approved outside idea: date dd.mm.yyyy, link to the answer, digest from text_digest."""
    line = (f"- Outside idea approved on {date} ({link}); valid while the title and body are unchanged "
            f"(digest {digest})")
    m = APPROVAL_RE.fullmatch(line)
    if not (m and not m[4] and DATE_RE.fullmatch(date)):
        raise ValueError("not an approval line")
    return line


def supersede_approval(line):
    return line if line.endswith(SUPERSEDED) else line + SUPERSEDED


def kept_lines(record_body):
    """The lines of a triage record's kept decisions, in order."""
    m = KEPT_RE.search(_text(record_body))
    return m[1].rstrip("\n").split("\n") if m else []


def approval_holds(record_body, title, body):
    """Whether the newest approval of an outside idea in a triage record still holds for this title and body: None
    without an approval, False when it is superseded or its digest differs."""
    found = [m for m in map(APPROVAL_RE.fullmatch, kept_lines(record_body)) if m]
    if not found:
        return None
    return not found[-1][4] and found[-1][3] == text_digest(title, body)


# the owner's decline of triage's Reject, kept in the record: triage proposes no Reject while a kept decline has the
# digest of the current title and body; triage and the questioner write the same line
DECLINE_RE = re.compile(r"- Reject declined on (\d\d\.\d\d\.\d{4}) \(([^()\s]+)\); not proposed again until the title "
                        r"or body changes \(digest ([0-9a-f]{%d})\)" % TEXT_DIGEST_HEX)


def decline_line(date, link, digest):
    """The kept line of a declined Reject: date dd.mm.yyyy, link to the answer, digest from text_digest."""
    line = (f"- Reject declined on {date} ({link}); not proposed again until the title or body changes "
            f"(digest {digest})")
    if not (DECLINE_RE.fullmatch(line) and DATE_RE.fullmatch(date)):
        raise ValueError("not a decline line")
    return line


def decline_holds(record_body, title, body):
    """Whether a kept decline in a triage record has the digest of this title and body (False without a record)."""
    digest = text_digest(title, body)
    return any(m and m[3] == digest for m in map(DECLINE_RE.fullmatch, kept_lines(record_body)))


# the owner cleared the flag of triage's outside-idea question by hand: no approval; while his decline of the Reject
# holds, the idea waits in Next step Reject without a question or the flag, for him to close by hand
NOT_APPROVED_RE = re.compile(r"- Outside idea not approved on (\d\d\.\d\d\.\d{4}) \(flag cleared by hand\); not taken "
                             r"into any step")
NOT_APPROVED_AGAIN_RE = re.compile(
    r"- Outside idea not approved again on (\d\d\.\d\d\.\d{4}) \(flag cleared by hand\) while the Reject decline holds "
    r"\(digest ([0-9a-f]{%d})\); left in Next step Reject without the flag for the owner to close by hand"
    % TEXT_DIGEST_HEX)


def not_approved_line(date):
    """The kept line of an outside idea the owner did not approve (he cleared its flag by hand): date dd.mm.yyyy."""
    line = f"- Outside idea not approved on {date} (flag cleared by hand); not taken into any step"
    if not (NOT_APPROVED_RE.fullmatch(line) and DATE_RE.fullmatch(date)):
        raise ValueError("not a non-approval line")
    return line


def not_approved_again_line(date, digest):
    """The kept line of an outside idea not approved again while the Reject decline with digest holds."""
    line = (f"- Outside idea not approved again on {date} (flag cleared by hand) while the Reject decline holds (digest "
            f"{digest}); left in Next step Reject without the flag for the owner to close by hand")
    if not (NOT_APPROVED_AGAIN_RE.fullmatch(line) and DATE_RE.fullmatch(date)):
        raise ValueError("not a non-approval line")
    return line


def not_approved_again_holds(record_body, title, body):
    """Whether a kept second non-approval in a triage record has the digest of this title and body."""
    digest = text_digest(title, body)
    return any(m and m[2] == digest for m in map(NOT_APPROVED_AGAIN_RE.fullmatch, kept_lines(record_body)))


def take_check(item, record_body, title, body):
    """What a step checks just before it takes an issue (66-R7), on the freshly loaded issue and its newest triage
    record: "ok", or why not: "flagged" (the flag, or triage's own question with the "not set" Flag row), "umbrella"
    (it has sub-issues) or "approval-stale" (an approved outside idea whose title or body changed: the step does not
    start and sets Next step Triage, so triage asks again)."""
    if item.get("flag") or unflagged_question(record_body):
        return "flagged"
    if item.get("subs_total"):
        return "umbrella"
    if approval_holds(record_body, title, body) is False:
        return "approval-stale"
    return "ok"


# the flag's writers (verified live on 03.12.2026): the input is inlined, because the caller's gql passes only scalar
# variables. No payload field of these mutations is documented, so they select clientMutationId, which every GitHub
# mutation payload has.
SET_FLAG = ("mutation($issue:ID!,$field:ID!,$option:ID!){setIssueFieldValue(input:{issueId:$issue,"
            "issueFields:[{fieldId:$field,singleSelectOptionId:$option}]}){clientMutationId}}")
CLEAR_FLAG = ("mutation($issue:ID!,$field:ID!){deleteIssueFieldValue(input:{issueId:$issue,fieldId:$field})"
              "{clientMutationId}}")
# the issue's field values for the issue queries (verified live on 04.12.2026)
FIELD_VALUES = ("issueFieldValues(first:25){nodes{... on IssueFieldSingleSelectValue{name "
                "field{... on IssueFieldCommon{name}}}}}")


def _mutate(gql, name, query, **variables):
    result = gql(query, **variables)
    if not isinstance(result, dict) or result.get("errors") or result.get(name) is None:
        raise RuntimeError(f"{name} failed: {str(result.get('errors') if isinstance(result, dict) else result)[:300]}")
    return result[name]


def set_flag(gql, issue_id, field_id, option_id):
    """Sets the flag (option Waiting of the field Question). gql(query, **variables) returns GraphQL's data."""
    return _mutate(gql, "setIssueFieldValue", SET_FLAG, issue=issue_id, field=field_id, option=option_id)


def clear_flag(gql, issue_id, field_id):
    return _mutate(gql, "deleteIssueFieldValue", CLEAR_FLAG, issue=issue_id, field=field_id)


def flag_value(node):
    """Whether an issue node read with FIELD_VALUES holds the flag."""
    for value in ((node.get("issueFieldValues") or {}).get("nodes") or ()):
        if ((value or {}).get("field") or {}).get("name") == FLAG_FIELD:
            return value.get("name") == FLAG_OPTION
    return False
