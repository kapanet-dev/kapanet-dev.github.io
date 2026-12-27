import io
import json
import os
import unittest
from unittest.mock import patch

import manage_membership as cli

REF = "abcdefghijklmnopqrst"
APP = "12345678-1234-4567-8123-123456789abc"
SECRET = "fake-secret"


class MembershipTests(unittest.TestCase):
    def setUp(self):
        def start(patcher):
            self.addCleanup(patcher.stop)
            return patcher.start()

        start(
            patch.dict(
                os.environ,
                {"SUPABASE_PROJECT_REF": REF, "SUPABASE_ACCESS_TOKEN": SECRET},
                clear=True,
            )
        )
        self.output = io.StringIO()
        start(patch("sys.stdout", self.output))
        start(patch("sys.stderr", self.output))
        self.https = start(patch.object(cli.http.client, "HTTPSConnection"))
        self.conn = self.https.return_value
        self.response = self.conn.getresponse.return_value.__enter__.return_value
        self.response.status = 201

    def tearDown(self):
        self.assertNotIn(SECRET, self.output.getvalue())

    def confirmed(self, action="block"):
        return cli.main([action, APP, "--confirm", f"{REF}:{action}:{APP}"])

    def test_preview_without_token(self):
        del os.environ["SUPABASE_ACCESS_TOKEN"]
        self.assertEqual(cli.main(["block", APP]), 0)
        self.assertIn(f"--confirm {REF}:block:{APP}", self.output.getvalue())
        self.assertEqual(self.confirmed(), 2)
        self.https.assert_not_called()

    def test_reject_before_connect(self):
        for args in [
            ["approve", APP],
            ["cancel", APP + "'"],
            ["block", APP, SECRET],
            ["block", APP, "--confirm", f"{REF}:cancel:{APP}"],
            ["block", APP, "--confirm", SECRET],
        ]:
            with self.assertRaises(SystemExit) as error:
                cli.main(args)
            self.assertEqual(error.exception.code, 2)
        os.environ["SUPABASE_PROJECT_REF"] = "../bad"
        with self.assertRaises(SystemExit):
            self.confirmed()
        self.https.assert_not_called()

    def test_bound_parameters(self):
        for action in ("cancel", "block", "unblock"):
            self.assertEqual(self.confirmed(action), 0)
            self.https.assert_called_with("api.supabase.com", timeout=20)
            method, path, body, headers = self.conn.request.call_args.args
            self.assertEqual(
                (method, path), ("POST", f"/v1/projects/{REF}/database/query")
            )
            self.assertEqual(headers["Authorization"], "Bearer " + SECRET)
            self.assertEqual(
                json.loads(body),
                {
                    "query": "SELECT member_hub_private.manage_membership($1::uuid, $2::text)",
                    "parameters": [APP, action],
                },
            )
        self.assertEqual(self.conn.request.call_count, 3)

    def test_failure_no_redirect_retry_or_disclosure(self):
        self.response.read.return_value = SECRET.encode()
        for status in (307, 403, 500):
            self.response.status = status
            self.assertEqual(self.confirmed(), 1)
        self.conn.request.side_effect = TimeoutError(SECRET)
        self.assertEqual(self.confirmed(), 1)
        self.assertEqual(self.conn.request.call_count, 4)
        self.assertEqual(self.conn.close.call_count, 4)
