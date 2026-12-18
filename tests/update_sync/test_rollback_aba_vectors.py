# SPDX-License-Identifier: AGPL-3.0-only
"""A -> B -> A rollback vectors (tools/update_sync/fixtures/rollback_aba.v2.json) through the real verifier.

The chain runs every step as one full transaction with the canonical functions; publication receives
the protected bytes of the previous step's record. Each vector then replays one refused move against
that state and must fail with its exact gate reason.
"""

import ast
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import v2_fixtures as fx
from v2_fixtures import v

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "tools/update_sync/fixtures/rollback_aba.v2.json"
)
RAW = FIXTURE.read_bytes()
DATA = v.decode(RAW)
STEPS = {s["name"]: s for s in DATA["chain"]}
STAGE_FUNCTIONS = ("binding", "consume_trial", "verify_reports", "publication", "serve")


class Chain:
    def __init__(self, tmp):
        self.tmp = Path(tmp)
        (self.tmp / "ledger").mkdir()
        self.ledger = v.DirectoryLedger(self.tmp / "ledger")
        self.done = {}
        for step in DATA["chain"]:
            self.done[step["name"]] = self.promote(step)

    def stable(self, name):
        return None if name is None else v.sha(self.done[name]["record"])

    def record(self, name):
        return None if name is None else self.done[name]["record"]

    def candidate(self, step, baseline):
        spec = DATA["sets"][step["set"]]
        work = Path(tempfile.mkdtemp(dir=self.tmp))
        with mock.patch.object(fx, "TAG", spec["tag"]):
            c = fx.Candidate(work, baseline=baseline)
            c.payload["release"]["commit"] = spec["commit"]
            c.payload["pins"] = dict(spec["pins"])
            c.payload["vendor"] = c.payload["knowledge_skills"] = spec["pins"][
                "kapa_skills"
            ]
            c.bundles = {
                repo: fx.bundle_bytes(pin) for repo, pin in spec["pins"].items()
            }
            raw = c.build()
            identity = dict(fx.candidate_identity(), **c.final["release"])
        return raw, c.final, v.binding(raw, identity, spec["package_sha256"], c.assets)

    @staticmethod
    def reports(payload, bound, drop=()):
        out = {}
        for row in payload["rows"]:
            e = fx.report(vars(v), payload, bound, row)
            for check in drop:
                e["checks"].pop(check)
            out[row] = v.encode(e)
        return out, {k: v.sha(r) for k, r in out.items()}

    @staticmethod
    def grant(bound, u4):
        return v.encode(
            dict(
                schema=2,
                audience="kapa-u4",
                binding=bound,
                run=u4["run"],
                attempt=u4["attempt"],
                expires=100,
            )
        )

    def trial(self, grant, bound, u4):
        v.consume_trial(
            grant, v.sha(grant), bound, u4["run"], u4["attempt"], 90, self.ledger
        )

    def promote(self, step):
        stable = self.stable(step["baseline"])
        raw, payload, bound = self.candidate(step, stable)
        grant = self.grant(bound, step["u4"])
        self.trial(grant, bound, step["u4"])
        reports, expected = self.reports(payload, bound)
        result = v.verify_reports(raw, bound, reports, expected, stable)
        record = v.encode(
            v.publication(
                result,
                step["sequence"],
                step["withdrawn"],
                self.record(step["baseline"]),
            )
        )
        for row in bound["rows"]:
            v.serve(record, v.sha(record), bound, row)
        return dict(bound=bound, grant=grant, result=result, record=record)

    def run(self, vec):
        stage = vec["stage"]
        if stage == "serve":
            bound = self.done[vec["binding"]]["bound"]
            for row in bound["rows"]:
                v.serve(
                    self.done[vec["record"]]["record"],
                    self.stable(vec["stable"]),
                    bound,
                    row,
                )
        elif stage == "verify_reports":
            raw, payload, bound = self.candidate(
                STEPS[vec["step"]], self.stable(vec["payload_baseline"])
            )
            reports, expected = self.reports(payload, bound, vec.get("drop_checks", ()))
            v.verify_reports(raw, bound, reports, expected, self.stable(vec["stable"]))
        elif stage == "publication":
            v.publication(
                self.done[vec["step"]]["result"],
                vec["sequence"],
                vec["withdrawn"],
                self.record(vec["stable"]),
            )
        elif stage == "consume_trial":
            bound = self.done[vec["step"]]["bound"]
            grant = (
                self.done[vec["grant_of"]]["grant"]
                if "grant_of" in vec
                else self.grant(bound, vec["u4"])
            )
            self.trial(grant, bound, vec["u4"])
        else:
            raise AssertionError("unknown stage " + stage)


class RollbackABA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.chain = Chain(cls._tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_chain_promotes_a_then_b_then_a_then_c(self):
        done = self.chain.done
        a1, b2, a3, c4 = (v.decode(done[n]["record"]) for n in ("A1", "B2", "A3", "C4"))
        self.assertEqual([r["sequence"] for r in (a1, b2, a3, c4)], [1, 2, 3, 4])
        self.assertEqual(
            [r["baseline_sha256"] for r in (a1, b2, a3, c4)],
            [None] + [v.sha(done[n]["record"]) for n in ("A1", "B2", "A3")],
        )
        self.assertEqual(
            [r["withdrawn_sequences"] for r in (a1, b2, a3, c4)], [[], [], [2], [2]]
        )
        # Rollback re-promotes A's release identity, not A's earlier record.
        self.assertEqual(
            a1["binding"]["candidate"]["tag"], a3["binding"]["candidate"]["tag"]
        )
        self.assertNotEqual(
            b2["binding"]["candidate"]["tag"], a3["binding"]["candidate"]["tag"]
        )
        self.assertNotEqual(done["A1"]["record"], done["A3"]["record"])
        self.assertEqual(
            sorted(p.name for p in (Path(self._tmp.name) / "ledger").iterdir()),
            ["u4-20-1", "u4-21-1", "u4-22-1", "u4-23-1"],
        )

    def test_fixture_shape(self):
        self.assertEqual(DATA["contract"], {"schema": v.SCHEMA, "layout": v.LAYOUT})
        for spec in DATA["sets"].values():
            self.assertEqual(sorted(spec["pins"]), list(v.REPOS))
            self.assertTrue(
                all(v.hexid(p, 40) for p in spec["pins"].values())
                and v.hexid(spec["commit"], 40)
            )
            self.assertTrue(v.hexid(spec["package_sha256"]))
        names = [s["name"] for s in DATA["chain"]]
        self.assertEqual(
            [s["sequence"] for s in DATA["chain"]], list(range(1, len(names) + 1))
        )  # fixture keeps the high-water
        self.assertTrue(
            all(
                s["baseline"] is None if i == 0 else s["baseline"] == names[i - 1]
                for i, s in enumerate(DATA["chain"])
            )
        )
        ids = [x["id"] for x in DATA["vectors"]]
        self.assertEqual(len(ids), len(set(ids)))
        gates = {
            n.args[1].value
            for n in ast.walk(ast.parse(Path(v.__file__).read_text(encoding="utf-8")))
            if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "gate"
        }
        for vec in DATA["vectors"]:
            self.assertIn(vec["expect"], gates, vec["id"])

    def test_vectors_depend_on_their_gate(self):
        """With only the expected gate removed (in memory), the vector no longer fails with that reason."""
        source = Path(v.__file__).read_text(encoding="utf-8")
        for vec in DATA["vectors"]:
            tree = ast.parse(source)

            class Disable(ast.NodeTransformer):
                def visit_Call(self, n):
                    if (
                        getattr(n.func, "id", None) == "gate"
                        and n.args[1].value == vec["expect"]
                    ):
                        return ast.copy_location(ast.Constant(None), n)
                    return self.generic_visit(n)

            Disable().visit(tree)
            ns = {"__name__": "v2_mutant"}
            exec(compile(tree, "<v2-mutant>", "exec"), ns)
            with (
                self.subTest(vector=vec["id"]),
                mock.patch.multiple(v, **{k: ns[k] for k in STAGE_FUNCTIONS}),
            ):
                try:
                    self.chain.run(vec)
                except ValueError as error:
                    self.assertNotEqual(
                        str(error), vec["expect"]
                    )  # caught again only by an independent gate

    def test_fixture_has_no_local_or_legacy_identity(self):
        text = RAW.decode("ascii")
        for word in (
            "pacappkor",
            "kapa_edu_",
            "kapa-plugin",
            "GIGABYTE",
            ":\\",
            "/home/",
            "/Users/",
            "file:",
        ):
            self.assertNotIn(word, text)


def register(vec):
    def test(self):
        with self.assertRaisesRegex(ValueError, "^" + re.escape(vec["expect"]) + "$"):
            self.chain.run(vec)

    test.__doc__ = vec["why"]
    setattr(RollbackABA, "test_vector_" + vec["id"].replace("-", "_"), test)


for _vec in DATA["vectors"]:
    register(_vec)


if __name__ == "__main__":
    unittest.main()
