# SPDX-License-Identifier: AGPL-3.0-only
"""Property audit of the strict grammar subset against packaging (pip's own parser).

For every tricky string the verifier must either reject it, or agree with
packaging.requirements.Requirement / Marker.evaluate / SpecifierSet.contains on every
supported row, every requested extra and every patch level 3.12.0..3.12.40.
"""

import importlib
import itertools
import unittest

import v2_fixtures as fx
from v2_fixtures import v

PATCHES = range(0, 41)
EXTRAS = [frozenset(), frozenset({"cli"}), frozenset({"test", "cli"})]
CANDIDATES = [
    "0.9",
    "1",
    "1.0",
    "1.0.0",
    "1.0rc1",
    "1.0.post1",
    "1.0.dev0",
    "1.4",
    "1.4.2",
    "1.5",
    "2.0",
    "2.0.1",
    "2.33.2",
    "3.11",
    "3.12",
    "3.12.4",
    "3.12.5",
    "3.12.6",
    "3.13",
    "10.0",
    "2026.9.1",
]
MARKERS = [
    'sys_platform == "win32"',
    "sys_platform != 'emscripten'",
    'platform_system == "Windows"',
    "platform_python_implementation != 'PyPy'",
    'implementation_name != "PyPy"',
    'implementation_name == "cpython"',
    'python_version < "3.13"',
    'python_version >= "3.12"',
    'python_version <= "3.12"',
    'python_version > "3.11"',
    'python_version == "3.12"',
    'python_version != "3.12"',
    "python_full_version < '3.11'",
    'python_full_version >= "3.12.5"',
    'python_full_version == "3.12.5"',
    'python_full_version != "3.12.0"',
    'python_full_version > "3.12"',
    'python_full_version <= "3.12.39"',
    'python_full_version < "3.12.40"',
    'python_full_version >= "3.12.5" and python_full_version < "3.12.7"',
    "(sys_platform != 'win32' and (sys_platform != 'cygwin' and platform_python_implementation != 'PyPy')) and extra == 'standard'",
    '(python_version <= "3.13") and extra == "cli"',
    'extra == "CLI"',
    'extra == "Rich_Text"',
    'extra == "test" or extra == "cli"',
    '((sys_platform == "linux") or (sys_platform == "darwin")) and python_version >= "3.10"',
    # outside the subset: must be rejected
    '"12.5" in python_full_version',
    '"3.12" not in python_version',
    "'linux' in sys_platform",
    'python_full_version == "0!3.12.5"',
    'python_full_version >= "3.12.5+local"',
    'python_full_version == "3.12.*"',
    'python_version ~= "3.12"',
    'python_version === "3.12"',
    'python_version == "3.12.5"',
    'python_version >= "3"',
    '"3.12" <= python_version',
    'os_name == "nt"',
    'platform_machine == "x86_64"',
    'platform_release == "6"',
    'implementation_version >= "3.12"',
    'extra != "cli"',
    'sys_platform < "linux"',
    "sys_platform == linux",
    "sys_platform == 'win32\"",
    'sys_platform == " win32"',
    'SYS_PLATFORM == "win32"',
    'sys_platform == "win32" AND extra == "cli"',
    '(sys_platform == "win32"',
    'sys_platform == "win32")',
    'sys_platform == "win32" and',
    'or sys_platform == "win32"',
    'python_full_version >= "3.12.5rc1"',
    'python_full_version >= "3.12.5.post1"',
    'python_full_version >= "3.12.05"',
    # line breaks and non-space whitespace (folded headers etc.)
    'sys_platform == "win32"\n and extra == "cli"',
    'sys_platform\n == "win32"',
    'sys_platform ==\r"win32"',
    'sys_platform ==\x0b"win32"',
    'sys_platform ==\x0c"win32"',
    'sys_platform ==\u00a0"win32"',
    'sys_platform\u2003== "win32"',
]
REQUIREMENTS = [
    "anyio>=4.5",
    "Typing_Extensions (>=4.5)",
    "pydantic-core==2.33.2",
    "pygments==2.*",
    "socksio==1.*",
    "pkg!=1.4.*",
    "pyjwt[crypto]>=2.10.1",
    "mcp[ cli ]==2.3.0",
    "mcp[ CLI , Other_Thing ]==2.3.0",
    "mcp [cli] == 2.3.0",
    "pkg",
    "pkg[]",
    "pkg >= 1.0 , < 2",
    "pkg\t>=\t1.0",
    "pkg>=1.0rc1",
    "pkg<1.0.post1",
    "pkg>1.0.dev0",
    "pkg>1.0rc1",
    "pkg<1.0",
    "pkg>1.0",
    "pkg==1.0.0",
    "Pkg.Name_x>=1",
    'missing-package>=1; sys_platform == "does-not-exist"',
    # outside the subset: must be rejected
    'missing-package>=not-a-version; sys_platform == "does-not-exist"',
    "pkg>=0!1.0",
    "pkg==1.0+local",
    "pkg~=1.4",
    "pkg===1.0",
    "pkg>=1.*",
    "pkg==1.0rc1.*",
    "pkg @ https://example.invalid/p.whl",
    "pkg>=1;",
    "pkg;",
    "pkg[cli",
    "pkg (>=1",
    "pkg>=1)",
    "-pkg",
    "pkg_>=1",
    "pkg>=1 <2",
    "pkg>=1,,<2",
    "pkg>=1,",
    "pkg==1.0RC1",
    "pkg>=1.0a",
    "pkg>=1.0-1",
    "pkg>=v1.0",
    "pkg[c li]",
    'pkg; extra == "cli" or "x" in sys_platform',
    "pkg(>=1)[cli]",
    "mcp\n ==2.3.0",
    "mcp==2.3.0\n",
    "mcp\r\n ==2.3.0",
    'mcp\t==2.3.0;\n sys_platform == "win32"',
    "mcp[cli,\n other]==2.3.0",
    "mcp\x0b==2.3.0",
    "mcp\x0c==2.3.0",
    "mcp\u00a0==2.3.0",
    "mcp==2.3.0\u2003",
    "\u3000mcp",
]
REQUIRES_PYTHON = [
    ">=3.12",
    ">= 3.10",
    ">=3.9, !=3.9.0, !=3.9.1",
    ">=3.12,!=3.12.5",
    "<3.13",
    "<3.12.9",
    ">=3.12.3",
    "!=3.12.*",
    "==3.12.*",
    "==3.12.5.*",
    ">3.12",
    "<=3.12.0",
    ">3.12.39",
    "",
    # outside the subset: must be rejected
    ">=3.12,!=0!3.12.5",
    "!=0!3.12.5",
    ">=3.12rc1",
    ">=3",
    ">=3.12.5.1",
    "~=3.12",
    "===3.12",
    ">=3.12+local",
    ">=3.12,",
    ">=3.12,\n !=3.12.5",
    ">=3.12\r",
    "\x0b>=3.12",
    ">=\x0c3.12",
    ">=3.12\u00a0",
    "\n>=3.12",
]


def load():
    for base in ("packaging", "pip._vendor.packaging"):
        try:
            return {
                n: importlib.import_module(f"{base}.{n}")
                for n in ("requirements", "markers", "specifiers", "utils")
            }
        except ImportError:
            continue
    return None


def packaging_env(host, patch, extra):
    env = v.environments(host, extra, [patch])[0]
    # Full environment for packaging; variables outside the subset are never accepted by the verifier.
    return dict(
        env,
        os_name="nt" if host["os"] == "windows" else "posix",
        platform_machine="x",
        platform_release="",
        platform_version="",
        implementation_version=env["python_full_version"],
    )


class AgreesWithPackaging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pk = load()
        if cls.pk is None:
            raise unittest.SkipTest("packaging not importable")

    def hosts(self):
        return [dict(fx.LINUX, os=o, arch=a) for o, a in v.HOSTS]

    def check_marker(self, node, pk_marker, where):
        for host, extras in itertools.product(self.hosts(), EXTRAS):
            theirs = [
                any(
                    pk_marker.evaluate(packaging_env(host, p, e))
                    for e in sorted(extras | {""})
                )
                for p in PATCHES
            ]
            try:
                ours = v.applies(node, host, extras)
            except ValueError as error:
                self.assertEqual(str(error), "undecidable marker", where)
                self.assertGreater(len(set(theirs)), 1, (where, host, extras))
                continue
            self.assertEqual(set(theirs), {ours}, (where, host, extras))

    def test_markers(self):
        accepted = 0
        for text in MARKERS:
            try:
                node = v.parse_marker(text)
            except ValueError:
                continue
            accepted += 1
            self.check_marker(node, self.pk["markers"].Marker(text), text)
        self.assertGreaterEqual(accepted, 20)

    def test_requirements(self):
        canonical = self.pk["utils"].canonicalize_name
        accepted = 0
        for text in REQUIREMENTS:
            try:
                name, extras, clauses, node = v.requirement(text)
            except ValueError:
                continue
            accepted += 1
            req = self.pk["requirements"].Requirement(
                text
            )  # packaging must accept what we accept
            self.assertEqual(name, canonical(req.name), text)
            self.assertEqual(set(extras), {canonical(e) for e in req.extras}, text)
            for candidate in CANDIDATES:
                try:
                    ours = v.satisfies(candidate, clauses)
                except (
                    ValueError
                ) as error:  # rule differs between packaging releases: fail closed
                    self.assertEqual(
                        str(error), "unsupported specifier", (text, candidate)
                    )
                    continue
                self.assertEqual(
                    ours,
                    req.specifier.contains(candidate, prereleases=True),
                    (text, candidate),
                )
            self.assertEqual(node is None, req.marker is None, text)
            if node is not None:
                self.check_marker(node, req.marker, text)
        self.assertGreaterEqual(accepted, 15)

    def test_packaging_release_dependent_edges_rejected(self):
        # packaging 25 and 26 disagree on these exclusive-ordering cases; neither answer is trusted.
        for candidate, spec in [
            ("1.0rc1", "<1.0.post1"),
            ("1.0.dev0", "<1.0.post1"),
            ("1.0.post1", ">1.0.dev0"),
            ("1.0.post1", ">1.0rc1"),
        ]:
            with self.assertRaisesRegex(
                ValueError, "^unsupported specifier$", msg=(candidate, spec)
            ):
                v.satisfies(candidate, spec)
        for candidate, spec, expected in [
            ("1.0rc1", "<1.0", False),
            ("1.0.post1", ">1.0", False),
            ("1.0a1.post1", ">1.0a1", False),
            ("0.9rc1", "<1.0", True),
        ]:
            self.assertEqual(v.satisfies(candidate, spec), expected, (candidate, spec))

    def test_requires_python(self):
        accepted = 0
        for text in REQUIRES_PYTHON:
            try:
                v.specifiers(text, python=True)
            except ValueError:
                continue
            accepted += 1
            spec = self.pk["specifiers"].SpecifierSet(text)
            for host in self.hosts():
                theirs = all(
                    spec.contains(f"3.12.{p}", prereleases=True) for p in PATCHES
                )
                self.assertEqual(v.python_ok(text, host), theirs, text)
        self.assertGreaterEqual(accepted, 10)

    def test_rejected_forms_are_rejected(self):
        for text in MARKERS[MARKERS.index('"12.5" in python_full_version') :]:
            with self.assertRaises(ValueError, msg=text):
                v.parse_marker(text)
        for text in REQUIREMENTS[
            REQUIREMENTS.index(
                'missing-package>=not-a-version; sys_platform == "does-not-exist"'
            ) :
        ]:
            with self.assertRaises(ValueError, msg=text):
                v.requirement(text)
        for text in REQUIRES_PYTHON[REQUIRES_PYTHON.index(">=3.12,!=0!3.12.5") :]:
            with self.assertRaises(ValueError, msg=text):
                v.specifiers(text, python=True)

    def test_real_dependency_grammar_is_inside_the_subset(self):
        # Every marker form found in the real kapa-mcp 0.2.1 Linux/Windows closures (2026-12-11).
        real = [
            "(platform_python_implementation != 'CPython') and extra == 'brotli'",
            "(platform_system == 'Windows') and extra == 'timezone'",
            "(python_version <= '3.13') and extra == 'zstd'",
            "(sys_platform != 'win32' and (sys_platform != 'cygwin' and platform_python_implementation != 'PyPy')) and extra == 'standard'",
            'extra == "examples-db"',
            'implementation_name != "PyPy"',
            "python_full_version < '3.11'",
            "python_full_version >= '3.15' and platform_python_implementation != 'PyPy'",
            'python_version < "3.11"',
            "sys_platform == 'emscripten' and python_version >= '3.12'",
            "sys_platform == 'win32'",
        ]
        for text in real:
            self.check_marker(
                v.parse_marker(text), self.pk["markers"].Marker(text), text
            )
        for text in [">= 3.10", ">=3.9, !=3.9.0, !=3.9.1", ">=3.12"]:
            v.specifiers(text, python=True)
        for text in [
            "pygments==2.*; extra == 'cli'",
            "pyjwt[crypto]>=2.10.1",
            'sqlalchemy[asyncio]>=2.0.41; extra == "examples-db"',
        ]:
            v.requirement(text)


if __name__ == "__main__":
    unittest.main()
