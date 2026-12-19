# SPDX-License-Identifier: AGPL-3.0-only
"""Check the full Git index from the repository root, without rewriting files."""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
from importlib.metadata import version

# kapa_mcp pins this exact verifier. Check lint, but never reformat its bytes.
VERIFIER = "tools/update_sync/marketplace_v2.py"
DIGEST = "4e83a4f0ec7bd831b95b1e4eafeb68b188a7464f878922aa1ef694de2f58d94d"


def main():
    if version("ruff") != "0.14.10":
        raise SystemExit("Install ruff==0.14.10")
    raw = subprocess.check_output(["git", "ls-files", "-z", "--", "*.py", "*.pyi"])
    files = [os.fsdecode(name) for name in raw.split(b"\0") if name]
    for name in files:
        path = Path(name)
        if path.is_symlink() or not path.is_file():
            raise SystemExit(f"Expected tracked regular file: {name}")
    if (
        VERIFIER not in files
        or hashlib.sha256(Path(VERIFIER).read_bytes()).hexdigest() != DIGEST
    ):
        raise SystemExit(f"Review the cross-repository digest for {VERIFIER}")
    editable = [name for name in files if name != VERIFIER]
    if not editable:
        raise SystemExit("No editable Python files found")
    for args, paths in [(["check"], files), (["format", "--check"], editable)]:
        subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-m",
                "ruff",
                *args,
                "--isolated",
                "--target-version",
                "py312",
                "--no-cache",
                "--",
                *paths,
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
