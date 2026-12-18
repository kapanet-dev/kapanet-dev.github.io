# SPDX-License-Identifier: AGPL-3.0-only
import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "tools/kapa_ref"
sys.path.insert(0, str(TOOLS))
import kapa_ref as api  # noqa: E402 - isolated tests must prepend the local tools directory first


def vectors(name):
    return json.loads((TOOLS / f"vectors/{name}.json").read_bytes())["vectors"]


class References(unittest.TestCase):
    def test_valid(self):
        for row in vectors("valid"):
            with self.subTest(row=row):
                obj = api.parse(row["input"], exam_context=row.get("context"))
                self.assertEqual(obj["id"], row["id"])
                self.assertEqual(obj["revision"].get("hf_commit"), row.get("hf_commit"))
                self.assertEqual(obj["no_emit"], row["no_emit"])
                if row["no_emit"]:
                    with self.assertRaises(ValueError):
                        api.emit(dict(obj, no_emit=False))
                else:
                    self.assertEqual(
                        api.emit(obj),
                        row["id"]
                        if "context" in row
                        else row.get("emitted", row["input"]),
                    )

    def test_invalid(self):
        for raw in [*vectors("invalid"), None]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                api.parse(raw)
        for raw, ctx in [("a/19/01#q1", "edu/1"), ("a/19/01", "edu/2")]:
            with self.assertRaises(ValueError):
                api.parse(raw, exam_context=ctx)

    def test_emit_revalidates(self):
        sha = "a" * 40
        hf = api.parse("hf/datasets/o/r")
        for base, fields in [
            (hf, {"id": hf["id"] + "@" + sha}),
            (hf, {"schema": 1}),
            (hf, {"no_emit": True}),
            (hf, {"revision": {"hf_commit": 10**39}}),
            (hf, {"revision": {"hf_commit": "abc"}}),
            (api.parse("issue/i"), {"revision": {"hf_commit": sha}}),
        ]:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                api.emit(dict(base, **fields))

    def test_real_ids(self):
        # MCP reader's file tokens; subq/inventory.json node and question_id;
        # knowledge SCHEMA.md's case/catalog forms; skills LAW-VERSIONS.md rule example.
        for raw in [
            "edu/2/appraisal_practice/19/01",
            "case/광주고등법원/(전주)2017누1853",
            "faq/molit/lawgo/2284827",
            "law/009471@86824.20080418",
            "law/000061@277077#a16",
            "apps@2100000229230#100-1",
        ]:
            self.assertEqual(api.parse(raw)["id"], raw)
        self.assertEqual(
            api.parse("appraisal_practice/19/01#q1", exam_context="edu/2")["id"],
            "edu/2/appraisal_practice/19/01#q1",
        )

    def test_law_lookup(self):
        table = {
            "lsId": "011023",
            "versions": [
                {"lsiSeq": "155005", "efYd": "20150604"},
                {"lsiSeq": "155005", "efYd": "20141204"},
                {"lsiSeq": "1", "efYd": "20080418"},
            ],
        }
        base = "law/011023@155005"
        self.assertEqual(
            api.resolve_law(base, table),
            {
                "status": "effective date required",
                "candidate_dates": ["2014-12-04", "2015-06-04"],
            },
        )
        for raw, date in [
            (base + ".20150604#a4", "2015-06-04"),
            ("law/011023@1", "2008-04-18"),
        ]:
            self.assertEqual(
                api.resolve_law(raw, table),
                {"status": "resolved", "effective_date": date},
            )
        for raw in ["law/011023@2", base + ".20141205"]:
            self.assertEqual(api.resolve_law(raw, table), {"status": "not found"})
        for raw in ["law/011023", "law/000001@155005"]:
            with self.assertRaises(ValueError):
                api.resolve_law(raw, table)

    def test_frozen_sources(self):
        sources = json.loads((TOOLS / "vectors/real.json").read_bytes())["sources"]
        self.assertEqual(set(sources), {"mcp", "knowledge", "skills", "subq"})
        for rows in sources.values():
            self.assertEqual(len({r["id"] for r in rows}), 64)
            for row in rows:
                with self.subTest(row=row):
                    self.assertRegex(row["at"], r"^.+:[1-9][0-9]*$")
                    parsed = api.parse(row["id"], exam_context=row.get("context"))
                    prefix = "edu/2/" if row.get("context") else ""
                    self.assertEqual(parsed["id"], prefix + row["id"])

    def test_canonicalization(self):
        base = "law/011023@155005"
        versions = [{"lsiSeq": "155005", "efYd": d} for d in ["20141204", "20150604"]]
        table = {"lsId": "011023", "versions": versions}
        self.assertEqual(
            api.canonicalize_law(base, table),
            {
                "status": "effective date required",
                "candidate_dates": ["2014-12-04", "2015-06-04"],
            },
        )
        self.assertEqual(
            api.canonicalize_law(base + ".20150604#a2", table), base + ".20150604#a2"
        )
        table["versions"] = versions[1:]
        self.assertEqual(api.canonicalize_law(base, table), base + ".20150604")
        self.assertEqual(
            api.canonicalize_law(base + "#a4-2", table), base + ".20150604#a4-2"
        )
        with self.assertRaises(ValueError):
            api.emit(api.parse(base))
        table["versions"] = []
        self.assertEqual(
            api.canonicalize_law(base, table),
            {"status": "effective date required", "candidate_dates": []},
        )

    def test_law_vectors(self):
        for row in json.loads((TOOLS / "vectors/valid.json").read_bytes())[
            "canonicalize_law"
        ]:
            table = {
                "lsId": "011023",
                "versions": [{"lsiSeq": "155005", "efYd": d} for d in row["dates"]],
            }
            self.assertEqual(api.canonicalize_law(row["input"], table), row["expected"])
