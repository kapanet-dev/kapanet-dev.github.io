# SPDX-License-Identifier: AGPL-3.0-only
"""Syntax and offline version selection for kapa-ref/1. No repository lookups."""

from datetime import date
import json
from pathlib import Path
import re

_SCHEMA = json.loads(Path(__file__).with_name("kapa-ref-1.schema.json").read_bytes())
GRAMMARS = {
    name: re.compile(rule["pattern"]) for name, rule in _SCHEMA["$defs"].items()
}
HF_PIN = re.compile(r"(hf/datasets/[^@]+)@([0-9a-fA-F]{40})")
LAW_VERSION = re.compile(r"(law/([0-9]{6}))@([0-9]+)(?:\.([0-9]{8}))?(#.*)?")


def parse(s, *, exam_context=None) -> dict:
    """Parse a citation; only exam_context='edu/2' enables local node IDs."""
    if not isinstance(s, str):
        raise ValueError("expected a string")
    if exam_context == "edu/2" and GRAMMARS["subquestion"].fullmatch("edu/2/" + s):
        s = "edu/2/" + s
    revision = {}
    pin = HF_PIN.fullmatch(s)
    if pin:
        s, digest = pin.groups()
        revision["hf_commit"] = digest.lower()
    for grammar in GRAMMARS.values():
        if grammar.fullmatch(s):
            break
    else:
        raise ValueError("invalid logical ID")
    law = LAW_VERSION.fullmatch(s)
    if law and law[4]:
        date.fromisoformat(_iso(law[4]))
    no_emit = False
    if (law and not law[4]) or re.search(r"^law/.*#(?:annex|a[0-9-]+-p)", s):
        no_emit = True
    return {
        "schema": "kapa-ref/1",
        "id": s,
        "source": re.split("[/@]", s, maxsplit=1)[0],
        "revision": revision,
        "no_emit": no_emit,
    }


def emit(obj) -> str:
    """Serialize an ID, not its provenance. Never trust a caller's no_emit=False."""
    if obj.get("schema") != "kapa-ref/1":
        raise ValueError("unexpected schema")
    identifier = obj["id"]
    parsed = parse(identifier)
    if parsed["id"] != identifier:
        raise ValueError("citation is not a logical ID")
    if parsed["no_emit"] or obj.get("no_emit"):
        raise ValueError("read-only legacy reference")
    revision = obj["revision"]
    if "hf_commit" in revision:
        citation = f"{identifier}@{revision['hf_commit']}"
        if not isinstance(revision["hf_commit"], str) or not HF_PIN.fullmatch(citation):
            raise ValueError("invalid HF citation")
        return f"{identifier}@{revision['hf_commit'].lower()}"
    return identifier


def _iso(compact):
    return f"{compact[:4]}-{compact[4:6]}-{compact[6:]}"


def resolve_law(identifier, table):
    """Resolve against one skills versions file ({lsId, versions: [{lsiSeq, efYd}]})."""
    law = LAW_VERSION.fullmatch(parse(identifier)["id"])
    if not law or law[2] != table["lsId"]:
        raise ValueError("expected a version of the supplied law")
    candidates = sorted(
        {_iso(row["efYd"]) for row in table["versions"] if row["lsiSeq"] == law[3]}
    )
    if not law[4] and len(candidates) > 1:
        return {"status": "effective date required", "candidate_dates": candidates}
    if law[4]:
        candidates = [d for d in candidates if d == _iso(law[4])]
    if not candidates:
        return {"status": "not found"}
    return {"status": "resolved", "effective_date": candidates[0]}


def canonicalize_law(identifier, version_table):
    """Return a dated ID, or a diagnostic with candidate dates. Preserve locators."""
    result = resolve_law(identifier, version_table)
    if result["status"] == "effective date required":
        return result
    if result["status"] == "not found":
        return {"status": "effective date required", "candidate_dates": []}
    law = LAW_VERSION.fullmatch(identifier)
    compact = result["effective_date"].replace("-", "")
    dated = f"{law[1]}@{law[3]}.{compact}{law[5] or ''}"
    parse(dated)  # Validate the effective date supplied by the table.
    return dated
