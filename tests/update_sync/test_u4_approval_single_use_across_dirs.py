# SPDX-License-Identifier: AGPL-3.0-only
"""P2 gate (2): a U4 approval is consumed once, durably, before any trial runs; production refuses it."""

import os
import tempfile
import threading
import unittest
from pathlib import Path

import v2_fixtures as fx
from v2_fixtures import v

RUN, ATTEMPT = 20, 1


class SingleUse(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        c = fx.Candidate(self.tmp)
        self.raw = c.build()
        self.bound = v.binding(
            self.raw, dict(fx.candidate_identity()), "d" * 64, c.assets
        )
        self.grant = v.encode(
            dict(
                schema=2,
                audience="kapa-u4",
                binding=self.bound,
                run=RUN,
                attempt=ATTEMPT,
                expires=100,
            )
        )
        self.ledger_dir = self.tmp / "ledger"
        self.ledger_dir.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def consume(self, ledger=None, run=RUN, attempt=ATTEMPT, grant=None):
        grant = grant or self.grant
        v.consume_trial(
            grant,
            v.sha(grant),
            self.bound,
            run,
            attempt,
            90,
            ledger or v.DirectoryLedger(self.ledger_dir),
        )

    def trial(self, name):
        """A rehearsal in a fresh directory: consumption first, then the callback."""
        directory = self.tmp / name
        directory.mkdir()
        self.consume()
        (directory / "ran").write_text("x")

    def test_reuse_in_new_directory_rejected(self):
        self.trial("first")
        with self.assertRaisesRegex(ValueError, "^approval already used$"):
            self.trial("second")
        self.assertFalse((self.tmp / "second" / "ran").exists())
        self.assertEqual(sorted(os.listdir(self.ledger_dir)), [f"u4-{RUN}-{ATTEMPT}"])

    def test_new_ledger_object_and_process_restart_rejected(self):
        self.consume(v.DirectoryLedger(self.ledger_dir))
        with self.assertRaisesRegex(ValueError, "^approval already used$"):
            self.consume(v.DirectoryLedger(str(self.ledger_dir)))

    def test_concurrent_runs_single_winner(self):
        results, barrier = [], threading.Barrier(8)

        def worker():
            barrier.wait()
            try:
                self.consume()
                results.append("ok")
            except ValueError as error:
                results.append(str(error))

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(results), ["approval already used"] * 7 + ["ok"])

    def test_failed_trial_still_consumes(self):
        with self.assertRaises(RuntimeError):
            self.consume()
            raise RuntimeError("trial crashed after consumption")
        with self.assertRaisesRegex(ValueError, "^approval already used$"):
            self.consume()

    def test_second_approval_for_same_attempt_rejected(self):
        self.consume()
        other = v.encode(
            dict(
                schema=2,
                audience="kapa-u4",
                binding=self.bound,
                run=RUN,
                attempt=ATTEMPT,
                expires=99,
            )
        )
        with self.assertRaisesRegex(ValueError, "^approval already used$"):
            self.consume(grant=other)

    def test_retry_attempt_cannot_reuse(self):
        self.consume()
        with self.assertRaisesRegex(ValueError, "^expired or wrong rehearsal$"):
            self.consume(attempt=ATTEMPT + 1)
        with self.assertRaisesRegex(ValueError, "^expired or wrong rehearsal$"):
            self.consume(run=RUN + 1)

    def test_ledger_must_be_a_real_directory(self):
        with self.assertRaisesRegex(ValueError, "^ledger unavailable$"):
            v.DirectoryLedger(self.tmp / "missing")

        class Liar:
            def claim(self, key, record):
                return "yes"

        with self.assertRaisesRegex(ValueError, "^approval already used$"):
            self.consume(Liar())

    def test_production_serve_refuses_valid_u4_approval(self):
        self.consume()
        for row in self.bound["rows"]:
            with self.assertRaisesRegex(ValueError, "^setup_required$"):
                v.serve(self.grant, v.sha(self.grant), self.bound, row)
        # Even dressed as a production record, approval-only fields are refused.
        hybrid = v.decode(self.grant)
        hybrid.update(
            audience="kapa-production",
            reports={r: "0" * 64 for r in self.bound["rows"]},
            sequence=1,
            withdrawn_sequences=[],
            notes_url="https://kapanet-dev.github.io/updates/sets/1/",
        )
        raw = v.encode(hybrid)
        with self.assertRaisesRegex(ValueError, "^setup_required$"):
            v.serve(raw, v.sha(raw), self.bound, "linux-x86-64-claude")


if __name__ == "__main__":
    unittest.main()
