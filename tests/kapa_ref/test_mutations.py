# SPDX-License-Identifier: AGPL-3.0-only
"""Freeze every atomic branch predicate (including comprehension filters).

Flip one predicate in memory, then replay the unchanged public API tests.
New guards must be registered, and surviving mutations fail CI.
"""

import ast
from pathlib import Path
import types
import unittest
from unittest.mock import patch

import test_refs

FILE = Path(test_refs.api.__file__)
SOURCE = FILE.read_text(encoding="utf-8")
REGISTRY = [
    "not isinstance(s, str)",
    "exam_context == 'edu/2'",
    "GRAMMARS['subquestion'].fullmatch('edu/2/' + s)",
    "pin",
    "grammar.fullmatch(s)",
    "law",
    "law[4]",
    "law",
    "not law[4]",
    "re.search('^law/.*#(?:annex|a[0-9-]+-p)', s)",
    "obj.get('schema') != 'kapa-ref/1'",
    "parsed['id'] != identifier",
    "parsed['no_emit']",
    "obj.get('no_emit')",
    "'hf_commit' in revision",
    "not isinstance(revision['hf_commit'], str)",
    "not HF_PIN.fullmatch(citation)",
    "not law",
    "law[2] != table['lsId']",
    "row['lsiSeq'] == law[3]",
    "not law[4]",
    "len(candidates) > 1",
    "law[4]",
    "d == _iso(law[4])",
    "not candidates",
    "result['status'] == 'effective date required'",
    "result['status'] == 'not found'",
]


def atoms(node):
    if isinstance(node, ast.BoolOp):
        for operand in node.values:
            yield from atoms(operand)
    else:
        yield node


def guards(tree):
    roots = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.If, ast.IfExp, ast.While, ast.Assert)):
            roots.append(node.test)
        elif isinstance(node, ast.comprehension):
            roots.extend(node.ifs)
    return [
        atom
        for root in sorted(roots, key=lambda n: (n.lineno, n.col_offset))
        for atom in atoms(root)
    ]


class MutationTests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual([ast.unparse(n) for n in guards(ast.parse(SOURCE))], REGISTRY)


def check(index):
    def test(self):
        tree = ast.parse(SOURCE)
        target = guards(tree)[index]

        class Flip(ast.NodeTransformer):
            def visit(self, node):
                if node is target:
                    return ast.copy_location(
                        ast.UnaryOp(op=ast.Not(), operand=node), node
                    )
                return super().visit(node)

        mutant = types.ModuleType("mutant")
        mutant.__file__ = str(FILE)
        exec(
            compile(ast.fix_missing_locations(Flip().visit(tree)), str(FILE), "exec"),
            mutant.__dict__,
        )
        with patch.object(test_refs, "api", mutant):
            result = unittest.TestResult()
            unittest.defaultTestLoader.loadTestsFromTestCase(test_refs.References).run(
                result
            )
        self.assertFalse(result.wasSuccessful(), f"survivor: {REGISTRY[index]}")

    return test


for index in range(len(REGISTRY)):
    setattr(MutationTests, f"test_guard_{index:02}", check(index))
