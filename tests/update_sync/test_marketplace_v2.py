# SPDX-License-Identifier: AGPL-3.0-only
"""Every gate() in the verifier has a fault that it alone rejects.

For each gate reason: the original module rejects the fault with that reason, and an in-memory
mutant with only that gate removed accepts the whole transaction. Mutants never touch disk.
"""

import ast
import inspect
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import v2_fixtures as fx
from v2_fixtures import v

# Faults that stop early because later steps need the data the fault removes.
EARLY = {"empty rows", "promotion sequence", "baseline"}


def gate_reasons(tree):
    return [
        n.args[1].value
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id == "gate"
    ]


class Gates(unittest.TestCase):
    def test_happy_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            promotion = fx.run_flow(vars(v), None, tmp)
        self.assertEqual(promotion["audience"], "kapa-production")
        self.assertEqual(
            set(promotion["reports"]), {"linux-x86-64-claude", "windows-x86-64-claude"}
        )

    def test_gate_reasons_unique(self):
        reasons = gate_reasons(ast.parse(inspect.getsource(v)))
        self.assertEqual(len(reasons), len(set(reasons)))

    def test_cli_entry_point(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = fx.Candidate(tmp)
            raw = c.build()
            payload = Path(tmp) / "payload.v2.json"
            payload.write_bytes(raw)
            cmd = [sys.executable, "-I", "-B", v.__file__, str(payload), str(c.assets)]
            ok = subprocess.run(cmd, capture_output=True, check=False)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            out = json.loads(ok.stdout)
            self.assertEqual(out["payload_sha256"], v.sha(raw))
            self.assertEqual(
                out["verifier_sha256"], v.sha(Path(v.__file__).read_bytes())
            )
            (c.assets / fx.LINUX_CORE).write_bytes(b"tampered")
            bad = subprocess.run(cmd, capture_output=True, check=False)
            self.assertEqual(bad.returncode, 1)
            self.assertEqual(
                json.loads(bad.stdout), {"ok": False, "reason": "asset bytes"}
            )


def register(reason):
    def test(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "^" + reason + "$"):
                fx.run_flow(vars(v), reason, tmp)
        tree = ast.parse(inspect.getsource(v))
        found = []

        class Disable(ast.NodeTransformer):
            def visit_Call(self, n):
                if (
                    isinstance(n.func, ast.Name)
                    and n.func.id == "gate"
                    and n.args[1].value == reason
                ):
                    found.append(n)
                    return ast.copy_location(ast.Constant(None), n)
                return self.generic_visit(n)

        Disable().visit(tree)
        self.assertEqual(len(found), 1)
        ns = {"__name__": "v2_mutant"}
        exec(compile(tree, "<v2-mutant>", "exec"), ns)
        with tempfile.TemporaryDirectory() as tmp:
            fx.run_flow(ns, reason, tmp)

    setattr(Gates, "test_mutant_" + reason.replace(" ", "_"), test)


for _reason in gate_reasons(ast.parse(inspect.getsource(v))):
    register(_reason)
