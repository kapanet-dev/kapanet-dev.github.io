"""Local operator CLI. Preview unless the complete target is confirmed."""

import argparse
import http.client
import json
import os
import re
import sys
from uuid import UUID

SQL = "SELECT member_hub_private.manage_membership($1::uuid, $2::text)"


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. See --help.\n")


def submit(project, application, action, token):
    body = json.dumps({"query": SQL, "parameters": [application, action]})
    conn = http.client.HTTPSConnection("api.supabase.com", timeout=20)
    try:
        conn.request(
            "POST",
            f"/v1/projects/{project}/database/query",
            body,
            {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        with conn.getresponse() as response:
            return response.status in (200, 201)
    finally:
        conn.close()


def main(argv=None):
    parser = Parser(allow_abbrev=False)
    parser.add_argument("action", choices=("cancel", "block", "unblock"))
    parser.add_argument("application_id", type=UUID)
    parser.add_argument(
        "--confirm",
        metavar="PROJECT:ACTION:UUID",
        help="Submit only with the exact preview confirmation",
    )
    args = parser.parse_args(argv)
    project = os.environ.get("SUPABASE_PROJECT_REF", "")
    if not re.fullmatch("[a-z0-9]{20}", project):
        parser.error("Invalid SUPABASE_PROJECT_REF")
    application = str(args.application_id)
    target = f"{project}:{args.action}:{application}"
    if args.confirm is None:
        print(f"Preview only. To submit, append --confirm {target}")
        return 0
    if args.confirm != target:
        parser.error("Confirmation mismatch")
    token = os.environ.get("SUPABASE_ACCESS_TOKEN", "")
    if not re.fullmatch("[!-~]+", token):
        print("Missing or invalid SUPABASE_ACCESS_TOKEN.", file=sys.stderr)
        return 2
    try:
        if submit(project, application, args.action, token):
            print("SQL request succeeded.")
            return 0
    except (OSError, http.client.HTTPException, ValueError):
        pass
    print(
        "Request failed or outcome unknown. Check status before retrying.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
