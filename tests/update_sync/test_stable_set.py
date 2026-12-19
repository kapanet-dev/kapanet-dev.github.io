# SPDX-License-Identifier: AGPL-3.0-only
"""Stable set announcements (tools/update_sync/stable_set.py).

Records are built with the real marketplace_v2.publication, so the hub pages and stable.lock are checked
against the same bytes kapa_mcp's promotion writes as the Release asset promotion.v2.json.
"""

import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/update_sync"))
import marketplace_v2 as v
import stable_set as ss

REPO_ROOT = Path(__file__).resolve().parents[2]
ROWS = {"linux-x86-64": "1" * 64, "windows-x86-64": "2" * 64}


@patch("stable_set.time.sleep")
@patch("stable_set.urllib.request.urlopen")
class AnonymousRetry(unittest.TestCase):
    url = "https://api.github.com/example"

    def error(self, code, headers):
        return ss.HTTPError(self.url, code, "blocked", headers, io.BytesIO())

    @patch("stable_set.time.time", return_value=100)
    def test_retry(self, now, request, sleep):
        for code, headers, delay in [
            (403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "108"}, 8),
            (429, {"Retry-After": "30"}, 30),
            (403, {"Retry-After": "Thu, 01 Jan 1970 00:01:43 GMT"}, 3),
        ]:
            request.reset_mock()
            sleep.reset_mock()
            request.side_effect = [self.error(code, headers), io.BytesIO(b"asset")]
            self.assertEqual(ss.fetch(self.url, "application/octet-stream"), b"asset")
            sleep.assert_called_once_with(delay)
            self.assertEqual(request.call_count, 2)
            for call in request.call_args_list:
                self.assertEqual(
                    dict(call.args[0].header_items()),
                    {
                        "User-agent": "stable-set-check",
                        "Accept": "application/octet-stream",
                    },
                )

    def test_stop(self, request, sleep):
        for code, headers, exception in [
            (403, {}, ss.HTTPError),
            (404, {"Retry-After": "1"}, ss.HTTPError),
            (429, {"Retry-After": "31"}, ValueError),
            (429, {"Retry-After": "bad"}, ValueError),
        ]:
            request.reset_mock()
            request.side_effect = self.error(code, headers)
            with self.assertRaises(exception):
                ss.fetch(self.url)
            request.assert_called_once()
        sleep.assert_not_called()

    def test_exhaustion(self, request, sleep):
        request.side_effect = [self.error(429, {}) for _ in range(2)]
        with self.assertRaisesRegex(ValueError, "Retry verification"):
            ss.fetch(self.url)
        sleep.assert_called_once_with(5)
        self.assertEqual(request.call_count, 2)


def record(sequence, tag="v0.3.0", previous=None, withdrawn=()):
    """Bytes of a production record exactly as promote_candidate writes promotion.v2.json."""
    candidate = dict(
        repo="kapanet-dev/kapa_mcp",
        workflow=".github/workflows/candidate-stage.yml",
        run=7,
        attempt=1,
        tag=tag,
        commit="c" * 40,
        artifact_id=11,
        artifact_sha256="b" * 64,
    )
    bound = dict(
        candidate=candidate,
        payload_sha256="0" * 64,
        package_sha256="d" * 64,
        rows=dict(ROWS),
    )
    result = dict(
        schema=2,
        audience="kapa-production",
        binding=bound,
        reports={k: "9" * 64 for k in ROWS},
        baseline_sha256=None if previous is None else v.sha(previous),
    )
    return v.encode(v.publication(result, sequence, list(withdrawn), previous))


class Hub:
    """A throwaway hub tree with the real templates."""

    def __init__(self, tmp):
        self.root = Path(tmp)
        (self.root / "docs").mkdir()
        self.n = 0

    def add(self, raw, release_id=None, asset_id=None, **kw):
        self.n += 1
        release_id = 100 + self.n if release_id is None else release_id
        asset_id = 900 + self.n if asset_id is None else asset_id
        path = self.root / f"record-{self.n}.json"
        path.write_bytes(raw)
        args = dict(
            release_id=release_id,
            asset_id=asset_id,
            date="2026-12-12",
            plugin_repo="kapanet-dev/kapa_skills",
            plugin_tag="plugin-v0.2.0",
            plugin_commit="a" * 40,
            clients={"Claude Code": "2.1.341", "Codex": "0.175.0"},
            notes=["플러그인 MCP는 준비 안내만 반환합니다."],
        )
        args.update(kw)
        ss.add(self.root, path, **args)

    def u(self, *parts):
        return ss.updates(self.root).joinpath(*parts)


class StableSet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.hub = Hub(self.tmp)

    def fails(self, reason, fn=None):
        with self.assertRaises(ValueError) as cm:
            (fn or (lambda: ss.check(self.hub.root)))()
        self.assertIn(reason, str(cm.exception))

    def test_committed_tree_passes(self):
        self.assertIsInstance(ss.check(REPO_ROOT), list)

    def test_empty_hub_has_no_lock(self):
        ss.render(self.hub.root)
        self.assertEqual(ss.check(self.hub.root), [])
        self.assertFalse(self.hub.u("stable.lock").exists())
        self.assertIn(
            "아직 공지된 운영 세트가 없습니다",
            self.hub.u("index.md").read_text(encoding="utf-8"),
        )

    def test_first_set_lock_is_record_digest_and_release_id(self):
        raw = record(1)
        self.hub.add(raw, release_id=4242)
        lock = self.hub.u("stable.lock").read_bytes()
        self.assertEqual(lock, v.encode(v.decode(lock)))  # canonical
        self.assertEqual(
            v.decode(lock),
            dict(
                schema=1,
                sequence=1,
                release=dict(
                    repo="kapanet-dev/kapa_mcp", tag="v0.3.0", release_id=4242
                ),
                record=dict(name="promotion.v2.json", asset_id=901, sha256=v.sha(raw)),
            ),
        )
        self.assertEqual(self.hub.u("sets", "1", "promotion.v2.json").read_bytes(), raw)
        # The lock digest is exactly what the verifier's serve accepts for this record.
        rec = v.decode(raw)
        v.serve(raw, v.decode(lock)["record"]["sha256"], rec["binding"], "linux-x86-64")
        # notes_url written by publication() is this page.
        self.assertEqual(
            rec["notes_url"], "https://kapanet-dev.github.io/updates/sets/1/"
        )
        page = self.hub.u("sets", "1", "index.md").read_text(encoding="utf-8")
        for text in (
            "운영 세트 1 · kapa-mcp v0.3.0",
            "현재 운영 세트",
            v.sha(raw),
            "`4242`",
            "plugin-v0.2.0",
            "`linux-x86-64`",
            "`windows-x86-64`",
            "Claude Code 2.1.341",
            "비공식 프로젝트입니다",
            "Unofficial project",
            "https://api.github.com/repos/kapanet-dev/kapa_mcp/releases/assets/901",
            "`901`",
        ):
            self.assertIn(text, page)
        self.assertNotIn("@@", page)
        self.assertNotIn("releases/download", page)

    def test_handoff_for_next_promotion(self):
        raw = record(1)
        self.hub.add(raw, release_id=4242)
        self.assertEqual(
            ss.handoff(self.hub.root),
            dict(
                sequence=2,
                withdrawn_sequences=[],
                stable_sha256=v.sha(raw),
                stable_release_id=4242,
            ),
        )

    def test_chain_and_rollback_withdrawal(self):
        a = record(1)
        b = record(2, tag="v0.4.0", previous=a)
        c = record(3, tag="v0.3.0", previous=b, withdrawn=[2])  # A again, B withdrawn
        self.hub.add(a, release_id=1)
        self.hub.add(b, release_id=2)
        self.hub.add(c, release_id=3)
        self.assertEqual(
            v.decode(self.hub.u("stable.lock").read_bytes())["sequence"], 3
        )
        self.assertIn(
            "철회됨", self.hub.u("sets", "2", "index.md").read_text(encoding="utf-8")
        )
        self.assertIn(
            "대체됨", self.hub.u("sets", "1", "index.md").read_text(encoding="utf-8")
        )
        self.assertEqual(ss.handoff(self.hub.root)["withdrawn_sequences"], [2])
        self.assertEqual(
            [e["sequence"] for e in ss.check(self.hub.root, "sync-3")], [1, 2, 3]
        )
        self.fails("sync tag", lambda: ss.check(self.hub.root, "sync-2"))

    def test_wrong_baseline_is_rejected(self):
        self.hub.add(record(1))
        self.fails(
            "promotion baseline",
            lambda: self.hub.add(record(2, previous=record(1, tag="v0.2.9"))),
        )
        self.assertFalse(self.hub.u("sets", "2").exists())  # nothing left behind
        ss.check(self.hub.root)

    def test_release_or_asset_id_reused_across_sets_fails(self):
        a = record(1)
        self.hub.add(a, release_id=5, asset_id=50)
        self.fails(
            "duplicate release_id",
            lambda: self.hub.add(
                record(2, tag="v0.4.0", previous=a), release_id=5, asset_id=51
            ),
        )
        self.fails(
            "duplicate asset_id",
            lambda: self.hub.add(
                record(2, tag="v0.4.0", previous=a), release_id=6, asset_id=50
            ),
        )
        ss.check(self.hub.root)

    def test_first_set_must_be_sequence_one(self):
        self.fails(
            "promotion baseline", lambda: self.hub.add(record(2, previous=record(1)))
        )

    def test_record_for_another_page_is_rejected(self):
        raw = record(1)
        self.hub.add(raw)
        bad = v.decode(raw)
        bad["notes_url"] = "https://kapanet-dev.github.io/updates/sets/9/"
        self.hub.u("sets", "1", "promotion.v2.json").write_bytes(v.encode(bad))
        self.fails("record sequence")

    def test_non_canonical_record_is_rejected(self):
        self.hub.add(record(1))
        p = self.hub.u("sets", "1", "promotion.v2.json")
        p.write_bytes(json.dumps(v.decode(p.read_bytes()), indent=1).encode())
        self.fails("record fields")

    def test_lock_digest_must_match_record(self):
        self.hub.add(record(1))
        lock = v.decode(self.hub.u("stable.lock").read_bytes())
        lock["record"]["sha256"] = "f" * 64
        self.hub.u("stable.lock").write_bytes(v.encode(lock))
        self.fails("stale generated file docs/updates/stable.lock")

    def test_record_swapped_after_render_is_rejected(self):
        self.hub.add(record(1))
        self.hub.u("sets", "1", "promotion.v2.json").write_bytes(
            record(1, tag="v0.3.1")
        )
        self.fails("stale generated file")

    def test_placeholder_left_in_inputs_fails(self):
        self.hub.add(record(1))
        p = self.hub.u("sets", "1", "set.json")
        s = json.loads(p.read_bytes())
        s["notes"] = ["릴리스 ID는 @@RELEASE_ID@@"]
        p.write_bytes(json.dumps(s).encode())
        self.fails("set notes")
        s["notes"] = ["확인 TODO"]
        p.write_bytes(json.dumps(s).encode())
        self.fails("placeholder")
        s["notes"] = []
        s["release_id"] = "@@RELEASE_ID@@"
        p.write_bytes(json.dumps(s).encode())
        self.fails("set release_id")

    def test_placeholder_left_in_page_fails(self):
        self.hub.add(record(1))
        p = self.hub.u("sets", "1", "index.md")
        p.write_text(
            p.read_text(encoding="utf-8") + "\n@@RELEASE_ID@@\n", encoding="utf-8"
        )
        self.fails("stale generated file")
        extra = self.hub.u("sets", "1", "extra.md")
        ss.render(self.hub.root)
        extra.write_text("Release <RELEASE_ID>\n", encoding="utf-8")
        self.fails("placeholder in docs/updates/sets/1/extra.md")

    def test_add_validates_inputs(self):
        raw = record(1)
        for kw, reason in (
            (dict(release_id=0), "set release_id"),
            (dict(asset_id=0), "set asset_id"),
            (dict(date="2026-13-01"), "set date"),
            (dict(plugin_tag="v0.2.0"), "set plugin"),
            (dict(plugin_commit="abc"), "set plugin"),
            (dict(clients={}), "set clients"),
        ):
            self.fails(reason, lambda: self.hub.add(raw, **kw))
        self.assertFalse(
            self.hub.u("sets").exists() and any(self.hub.u("sets").iterdir())
        )

    def test_cli(self):
        path = self.hub.root / "promotion.v2.json"
        path.write_bytes(record(1))
        out = io.StringIO()
        with redirect_stdout(out):
            code = ss.main(
                [
                    "--root",
                    str(self.hub.root),
                    "add",
                    "--record",
                    str(path),
                    "--release-id",
                    "77",
                    "--asset-id",
                    "78",
                    "--date",
                    "2026-12-12",
                    "--plugin-tag",
                    "plugin-v0.2.0",
                    "--plugin-commit",
                    "a" * 40,
                    "--client",
                    "Claude Code=2.1.341",
                ]
            )
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(
            json.loads(out.getvalue())["lock"]["release"]["release_id"], 77
        )
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(
                ss.main(["--root", str(self.hub.root), "check", "--tag", "sync-2"]), 1
            )
        self.assertEqual(
            json.loads(out.getvalue()), {"ok": False, "reason": "sync tag"}
        )


class Remote(unittest.TestCase):
    """A fake anonymous GitHub keyed only by Release id and asset id (no tag URL exists in it)."""

    def setUp(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        self.hub = Hub(tmp)
        self.releases, self.assets = {}, {}
        self.publish(record(1), "v0.3.0", 4242, 9001)

    def publish(self, raw, tag, rid, aid):
        self.hub.add(raw, release_id=rid, asset_id=aid)
        self.releases[rid] = dict(
            id=rid,
            tag_name=tag,
            draft=False,
            immutable=True,
            assets=[
                dict(
                    id=aid,
                    name="promotion.v2.json",
                    state="uploaded",
                    digest="sha256:" + v.sha(raw),
                )
            ],
        )
        self.assets[aid] = raw

    def get(self, url, accept=None):
        api = "https://api.github.com/repos/kapanet-dev/kapa_mcp/releases/"
        if url.startswith(api + "assets/"):
            self.assertEqual(accept, "application/octet-stream")
            return self.assets[int(url[len(api + "assets/") :])]
        if url.startswith(api):
            return json.dumps(self.releases[int(url[len(api) :])]).encode()
        raise AssertionError(url)

    def fails(self, reason):
        with self.assertRaises(ValueError) as cm:
            ss.verify_remote(self.hub.root, self.get)
        self.assertIn(reason, str(cm.exception))

    def test_published_release_passes(self):
        self.assertEqual(
            [e["sequence"] for e in ss.verify_remote(self.hub.root, self.get)], [1]
        )

    def test_rollback_chain_with_repeated_tag_verifies_each_record(self):
        # A (v0.3.0) -> B (v0.4.0) -> A again under the same tag with new record bytes: each set is
        # checked through its own Release id and asset id, so set 3 does not shadow set 1.
        a = self.assets[9001]
        b = record(2, tag="v0.4.0", previous=a)
        a3 = record(3, tag="v0.3.0", previous=b, withdrawn=[2])
        self.publish(b, "v0.4.0", 4300, 9002)
        self.publish(a3, "v0.3.0", 4400, 9003)
        self.assertNotEqual(a, a3)
        self.assertEqual(
            [e["sequence"] for e in ss.verify_remote(self.hub.root, self.get)],
            [1, 2, 3],
        )
        lock = v.decode(self.hub.u("stable.lock").read_bytes())
        self.assertEqual(
            (
                lock["release"]["release_id"],
                lock["record"]["asset_id"],
                lock["record"]["sha256"],
            ),
            (4400, 9003, v.sha(a3)),
        )
        # Swapping set 1's asset for set 3's bytes (what a tag URL would serve) is caught.
        self.assets[9001] = a3
        self.releases[4242]["assets"][0]["digest"] = "sha256:" + v.sha(a3)
        self.fails("release asset digest (set 1)")

    def test_draft_or_mutable_or_other_tag_fails(self):
        for key, value in (
            ("draft", True),
            ("immutable", False),
            ("tag_name", "v0.3.1"),
            ("id", 1),
        ):
            with self.subTest(key=key):
                old = self.releases[4242][key]
                self.releases[4242][key] = value
                self.fails("release identity")
                self.releases[4242][key] = old

    def test_asset_digest_or_id_mismatch_fails(self):
        asset = self.releases[4242]["assets"][0]
        asset["id"] = 9999
        self.fails("release asset digest")
        asset["id"] = 9001
        asset["digest"] = "sha256:" + "e" * 64
        self.fails("release asset digest")

    def test_anonymous_bytes_mismatch_fails(self):
        self.assets[9001] = self.assets[9001] + b" "
        self.fails("anonymous record bytes")


if __name__ == "__main__":
    unittest.main()
