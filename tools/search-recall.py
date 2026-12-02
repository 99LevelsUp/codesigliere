#!/usr/bin/env python3
"""Recall of the triage script's candidate search per search version (#8, #39): does the search for an issue return
the issues a reference list expects with it? Prints one Markdown table; issue references in it do not link.

    python3 tools/search-recall.py REFERENCE [--config PATH] [--versions 1 2]

REFERENCE has one line per searched issue: `repo#N repo#M [repo#K ...]` searches for repo#N and expects the others,
which must be in the same project; `#` after a space or at the start of a line begins a comment. Each version's
queries for repo#N (the script's own builder) go to the expected issues' repositories through the script's own
hybrid search, at its pace of one search every SEARCH_INTERVAL_S (20 s), so a long list takes calendar time.

It only reads GitHub (issue titles and bodies, search), and it holds the triage lock while it runs: cron rounds skip
instead of competing for the search quota. As in triage, an outage stops the searching; the table shows the pairs it
could not measure as failed or not searched, never as not found.
"""
import argparse, fcntl, importlib.util, os, re, sys

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "skills", "roadmap-issue-flow", "scripts", "issue-triage.py")
KEY_RE = re.compile(r"([\w.-]+)#(\d+)")


class BadReference(ValueError):
    pass


def load_triage():
    spec = importlib.util.spec_from_file_location("issue_triage", SCRIPT)
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    return t


def read_reference(t, path):
    """[(searched key, [expected keys])]; BadReference names the first line that cannot be measured."""
    lines = []
    with open(path) as f:
        for i, line in enumerate(f, 1):
            words = re.sub(r"(^|\s)#.*", "", line).split()
            if not words:
                continue
            keys = []
            for w in words:
                m = KEY_RE.fullmatch(w)
                if not m or m[1] not in t.REPO_PROJECT:
                    raise BadReference(f"reference line {i}: {w!r} is no issue of a configured repository")
                keys.append(t.issue_key(m[1], int(m[2])))
            searched, expected = keys[0], list(dict.fromkeys(keys[1:]))
            if not expected or searched in expected:
                raise BadReference(f"reference line {i}: needs a searched issue and at least one other issue")
            if any(t.proj(k.partition("#")[0]) is not t.proj(searched.partition("#")[0]) for k in expected):
                raise BadReference(f"reference line {i}: the candidate search stays within one project")
            lines.append((searched, expected))
    return lines


def measure(t, lines, versions):
    """{(searched, expected, version): "yes" | "no" | "failed" | "not searched"}."""
    results, hits, down = {}, {}, False      # hits: (repo, query) -> the keys found, or "failed"

    def search(repo, q):
        """The keys found, "failed", or None when an earlier outage stopped the searching."""
        nonlocal down
        if (repo, q) not in hits:
            if down:
                return None
            try:
                hits[(repo, q)] = {t.issue_key(repo, it["number"]) for it in t.hybrid_search(repo, q)}
            except RuntimeError as e:
                hits[(repo, q)], down = "failed", isinstance(e, t.Outage)
                print(f"{repo}: search failed: {t.plain(str(e), 200)}", file=sys.stderr)
        return hits[(repo, q)]

    for searched, expected in lines:
        repo, _, n = searched.partition("#")
        issue, missing = None, "not searched"
        if not down:
            missing = "failed"
            try:
                node = t.gql(t.BRIEF_Q, owner=t.proj(repo).owner, repo=repo, n=int(n))["repository"]
                node = node["issueOrPullRequest"] or {}
                if node.get("__typename") == "Issue":
                    issue = {"title": node["title"], "body": node["body"] or ""}
                else:
                    print(f"{searched}: not an issue", file=sys.stderr)
            except RuntimeError as e:
                down = isinstance(e, t.Outage)
                print(f"{searched}: not readable: {t.plain(str(e), 200)}", file=sys.stderr)
        for version in versions:
            for key in expected:
                if issue is None:
                    results[(searched, key, version)] = missing
                    continue
                found = []
                for q in t.search_queries(issue, version):
                    found.append(search(key.partition("#")[0], q))
                    if isinstance(found[-1], set) and key in found[-1]:
                        break
                if found and isinstance(found[-1], set) and key in found[-1]:
                    outcome = "yes"
                elif all(isinstance(f, set) for f in found):
                    outcome = "no"
                else:
                    outcome = "failed" if "failed" in found else "not searched"
                results[(searched, key, version)] = outcome
    return results


def table(t, lines, versions, results):
    out = ["| Searched | Expected | " + " | ".join(f"Version {v}" for v in versions) + " |",
           "|---|---|" + "---|" * len(versions)]
    for searched, expected in lines:
        for key in expected:
            out.append(f"| {t.ref(searched)} | {t.ref(key)} | "
                       + " | ".join(results[(searched, key, v)] for v in versions) + " |")
    recall = []
    for v in versions:
        cells = [r for (_, _, version), r in results.items() if version == v]
        recall.append(f"{cells.count('yes')}/{cells.count('yes') + cells.count('no')}")
    out.append("| Recall | | " + " | ".join(recall) + " |")
    failed, skipped = (sum(r == what for r in results.values()) for what in ("failed", "not searched"))
    if failed or skipped:
        out += ["", f"Not measured (recall counts the measured pairs only): {failed} failed, {skipped} not searched."]
    return "\n".join(out)


def main(argv=None, t=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("reference", help="file of reference lines: searched issue, then the expected issues")
    ap.add_argument("--config", help="triage configuration (default: the triage script's)")
    ap.add_argument("--versions", type=int, nargs="+", default=[1, 2], help="search versions to compare")
    args = ap.parse_args(argv)
    t = t or load_triage()
    try:
        t.use_projects(t.load_config(args.config or t.CONFIG))
        lines = read_reference(t, args.reference)
    except (t.ConfigError, BadReference, OSError) as e:
        print(e, file=sys.stderr)
        return 2
    os.makedirs(t.HOME, exist_ok=True)
    with open(os.path.join(t.HOME, ".lock"), "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("another run holds the triage lock; try again later", file=sys.stderr)
            return 1
        results = measure(t, lines, args.versions)
    print(table(t, lines, args.versions, results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
