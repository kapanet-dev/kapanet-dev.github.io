# SPDX-License-Identifier: AGPL-3.0-only
"""SECURITY: the rollback baseline comes from protected production state, never from the candidate.

verify_reports(..., stable) takes the protected digest of the current production record (stable.lock) and
publication(..., stable_record) takes that record's protected bytes; both are None only before the first set.
"""

import tempfile
import unittest
from pathlib import Path

import v2_fixtures as fx
from v2_fixtures import v

RECORD = fx.production_record(1)
STABLE = v.sha(RECORD)
OTHER = fx.production_record(1, tag="v1.0.0")


class ProtectedBaseline(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._tmp.cleanup()

    def prepared(self, payload_baseline, drop_rollback=False):
        work = Path(tempfile.mkdtemp(dir=self._tmp.name))
        c = fx.Candidate(work, baseline=payload_baseline)
        raw = c.build()
        bound = v.binding(raw, dict(fx.candidate_identity()), "d" * 64, c.assets)
        reports = {}
        for row in c.final["rows"]:
            e = fx.report(vars(v), c.final, bound, row)
            if drop_rollback:
                e["checks"].pop("rollback", None)
            reports[row] = v.encode(e)
        return raw, bound, reports, {k: v.sha(r) for k, r in reports.items()}

    def test_first_and_later_sets_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = fx.run_flow(vars(v), None, tmp)
        self.assertEqual((first["sequence"], first["baseline_sha256"]), (1, None))
        with tempfile.TemporaryDirectory() as tmp:
            later = fx.run_flow(vars(v), None, tmp, stable_record=RECORD, sequence=2)
        self.assertEqual((later["sequence"], later["baseline_sha256"]), (2, STABLE))

    def test_null_baseline_with_existing_stable_rejected(self):
        raw, bound, reports, expected = self.prepared(None)
        with self.assertRaisesRegex(ValueError, "^protected baseline$"):
            v.verify_reports(raw, bound, reports, expected, STABLE)

    def test_mismatched_baseline_rejected(self):
        raw, bound, reports, expected = self.prepared("6" * 64)
        with self.assertRaisesRegex(ValueError, "^protected baseline$"):
            v.verify_reports(raw, bound, reports, expected, STABLE)
        raw, bound, reports, expected = self.prepared(STABLE)
        with self.assertRaisesRegex(ValueError, "^protected baseline$"):
            v.verify_reports(
                raw, bound, reports, expected, None
            )  # candidate claims a stable set that does not exist

    def test_existing_stable_requires_rollback(self):
        raw, bound, reports, expected = self.prepared(STABLE, drop_rollback=True)
        with self.assertRaisesRegex(ValueError, "^host evidence$"):
            v.verify_reports(raw, bound, reports, expected, STABLE)

    def test_sequence_and_baseline_must_agree(self):
        raw, bound, reports, expected = self.prepared(None)
        result = v.verify_reports(raw, bound, reports, expected, None)
        with self.assertRaisesRegex(ValueError, "^promotion baseline$"):
            v.publication(result, 2, [], None)  # later set without a baseline
        with self.assertRaisesRegex(ValueError, "^promotion baseline$"):
            v.publication(
                result, 2, [], RECORD
            )  # result was verified against no baseline
        raw, bound, reports, expected = self.prepared(STABLE)
        result = v.verify_reports(raw, bound, reports, expected, STABLE)
        with self.assertRaisesRegex(ValueError, "^promotion baseline$"):
            v.publication(result, 1, [], RECORD)  # first set cannot have a baseline
        with self.assertRaisesRegex(ValueError, "^promotion baseline$"):
            v.publication(dict(result, baseline_sha256=None), 2, [], None)
        with self.assertRaisesRegex(ValueError, "^promotion baseline$"):
            v.publication(
                {k: x for k, x in result.items() if k != "baseline_sha256"},
                2,
                [],
                RECORD,
            )
        with self.assertRaisesRegex(ValueError, "^promotion baseline$"):
            v.publication(
                result, 2, [], OTHER
            )  # a different protected record than verify_reports used
        with self.assertRaisesRegex(ValueError, "^promotion baseline$"):
            v.publication(
                result, 2, [], STABLE
            )  # a bare digest is not the protected record
        with self.assertRaisesRegex(ValueError, "^promotion baseline$"):
            v.publication(
                result, 2, [], RECORD.replace(b",", b", ", 1)
            )  # non-canonical bytes
        record = v.encode(v.publication(result, 2, [1], RECORD))
        for row in bound["rows"]:
            v.serve(record, v.sha(record), bound, row)


if __name__ == "__main__":
    unittest.main()
