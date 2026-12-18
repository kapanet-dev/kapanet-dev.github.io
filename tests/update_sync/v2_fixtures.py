# SPDX-License-Identifier: AGPL-3.0-only
"""Synthetic but structurally real v2 candidates: zip wheels with METADATA/WHEEL, git bundle heads.

run_flow(ns, fault, tmp) drives payload -> assets -> binding -> single-use U4 approval ->
reports -> promotion -> serve with the module namespace ns (original or an in-memory mutant).
Each fault violates exactly one gate reason.
"""

import copy
import hashlib
import io
import zipfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/update_sync"))
import marketplace_v2 as v

TAG = "v1.2.3"
COMMIT = "c" * 40
PINS = {"kapa_exam": "e" * 40, "kapa_knowledge": "f" * 40, "kapa_skills": "a" * 40}
LINUX = dict(
    os="linux",
    arch="x86_64",
    python="3.12",
    client="claude-code",
    client_version="2.1.0",
)
WINDOWS = dict(
    os="windows",
    arch="x86_64",
    python="3.12",
    client="claude-code",
    client_version="2.1.0",
)
APP_REQ = ["mcp==2.3.0", 'pytest>=8; extra == "test"']
LINUX_CORE = (
    "pydantic_core-2.33.2-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl"
)
WIN_CORE = "pydantic_core-2.33.2-cp312-cp312-win_amd64.whl"
# file name -> (Requires-Dist lines, Requires-Python, WHEEL tags override)
WHEELS = {
    "mcp-2.3.0-py3-none-any.whl": (
        [
            "anyio>=4.5",
            "pydantic-core==2.33.2",
            'pywin32>=310; sys_platform == "win32"',
            'typer>=0.9; extra == "cli"',
        ],
        ">=3.10",
        None,
    ),
    "anyio-4.9.0-py3-none-any.whl": (
        ['typing-extensions>=4.5; python_version < "3.13"'],
        ">=3.9",
        None,
    ),
    "typing_extensions-4.14.0-py3-none-any.whl": ([], ">=3.9", None),
    LINUX_CORE: ([], ">=3.9", None),
    WIN_CORE: ([], ">=3.9", None),
    "pywin32-312-cp312-cp312-win_amd64.whl": ([], None, None),
}
COMMON_DEPS = [
    "mcp-2.3.0-py3-none-any.whl",
    "anyio-4.9.0-py3-none-any.whl",
    "typing_extensions-4.14.0-py3-none-any.whl",
]


def wheel_bytes(
    name, requires, requires_python, tags=None, info=None, wheel_version="1.0"
):
    stem = name[:-4].split("-")
    dist, ver = stem[0], stem[1]
    tags = tags or [
        f"{i}-{a}-{p}"
        for i in stem[-3].split(".")
        for a in stem[-2].split(".")
        for p in stem[-1].split(".")
    ]
    meta = [
        "Metadata-Version: 2.4",
        f"Name: {dist.replace('_', '-')}",
        f"Version: {ver}",
    ]
    meta += [f"Requires-Python: {requires_python}"] if requires_python else []
    meta += [f"Requires-Dist: {r}" for r in requires]
    wheel = (
        ([f"Wheel-Version: {wheel_version}"] if wheel_version is not None else [])
        + ["Generator: fixture", "Root-Is-Purelib: true"]
        + [f"Tag: {t}" for t in tags]
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(f"{dist}/__init__.py", "")
        info = info or f"{dist}-{ver}"
        z.writestr(f"{info}.dist-info/METADATA", "\n".join(meta) + "\n\n")
        z.writestr(f"{info}.dist-info/WHEEL", "\n".join(wheel) + "\n\n")
        z.writestr(f"{info}.dist-info/RECORD", "")
    return buf.getvalue()


def bundle_bytes(pin, version=2):
    return (
        f"# v{version} git bundle\n{pin} refs/heads/snapshot\n\n".encode()
        + b"PACK\x00\x00\x00\x02fixture"
    )


def launch(host, *, entry_hash="9" * 64):
    if host["os"] == "windows":
        root = r"C:\Users\u\.claude\plugins\cache\kapanet\kapa\1.2.3"
        python, cwd, project = (
            r"C:\KAPA\py312\python.exe",
            r"C:\Users\u\KAPA-local\slots\1.2.3",
            r"C:\work\project",
        )
        real = root + r"\entry.py"
    else:
        root = "/home/u/.claude/plugins/cache/kapanet/kapa/1.2.3"
        python, cwd, project = (
            "/opt/kapa/py312/bin/python3.12",
            "/home/u/KAPA-local/slots/1.2.3",
            "/home/u/work/project",
        )
        real = root + "/entry.py"
    return dict(
        server_id="plugin:kapa:kapa",
        declared_args=["-I", "-B", "${CLAUDE_PLUGIN_ROOT}/entry.py"],
        observed_argv=[python, "-I", "-B", root + "/entry.py"],
        python=python,
        plugin_root=root,
        entry_realpath=real,
        entry_sha256=entry_hash,
        cwd=cwd,
        project_cwd=project,
        env_keys=["KAPA_JOBS_DIR", "KAPA_TRANSPORT", "KAPA_WORKSPACE"],
    )


class Candidate:
    """Mutable description; build() writes files and returns payload bytes."""

    def __init__(self, tmp, baseline=None):
        self.tmp = Path(tmp)
        self.assets = self.tmp / "assets"
        self.assets.mkdir()
        self.app = f"kapa_mcp-{TAG[1:]}-py3-none-any.whl"
        self.wheels = copy.deepcopy(WHEELS)
        self.wheels[self.app] = (list(APP_REQ), ">=3.12", None)
        self.rows = {
            "linux-x86-64-claude": dict(
                host=dict(LINUX), files=[self.app, *COMMON_DEPS, LINUX_CORE]
            ),
            "windows-x86-64-claude": dict(
                host=dict(WINDOWS),
                files=[
                    self.app,
                    *COMMON_DEPS,
                    WIN_CORE,
                    "pywin32-312-cp312-cp312-win_amd64.whl",
                ],
            ),
        }
        self.extra_files = []  # files listed in payload only
        self.bundles = {r: bundle_bytes(p) for r, p in PINS.items()}
        self.payload = dict(
            schema=2,
            layout=v.LAYOUT,
            release=dict(repo="kapanet-dev/kapa_mcp", tag=TAG, commit=COMMIT),
            pins=dict(PINS),
            vendor=PINS["kapa_skills"],
            knowledge_skills=PINS["kapa_skills"],
            wheel=self.app,
            baseline_sha256=baseline,
        )
        self.mutate_file = {}  # name -> callable(meta dict) for metadata faults

    def build(self):
        drop = getattr(self, "drop_bundles", ())
        bundles = [f"{x}.bundle" for x in PINS if f"{x}.bundle" not in drop]
        rows = {
            k: dict(host=r["host"], files=sorted(set(r["files"]) | set(bundles)))
            for k, r in self.rows.items()
        }
        names = sorted(
            {n for r in rows.values() for n in r["files"]}
            | set(self.extra_files)
            | set(drop)
        )
        files = {}
        for name in names:
            if name.endswith(".bundle"):
                raw = self.bundles[name[:-7]]
            else:
                requires, rp, tags = self.wheels[name]
                raw = wheel_bytes(
                    name,
                    requires,
                    rp,
                    tags,
                    getattr(self, "dist_info", {}).get(name),
                    getattr(self, "wheel_version", {}).get(name, "1.0"),
                )
            (self.assets / name).write_bytes(raw)
            if name not in drop:
                files[name] = dict(
                    size=len(raw),
                    sha256=hashlib.sha256(raw).hexdigest(),
                    url=f"https://github.com/kapanet-dev/kapa_mcp/releases/download/{TAG}/B-{name}",
                )
        self.final = dict(self.payload, files=files, rows=rows)
        return v.encode(self.final)


def candidate_identity():
    return dict(
        repo="kapanet-dev/kapa_mcp",
        workflow=".github/workflows/candidate-stage.yml",
        run=5,
        attempt=1,
        tag=TAG,
        commit=COMMIT,
        artifact_id=11,
        artifact_sha256="b" * 64,
    )


def report(ns, payload, bound, row, *, launch_evidence=None):
    spec = payload["rows"][row]
    checks = dict.fromkeys(ns["BASE_CHECKS"], True)
    if payload["baseline_sha256"]:
        checks["rollback"] = True
    return dict(
        binding=bound,
        row=row,
        host=spec["host"],
        installed=payload["pins"],
        assets={n: payload["files"][n]["sha256"] for n in spec["files"]},
        baseline_sha256=payload["baseline_sha256"],
        checks=checks,
        capabilities=[
            "kapa_get_comparisons",
            "kapa_read_question",
            "kapa_search_questions",
        ],
        launch=launch_evidence or launch(spec["host"]),
    )


def production_record(sequence, withdrawn=(), tag=TAG):
    """Bytes of a protected production record (the stable.lock target) as publication() writes them."""
    bound = dict(
        candidate=dict(candidate_identity(), tag=tag),
        payload_sha256="0" * 64,
        package_sha256="d" * 64,
        rows={},
    )
    return v.encode(
        dict(
            schema=2,
            audience="kapa-production",
            binding=bound,
            reports={},
            baseline_sha256=None if sequence == 1 else "7" * 64,
            sequence=sequence,
            withdrawn_sequences=list(withdrawn),
            notes_url=f"https://kapanet-dev.github.io/updates/sets/{sequence}/",
        )
    )


def run_flow(ns, fault, tmp, stable_record=None, sequence=1):
    """stable_record: protected current production record bytes (None = first set); the payload baseline is its digest."""
    tmp = Path(tmp)
    withdrawn = []
    if fault == "protected baseline":
        stable_record = production_record(1)
        sequence = 2
    if fault == "sequence high-water":
        stable_record = production_record(5)
        sequence = 3
    if fault == "withdrawal monotone":
        stable_record = production_record(2, [1])
        sequence = 3
    if fault == "rollback withdrawal":
        stable_record = production_record(2, tag="v9.9.9")
        sequence = 3
    stable = None if stable_record is None else v.sha(stable_record)
    c = Candidate(tmp, baseline=stable)
    if fault == "baseline":
        stable = c.payload["baseline_sha256"] = "not-a-digest"
        sequence = 2
    if fault == "protected baseline":
        c.payload["baseline_sha256"] = "a" * 64
    if fault == "promotion baseline":
        sequence = 2
    if fault == "unsupported schema":
        c.payload["schema"] = 1
    if fault == "payload fields":
        c.payload["notes"] = "x"
    if fault == "source layout":
        c.payload["layout"] = "legacy"
    if fault == "release identity":
        c.payload["release"]["commit"] = "bad"
    if fault == "source pins":
        c.payload["vendor"] = "0" * 40
    if fault == "app wheel":
        old = c.app
        c.app = "kapa_mcp-9.9.9-py3-none-any.whl"
        c.wheels[c.app] = c.wheels.pop(old)
        c.payload["wheel"] = c.app
        for r in c.rows.values():
            r["files"] = [c.app if n == old else n for n in r["files"]]
    if fault == "row fields":
        c.rows["Linux-X86"] = c.rows.pop("linux-x86-64-claude")
    if fault == "unsupported host":
        c.rows["linux-x86-64-claude"]["host"]["client"] = "codex"
    if fault == "row closure":
        c.drop_bundles = ("kapa_exam.bundle",)
    if fault == "duplicate distribution":
        c.wheels["anyio-4.8.0-py3-none-any.whl"] = c.wheels[
            "anyio-4.9.0-py3-none-any.whl"
        ]
        c.rows["linux-x86-64-claude"]["files"].append("anyio-4.8.0-py3-none-any.whl")
    if fault == "wheel platform":
        c.rows["linux-x86-64-claude"]["files"][-1] = WIN_CORE
    if fault == "orphan file":
        c.wheels["orphan-1.0-py3-none-any.whl"] = ([], None, None)
        c.extra_files.append("orphan-1.0-py3-none-any.whl")
    if fault == "wheel metadata":  # a Windows wheel renamed to a manylinux file name
        c.wheels[LINUX_CORE] = ([], ">=3.9", ["cp312-cp312-win_amd64"])
    if fault == "requires python":
        c.wheels[c.app] = (list(APP_REQ), ">=3.13", None)
    if fault == "missing dependency":
        c.wheels["anyio-4.0.0-py3-none-any.whl"] = c.wheels[
            "anyio-4.9.0-py3-none-any.whl"
        ]
        for r in c.rows.values():
            r["files"] = [
                "anyio-4.0.0-py3-none-any.whl" if n.startswith("anyio") else n
                for n in r["files"]
            ]
    if fault == "unrequired wheel":
        c.wheels["six-1.17.0-py2.py3-none-any.whl"] = ([], None, None)
        c.rows["linux-x86-64-claude"]["files"].append("six-1.17.0-py2.py3-none-any.whl")
    if fault == "bundle head":
        c.bundles["kapa_exam"] = bundle_bytes("0" * 40)
    raw = c.build()
    if fault == "asset bytes":
        p = v.decode(raw)
        name = c.app
        p["files"][name]["sha256"] = "1" * 64
        raw = v.encode(p)
        c.final = p
    if fault == "asset metadata":
        p = v.decode(raw)
        p["files"][c.app]["url"] = "file:///bad"
        raw = v.encode(p)
        c.final = p
    if fault == "empty rows":
        p = v.decode(raw)
        p["rows"] = {}
        p["files"] = {}
        return ns["validate"](v.encode(p))
    payload = c.final
    cand = dict(candidate_identity(), **payload["release"])
    if fault == "candidate identity":
        cand["artifact_id"] = 0
    package = "d" * 64
    bound = ns["binding"](raw, cand, package, c.assets)
    if fault == "required reports":
        bound = dict(bound, payload_sha256="0" * 64)
    grant = dict(
        schema=2, audience="kapa-u4", binding=bound, run=20, attempt=1, expires=100
    )
    if fault == "staging scope":
        grant["audience"] = "kapa-production"
    graw = v.encode(grant)
    ledger_dir = tmp / "ledger"
    ledger_dir.mkdir()
    ledger = ns["DirectoryLedger"](ledger_dir)
    if fault == "approval already used":
        ledger.claim("u4-20-1", b"earlier")
    ns["consume_trial"](
        graw,
        "0" * 64 if fault == "staging authorization digest" else v.sha(graw),
        bound,
        20,
        1,
        101 if fault == "expired or wrong rehearsal" else 90,
        ledger,
    )
    reports = {}
    for row in payload["rows"]:
        e = report(ns, payload, bound, row)
        L = e["launch"]
        if row.startswith("linux"):
            if fault == "report provenance":
                e["row"] = "elsewhere"
            if fault == "observed closure":
                e["installed"] = {}
            if fault == "host evidence":
                e["checks"].pop("interrupted_recovery")
            if fault == "launch fields":
                L["python"] = L["observed_argv"][0] = "python3.12"
            if fault == "plugin root argv":
                L["declared_args"][2] = L["plugin_root"] + "/entry.py"
            if fault == "host substitution":
                L["observed_argv"][3] = "${CLAUDE_PLUGIN_ROOT}/entry.py"
            if fault == "contained bootstrap":
                L["entry_realpath"] = "/tmp/entry.py"
            if fault == "isolated launch":
                L["cwd"] = L["project_cwd"]
            if fault == "package entry":
                L["entry_sha256"] = "8" * 64
        reports[row] = v.encode(e)
    promotion = ns["verify_reports"](
        raw, bound, reports, {k: v.sha(r) for k, r in reports.items()}, stable
    )
    if fault == "baseline":
        return promotion  # no protected record has a non-digest SHA-256; publication is unreachable
    promotion = ns["publication"](
        promotion,
        0 if fault == "promotion sequence" else sequence,
        withdrawn,
        stable_record,
    )
    if fault == "promotion sequence":
        return promotion
    record = graw if fault == "setup_required" else v.encode(promotion)
    for row in payload["rows"]:
        ns["serve"](record, v.sha(record), bound, row)
    return promotion
