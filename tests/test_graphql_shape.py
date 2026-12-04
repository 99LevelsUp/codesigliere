"""Every GraphQL text the triage script, the park contract and the migration tool send is well formed.

The tests run against a fake GitHub, which never parses the query text, so an unbalanced brace reached the migration's
flag-events query unnoticed (found by a live read on 04.12.2026). This check parses nothing GitHub-specific: it only
asserts that braces, parentheses and brackets of each query constant balance and never close more than they opened.
"""
import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "roadmap-issue-flow", "scripts")
PAIRS = {"}": "{", ")": "(", "]": "["}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def balanced(text):
    stack = []
    for ch in text:
        if ch in "{([":
            stack.append(ch)
        elif ch in PAIRS:
            if not stack or stack.pop() != PAIRS[ch]:
                return False
    return not stack


def graphql_constants(module):
    """Module-level strings that are GraphQL operations or selection fragments."""
    for name, value in vars(module).items():
        if name.isupper() and isinstance(value, str) and ("query" in value or "mutation" in value) and "{" in value:
            yield name, value


class GraphQLShape(unittest.TestCase):
    def test_balanced(self):
        import sys
        sys.path.insert(0, SCRIPTS)
        try:
            modules = [load("flow_contract_shape", os.path.join(SCRIPTS, "flow_contract.py")),
                       load("issue_triage_shape", os.path.join(SCRIPTS, "issue-triage.py")),
                       load("migrate_shape", os.path.join(ROOT, "tools", "migrate-status-model.py"))]
        finally:
            sys.path.remove(SCRIPTS)
        seen = 0
        for module in modules:
            for name, text in graphql_constants(module):
                seen += 1
                with self.subTest(module=module.__name__, constant=name):
                    self.assertTrue(balanced(text), f"{name} has unbalanced brackets")
        self.assertGreater(seen, 5)

    def test_flag_events_query_is_complete(self):
        migrate = load("migrate_shape2", os.path.join(ROOT, "tools", "migrate-status-model.py"))
        self.assertTrue(balanced(migrate.FLAG_EVENTS_Q))


if __name__ == "__main__":
    unittest.main()
