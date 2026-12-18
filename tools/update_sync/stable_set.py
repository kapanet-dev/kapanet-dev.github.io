# SPDX-License-Identifier: AGPL-3.0-only
"""Production stable set announcements: inputs -> stable.lock + /updates/ pages, and their checks.

A stable set is one promotion record that kapa_mcp's protected promotion wrote as the Release asset
`promotion.v2.json` (kapa_mcp tools/promote_candidate.py). The "current production record" consumed by the
next promotion is exactly those asset bytes, fetched by Release id and accepted only by SHA-256
(promote_candidate.stable_record). stable.lock therefore names only that: Release (repo, tag, id) and
record (asset id and name, SHA-256). Records are identified by Release id + asset id, never by tag: the
tag-based download URL would name a different record if a tag were ever re-promoted. Its `record.sha256` is the next STABLE_SHA256 / APPROVED_HANDOFF.stable_sha256
and the `stable` digest given to marketplace_v2.verify_reports / serve; `release.release_id` is the next
APPROVED_HANDOFF.stable_release_id.

Inputs per set n (filled at release time, checked in):
  docs/updates/sets/<n>/promotion.v2.json   the Release asset bytes, unchanged
  docs/updates/sets/<n>/set.json            release id and page-only facts (plugin tag/commit, clients, notes)
Generated (never edited by hand):
  docs/updates/sets/<n>/index.md            the notes_url page https://kapanet-dev.github.io/updates/sets/<n>/
  docs/updates/index.md                     list of sets
  docs/updates/stable.lock                  canonical JSON naming the highest set's record

Standard library only. `check` is offline; `verify-remote` downloads anonymously from GitHub.
"""

import argparse
from email.utils import parsedate_to_datetime
import math
import time
from urllib.error import HTTPError
import json
from pathlib import Path
import re
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import marketplace_v2 as v

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = Path(__file__).resolve().parent / "templates"
SITE = "https://kapanet-dev.github.io"
RECORD = "promotion.v2.json"
LOCK_SCHEMA = 1
SET_FIELDS = {
    "schema",
    "sequence",
    "release_id",
    "asset_id",
    "date",
    "plugin",
    "clients",
    "notes",
}
PLACEHOLDER = re.compile(r"@@|<[A-Z][A-Z0-9_]{2,}>|\bTODO\b|\bTBD\b")
REPO = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+")
TEXT = re.compile(r"[^\x00-\x1f\x7f`|<>@]+")


def updates(root):
    return Path(root) / "docs" / "updates"


def notes_url(sequence):
    return f"{SITE}/updates/sets/{sequence}/"


def release_api(repo, release_id):
    return f"https://api.github.com/repos/{repo}/releases/{release_id}"


def asset_api(repo, asset_id):
    """The record's tag-independent location (GET with Accept: application/octet-stream returns the bytes)."""
    return f"https://api.github.com/repos/{repo}/releases/assets/{asset_id}"


def need(ok, reason):
    v.gate(ok, reason)


# ---- inputs ----
def check_set(s, sequence):
    need(
        type(s) is dict
        and set(s) == SET_FIELDS
        and s["schema"] == 1
        and s["sequence"] == sequence,
        "set fields",
    )
    need(type(s["release_id"]) is int and s["release_id"] > 0, "set release_id")
    need(type(s["asset_id"]) is int and s["asset_id"] > 0, "set asset_id")
    need(
        type(s["date"]) is str
        and re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])", s["date"])
        is not None,
        "set date",
    )
    p = s["plugin"]
    need(
        type(p) is dict
        and set(p) == {"repo", "tag", "commit"}
        and type(p["repo"]) is str
        and REPO.fullmatch(p["repo"]) is not None
        and type(p["tag"]) is str
        and re.fullmatch(r"plugin-v[0-9]+\.[0-9]+\.[0-9]+", p["tag"]) is not None
        and v.hexid(p["commit"], 40),
        "set plugin",
    )
    c = s["clients"]
    need(
        type(c) is dict
        and c
        and all(
            type(k) is str
            and TEXT.fullmatch(k)
            and type(x) is str
            and re.fullmatch(r"[0-9][0-9A-Za-z.+-]*", x)
            for k, x in c.items()
        ),
        "set clients",
    )
    need(
        type(s["notes"]) is list
        and all(type(x) is str and TEXT.fullmatch(x) for x in s["notes"]),
        "set notes",
    )
    need(not PLACEHOLDER.search(json.dumps(s, ensure_ascii=False)), "placeholder")


def check_record(raw, sequence, previous):
    """raw: the set's record bytes; previous: bytes of the set before it in the hub (None for sequence 1).
    The record must be exactly what marketplace_v2.publication writes for this sequence on top of the
    previous record: canonical bytes, production audience, notes_url of this page, and every
    publication gate (baseline = previous digest, high-water, monotone and rollback withdrawals)."""
    rec = v.decode(raw)
    need(
        type(rec) is dict
        and set(rec) == v.PROMOTION_FIELDS
        and v.encode(rec) == raw
        and rec["schema"] == v.SCHEMA
        and rec["audience"] == "kapa-production",
        "record fields",
    )
    need(
        rec["sequence"] == sequence and rec["notes_url"] == notes_url(sequence),
        "record sequence",
    )
    b = rec["binding"]
    need(
        type(b) is dict
        and type(b.get("candidate")) is dict
        and type(b.get("rows")) is dict
        and b["rows"]
        and type(rec["reports"]) is dict
        and set(rec["reports"]) == set(b["rows"]),
        "record rows",
    )
    c = b["candidate"]
    need(
        type(c.get("repo")) is str
        and REPO.fullmatch(c["repo"]) is not None
        and type(c.get("tag")) is str
        and re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", c["tag"]) is not None
        and v.hexid(c.get("commit"), 40)
        and v.hexid(b.get("payload_sha256"))
        and v.hexid(b.get("package_sha256")),
        "record release",
    )
    base = {
        k: x
        for k, x in rec.items()
        if k not in ("sequence", "withdrawn_sequences", "notes_url")
    }
    need(
        v.encode(
            v.publication(base, rec["sequence"], rec["withdrawn_sequences"], previous)
        )
        == raw,
        "record chain",
    )
    return rec


def load(root):
    """All sets in sequence order, each validated against its predecessor. Sequence 1 must be present."""
    sets_dir = updates(root) / "sets"
    names = (
        sorted((p.name for p in sets_dir.iterdir()), key=lambda x: (len(x), x))
        if sets_dir.is_dir()
        else []
    )
    need(all(re.fullmatch(r"[1-9][0-9]*", n) for n in names), "set directory name")
    out, previous = [], None
    for n in names:
        d = sets_dir / n
        need(d.is_dir() and not d.is_symlink(), "set directory")
        raw = (d / RECORD).read_bytes()
        s = v.decode((d / "set.json").read_bytes())
        check_set(s, int(n))
        rec = check_record(raw, int(n), previous)
        out.append(dict(sequence=int(n), set=s, raw=raw, record=rec))
        previous = raw
    for key in ("release_id", "asset_id"):
        need(len({e["set"][key] for e in out}) == len(out), f"duplicate {key}")
    return out


def lock_bytes(entry):
    c = entry["record"]["binding"]["candidate"]
    return v.encode(
        dict(
            schema=LOCK_SCHEMA,
            sequence=entry["sequence"],
            release=dict(
                repo=c["repo"], tag=c["tag"], release_id=entry["set"]["release_id"]
            ),
            record=dict(
                name=RECORD,
                asset_id=entry["set"]["asset_id"],
                sha256=v.sha(entry["raw"]),
            ),
        )
    )


# ---- rendering ----
def fill(template, values):
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    for k, x in values.items():
        text = text.replace(f"@@{k}@@", x)
    text = re.sub(r"\n{3,}", "\n\n", text)
    need(not PLACEHOLDER.search(text), "placeholder")
    return text


def status(entry, latest):
    if entry["sequence"] in latest["record"]["withdrawn_sequences"]:
        return "철회됨 — 이 세트로 되돌리거나 새로 설치하지 마세요"
    if entry is latest:
        return "현재 운영 세트"
    return f"대체됨 — 현재 운영 세트는 [세트 {latest['sequence']}](../{latest['sequence']}/index.md)"


def render_set(entry, latest, previous):
    s, rec = entry["set"], entry["record"]
    b = rec["binding"]
    c = b["candidate"]
    w = rec["withdrawn_sequences"]
    return fill(
        "set.md",
        dict(
            SEQUENCE=str(entry["sequence"]),
            STATUS=status(entry, latest),
            DATE=s["date"],
            MCP_REPO=c["repo"],
            MCP_TAG=c["tag"],
            MCP_COMMIT=c["commit"],
            RELEASE_ID=str(s["release_id"]),
            PLUGIN_REPO=s["plugin"]["repo"],
            PLUGIN_TAG=s["plugin"]["tag"],
            PLUGIN_COMMIT=s["plugin"]["commit"],
            ASSET_ID=str(s["asset_id"]),
            RECORD_URL=asset_api(c["repo"], s["asset_id"]),
            RECORD_SHA256=v.sha(entry["raw"]),
            PAYLOAD_SHA256=b["payload_sha256"],
            PACKAGE_SHA256=b["package_sha256"],
            BASELINE="없음(첫 운영 세트)"
            if previous is None
            else f"[세트 {previous['sequence']}](../{previous['sequence']}/index.md) 기록 `{rec['baseline_sha256']}`",
            WITHDRAWN="없음"
            if not w
            else ", ".join(f"[세트 {i}](../{i}/index.md)" for i in w),
            ROWS="\n".join(f"- `{r}`" for r in sorted(b["rows"])),
            CLIENTS=", ".join(f"{k} {x}" for k, x in sorted(s["clients"].items())),
            NOTES="\n".join(f"- {x}" for x in s["notes"]) or "- 없음",
        ),
    )


def render_index(sets):
    if not sets:
        current, rows = "아직 공지된 운영 세트가 없습니다.", ""
    else:
        latest = sets[-1]
        current = (
            f"현재 운영 세트는 [세트 {latest['sequence']}](sets/{latest['sequence']}/index.md)입니다. "
            f"기계가 읽는 기록은 [`stable.lock`](stable.lock)입니다."
        )
        rows = "\n".join(
            [
                "| 세트 | MCP 릴리스 | 플러그인 | 공지일 | 상태 |",
                "|---|---|---|---|---|",
            ]
            + [
                f"| [{e['sequence']}](sets/{e['sequence']}/index.md) | `{e['record']['binding']['candidate']['tag']}` | "
                f"`{e['set']['plugin']['tag']}` | {e['set']['date']} | {status(e, latest).split(' — ')[0]} |"
                for e in reversed(sets)
            ]
        )
    return fill("index.md", dict(CURRENT=current, SETS=rows))


def outputs(root):
    """Every generated file -> its exact bytes."""
    sets = load(root)
    u = updates(root)
    out = {u / "index.md": render_index(sets).encode()}
    for i, e in enumerate(sets):
        out[u / "sets" / str(e["sequence"]) / "index.md"] = render_set(
            e, sets[-1], sets[i - 1] if i else None
        ).encode()
    if sets:
        out[u / "stable.lock"] = lock_bytes(sets[-1])
    return out


def render(root):
    out = outputs(root)
    lock = updates(root) / "stable.lock"
    if lock not in out and lock.exists():
        lock.unlink()
    for path, data in out.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return out


def check(root, tag=None):
    """Offline: inputs valid, generated files byte-identical, no placeholder anywhere under docs/updates,
    and stable.lock's record digest equal to the record bytes it names."""
    out = outputs(root)
    u = updates(root)
    for path, data in out.items():
        need(
            path.is_file() and path.read_bytes() == data,
            f"stale generated file {path.relative_to(root).as_posix()}",
        )
    lock = u / "stable.lock"
    need(lock.exists() == (lock in out), "stable.lock without sets")
    for path in u.rglob("*") if u.is_dir() else []:
        if path.is_file() and path.suffix in (".md", ".json", ".lock"):
            need(
                not PLACEHOLDER.search(path.read_text(encoding="utf-8")),
                f"placeholder in {path.relative_to(root).as_posix()}",
            )
    sets = load(root)
    if sets:
        lock_data = v.decode(lock.read_bytes())
        raw = (u / "sets" / str(lock_data["sequence"]) / RECORD).read_bytes()
        need(
            lock_data["record"]["sha256"] == v.sha(raw)
            and lock_data["sequence"] == sets[-1]["sequence"],
            "lock digest",
        )
    if tag is not None:
        need(bool(sets) and tag == f"sync-{sets[-1]['sequence']}", "sync tag")
    return sets


def handoff(root):
    """Protected-approval fields for the next promotion, taken from stable.lock and its record."""
    sets = check(root)
    need(bool(sets), "no stable set")
    lock_data = v.decode(lock_bytes(sets[-1]))
    return dict(
        sequence=lock_data["sequence"] + 1,
        withdrawn_sequences=sets[-1]["record"]["withdrawn_sequences"],
        stable_sha256=lock_data["record"]["sha256"],
        stable_release_id=lock_data["release"]["release_id"],
    )


def add(
    root,
    record_path,
    release_id,
    asset_id,
    date,
    plugin_repo,
    plugin_tag,
    plugin_commit,
    clients,
    notes,
):
    """Store one promoted record and its release facts as set <sequence>, then regenerate everything."""
    raw = Path(record_path).read_bytes()
    rec = v.decode(raw)
    need(
        type(rec) is dict and type(rec.get("sequence")) is int and rec["sequence"] > 0,
        "record sequence",
    )
    d = updates(root) / "sets" / str(rec["sequence"])
    need(not d.exists(), "set already exists")
    s = dict(
        schema=1,
        sequence=rec["sequence"],
        release_id=release_id,
        asset_id=asset_id,
        date=date,
        plugin=dict(repo=plugin_repo, tag=plugin_tag, commit=plugin_commit),
        clients=clients,
        notes=notes,
    )
    check_set(s, rec["sequence"])
    d.mkdir(parents=True)
    try:
        (d / RECORD).write_bytes(raw)
        (d / "set.json").write_bytes(
            (json.dumps(s, ensure_ascii=False, indent=2) + "\n").encode()
        )
        render(root)
        check(root)
    except Exception:
        for p in d.iterdir():
            p.unlink()
        d.rmdir()
        render(root)
        raise


# ---- anonymous remote check ----
MAX_WAIT = 30


def retry_delay(headers):
    value = headers.get("Retry-After")
    if value is not None:
        value = value.strip()
        if re.fullmatch(r"[0-9]+", value):
            return int(value)
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            raise ValueError("missing timezone")
        return max(0, math.ceil(date.timestamp() - time.time()))
    if headers.get("X-RateLimit-Remaining") == "0" and "X-RateLimit-Reset" in headers:
        return max(0, math.ceil(int(headers["X-RateLimit-Reset"]) - time.time()))
    return 5


def fetch(url, accept=None):
    for attempt in range(2):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "stable-set-check",
                    **({"Accept": accept} if accept else {}),
                },
            )
            with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310 (fixed https GitHub URLs)
                return r.read()
        except HTTPError as error:
            with error:
                headers = error.headers or {}
                if error.code != 429 and not (
                    error.code == 403
                    and (
                        headers.get("X-RateLimit-Remaining") == "0"
                        or "Retry-After" in headers
                    )
                ):
                    raise
                message = f"Anonymous GitHub HTTP {error.code} rate limit. Retry verification after the limit resets."
                try:
                    delay = retry_delay(headers)
                except (ValueError, OverflowError, OSError, TypeError) as exc:
                    raise ValueError(message) from exc
                if attempt or delay > MAX_WAIT:
                    raise ValueError(message + f" Wait at least {delay}s.") from error
            time.sleep(delay)


def verify_remote(root, get=fetch):
    """Every set's Release by id, anonymously: published, immutable, same tag, exactly one uploaded
    promotion.v2.json whose asset id is the set's, with the API digest and the bytes downloaded by asset id
    identical to the hub copy. Never fetched by tag, so two sets with the same tag cannot shadow each other."""
    sets = check(root)
    for e in sets:
        c = e["record"]["binding"]["candidate"]
        rid, want = e["set"]["release_id"], v.sha(e["raw"])
        aid = e["set"]["asset_id"]
        r = json.loads(get(release_api(c["repo"], rid), "application/vnd.github+json"))
        need(
            r.get("id") == rid
            and r.get("tag_name") == c["tag"]
            and r.get("draft") is False
            and r.get("immutable") is True,
            f"release identity (set {e['sequence']})",
        )
        found = [
            a
            for a in r.get("assets", [])
            if a.get("name") == RECORD and a.get("state") == "uploaded"
        ]
        need(
            len(found) == 1
            and found[0].get("id") == aid
            and found[0].get("digest") == "sha256:" + want,
            f"release asset digest (set {e['sequence']})",
        )
        need(
            get(asset_api(c["repo"], aid), "application/octet-stream") == e["raw"],
            f"anonymous record bytes (set {e['sequence']})",
        )
    return sets


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Stable set announcements (stable.lock + /updates/ pages)."
    )
    ap.add_argument("--root", type=Path, default=ROOT)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser(
        "add", help="store a promoted record as a new set and regenerate"
    )
    a.add_argument(
        "--record",
        type=Path,
        required=True,
        help="promotion.v2.json bytes downloaded from the Release",
    )
    a.add_argument("--release-id", type=int, required=True)
    a.add_argument(
        "--asset-id",
        type=int,
        required=True,
        help="id of the promotion.v2.json asset in that Release",
    )
    a.add_argument("--date", required=True, help="announcement date YYYY-MM-DD")
    a.add_argument("--plugin-repo", default="kapanet-dev/kapa_skills")
    a.add_argument("--plugin-tag", required=True)
    a.add_argument("--plugin-commit", required=True)
    a.add_argument(
        "--client", action="append", default=[], metavar="NAME=VERSION", required=True
    )
    a.add_argument("--note", action="append", default=[])
    sub.add_parser("render", help="regenerate pages and stable.lock from inputs")
    c = sub.add_parser("check", help="offline validation (CI)")
    c.add_argument("--tag", help="also require this to be sync-<current sequence>")
    sub.add_parser("verify-remote", help="anonymous GitHub Release check of every set")
    sub.add_parser(
        "handoff", help="print next APPROVED_HANDOFF sequence/withdrawn/stable fields"
    )
    ns = ap.parse_args(argv)
    try:
        if ns.cmd == "add":
            clients = dict(x.split("=", 1) for x in ns.client if "=" in x)
            need(len(clients) == len(ns.client), "client NAME=VERSION")
            add(
                ns.root,
                ns.record,
                ns.release_id,
                ns.asset_id,
                ns.date,
                ns.plugin_repo,
                ns.plugin_tag,
                ns.plugin_commit,
                clients,
                ns.note,
            )
            result = dict(
                ok=True, lock=v.decode((updates(ns.root) / "stable.lock").read_bytes())
            )
        elif ns.cmd == "render":
            result = dict(
                ok=True,
                files=sorted(
                    p.relative_to(ns.root).as_posix() for p in render(ns.root)
                ),
            )
        elif ns.cmd == "check":
            result = dict(ok=True, sets=[e["sequence"] for e in check(ns.root, ns.tag)])
        elif ns.cmd == "verify-remote":
            result = dict(ok=True, sets=[e["sequence"] for e in verify_remote(ns.root)])
        else:
            result = dict(ok=True, handoff=handoff(ns.root))
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({"ok": False, "reason": str(error)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
