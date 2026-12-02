"""Loads the triage script once for every test file, so that no test can reach live data, a real
process or real time. Not a test module itself (no test_ prefix).

Import it as `import harness` and use `harness.t`; call `harness.reset()` before a test that depends
on the module's per-run globals.
"""
import atexit
import importlib.util
import os
import shutil
import subprocess
import tempfile
import time
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "roadmap-issue-flow", "scripts", "issue-triage.py")

# every path constant of the script; a new one must be added here (a test scans for forgotten ones)
PATHS = ("HOME", "CONFIG", "MIRRORS", "CONTEXT", "LEDGER", "STATE", "LOG")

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


class ExternalCall(BaseException):
    """A test reached a real process (gh, git or claude); fake run, gh, gql or ask_model instead.
    Not an Exception, so the script's `except Exception` cannot swallow it inside a whole round."""


def _refuse(cmd, **kwargs):
    raise ExternalCall(f"a test tried to run {' '.join(map(str, cmd[:2]))}")


# both process sites of the script, run() for gh and git and ask_model() for claude, go through this
t.subprocess = types.SimpleNamespace(run=_refuse, TimeoutExpired=subprocess.TimeoutExpired)


def reset():
    """Restore the module's per-run globals: run budget, search pacing and caches, project registry."""
    t.DEADLINE = time.time() + t.RUN_BUDGET_S
    t.SEARCH_INTERVAL_S = 0
    t._last_search[:] = [0.0]
    t._search_down[:] = [False]
    t._repo_labels.clear()
    t.use_projects([])
