# SPDX-License-Identifier: AGPL-3.0-only
"""Regenerate frozen offline fixtures from sibling checkouts; never filter via parse()."""

import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def lines(path):
    with (ROOT / path).open(encoding="utf-8") as f:
        for number, text in enumerate(f, 1):
            yield f"{path}:{number}", text


def quoted(path, pattern):
    for loc, line in lines(path):
        for match in re.finditer(pattern, line):
            yield {"id": match[1], "at": loc}


def sample(rows, n):
    unique = {r["id"]: r for r in rows}
    if len(unique) < n:
        raise ValueError(f"expected {n} distinct records, found {len(unique)}")
    keys = sorted(unique, key=lambda s: hashlib.sha256(s.encode()).digest())
    return [unique[k] for k in keys[:n]]


def mcp(exam):
    # No literal question IDs in src: pair the actual producer expression with
    # the real question path supplying its interpolation variables.
    src = "kapa_mcp/src/kapa_mcp/readers.py"
    (loc,) = (
        loc
        for loc, line in lines(src)
        if 'f"edu/{number}/{folder}/{directory.name}/{file.stem}"' in line
    )
    repo = f"kapa_edu_{exam}"
    subjects = json.loads((ROOT / repo / "subjects.json").read_bytes())["subjects"]
    for subject in subjects:
        folder = subject["folder"]
        for path in (ROOT / repo / folder).glob("*/[0-9][0-9].tex"):
            if path.stem != "00" and re.fullmatch("[0-9]{1,3}", path.parent.name):
                yield {
                    "id": f"edu/{exam}/{folder}/{path.parent.name}/{path.stem}",
                    "at": loc,
                    "input": path.relative_to(ROOT).as_posix() + ":1",
                }


def freeze():
    knowledge = "kapa_knowledge/"
    catalog = quoted(knowledge + "catalogs/materials.json", r'"id": "([^"]+)"')
    relations = quoted(
        knowledge + "relations/relations.jsonl", r'"(?:src|dst)": "([^"]+)"'
    )
    skills = "kapa_skills/"
    index = skills + "docs/law-index.json"
    version_file = skills + "sources/laws/land-compensation-act/versions/rule.json"
    (doc,) = (
        loc
        for loc, line in lines(skills + "docs/LAW-VERSIONS.md")
        if "86824-20080418.json" in line
    )
    versions = json.loads((ROOT / version_file).read_bytes())
    (row,) = (
        v
        for v in versions["versions"]
        if (v["lsiSeq"], v["efYd"]) == ("86824", "20080418")
    )
    (loc,) = (loc for loc, line in lines(version_file) if '"lsiSeq": "86824"' in line)
    version = {
        "id": f"law/{versions['lsId']}@{row['lsiSeq']}.{row['efYd']}",
        "at": doc,
        "input": loc,
    }
    graph = quoted(skills + "docs/graph.json", r'"(?:src|dst)": "([^"]+)"')
    inventory = "_orchestrator/exam-topics/subq/inventory.json"
    nodes = quoted(inventory, r'"id"\s*:\s*"([^"]+)"')
    return {
        "mcp": sample(mcp(1), 32) + sample(mcp(2), 32),
        "knowledge": sample(catalog, 32) + sample(relations, 32),
        "skills": [version]
        + sample(quoted(index, r'^  "(law/[^"]+)":'), 32)
        + sample(quoted(index, r'^  "(apps@[^"]+)":'), 15)
        + sample((dict(r, id="skill/" + r["id"]) for r in graph), 16),
        "subq": [dict(r, context="edu/2") for r in sample(nodes, 64)],
    }


if __name__ == "__main__":
    fixture = {
        "$comment": "SPDX-License-Identifier: AGPL-3.0-only",
        "sources": freeze(),
    }
    (HERE / "vectors/real.json").write_bytes(
        (json.dumps(fixture, ensure_ascii=False, indent=2) + "\n").encode()
    )
