# SPDX-License-Identifier: AGPL-3.0-only
"""P2 gate (1): Python/ABI and OS/arch wheel tags, real wheel metadata and per-row transitive closure."""

import tempfile
import unittest

import v2_fixtures as fx
from v2_fixtures import v

LINUX = "linux-x86-64-claude"
WIN = "windows-x86-64-claude"


class ForeignTag(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.c = fx.Candidate(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def reset(self):
        self.tearDown()
        self.setUp()

    def assets(self):
        return v.verify_assets(self.c.build(), self.c.assets)

    def rejects(self, reason):
        with self.assertRaisesRegex(ValueError, "^" + reason + "$"):
            self.assets()

    def swap(self, row, old, new, requires=(), rp=None, tags=None):
        self.c.wheels[new] = (list(requires), rp, tags)
        files = self.c.rows[row]["files"]
        files[files.index(old)] = new

    def test_two_platform_rows_accepted(self):
        p = self.assets()
        self.assertIn("pywin32-312-cp312-cp312-win_amd64.whl", p["rows"][WIN]["files"])
        self.assertNotIn(
            "pywin32-312-cp312-cp312-win_amd64.whl", p["rows"][LINUX]["files"]
        )

    def test_windows_only_wheel_on_linux_row(self):
        self.swap(LINUX, fx.LINUX_CORE, fx.WIN_CORE)
        self.rejects("wheel platform")

    def test_renamed_windows_wheel_on_linux_row(self):
        self.c.wheels[fx.LINUX_CORE] = ([], ">=3.9", ["cp312-cp312-win_amd64"])
        self.rejects("wheel metadata")

    def test_foreign_python_and_platform_tags(self):
        for name in [
            "pydantic_core-2.33.2-cp313-cp313-manylinux_2_17_x86_64.whl",
            "pydantic_core-2.33.2-cp312-cp312-musllinux_1_2_x86_64.whl",
            "pydantic_core-2.33.2-cp312-cp312-manylinux_2_34_x86_64.whl",
            "pydantic_core-2.33.2-cp312-cp312-manylinux_2_17_aarch64.whl",
            "pydantic_core-2.33.2-pp310-pypy310_pp73-manylinux_2_17_x86_64.whl",
            "pydantic_core-2.33.2-cp312-cp312-macosx_11_0_arm64.whl",
            "pydantic_core-2.33.2-cp313-abi3-manylinux_2_17_x86_64.whl",
            "pydantic_core-2.33.2-cp312-cp312-manylinux_2_4_x86_64.whl",
            "pydantic_core-2.33.2-cp312-cp312-manylinux_2_29_x86_64.whl",
            "pydantic_core-2.33.2-cp31-abi3-manylinux_2_17_x86_64.whl",
        ]:
            with self.subTest(name=name):
                self.reset()
                self.swap(LINUX, fx.LINUX_CORE, name)
                self.rejects("wheel platform")

    def test_compatible_tags_accepted(self):
        for name in [
            "pydantic_core-2.33.2-cp39-abi3-manylinux_2_28_x86_64.whl",
            "pydantic_core-2.33.2-cp312-cp312-manylinux1_x86_64.whl",
            "pydantic_core-2.33.2-py2.py3-none-any.whl",
            "pydantic_core-2.33.2-cp312-cp312-manylinux_2_5_x86_64.whl",
            "pydantic_core-2.33.2-cp32-abi3-manylinux2010_x86_64.whl",
            # pip itself installs local linux_<arch> builds (packaging _linux_platforms)
            "pydantic_core-2.33.2-cp312-none-linux_x86_64.whl",
        ]:
            with self.subTest(name=name):
                self.reset()
                self.swap(LINUX, fx.LINUX_CORE, name)
                self.assets()

    def test_aarch64_glibc_floor(self):
        # Codex P2: manylinux floors are per arch (aarch64 starts at glibc 2.17, no 2010/1 aliases).
        def aarch64_row(name):
            self.reset()
            self.c.rows[LINUX]["host"]["arch"] = "aarch64"
            self.swap(
                LINUX, fx.LINUX_CORE, f"pydantic_core-2.33.2-cp312-cp312-{name}.whl"
            )

        for tag in [
            "manylinux_2_16_aarch64",
            "manylinux2010_aarch64",
            "manylinux1_aarch64",
            "manylinux_2_5_aarch64",
            "manylinux_2_17_x86_64",
            "manylinux_2_29_aarch64",
        ]:
            with self.subTest(tag=tag):
                aarch64_row(tag)
                self.rejects("wheel platform")
        for tag in [
            "manylinux_2_17_aarch64",
            "manylinux2014_aarch64",
            "manylinux_2_28_aarch64",
            "linux_aarch64",
            "manylinux_2_16_aarch64.manylinux_2_17_aarch64",
        ]:
            with self.subTest(tag=tag):
                aarch64_row(tag)
                self.assets()

    def test_marker_only_dependency_must_follow_the_row(self):
        self.c.rows[WIN]["files"].remove("pywin32-312-cp312-cp312-win_amd64.whl")
        self.rejects("missing dependency")
        self.reset()
        self.c.rows[LINUX]["files"].append("pywin32-312-cp312-cp312-win_amd64.whl")
        self.rejects("wheel platform")

    def test_transitive_dependency_missing_or_wrong_version(self):
        self.c.rows[LINUX]["files"].remove("typing_extensions-4.14.0-py3-none-any.whl")
        self.rejects("missing dependency")
        self.reset()
        self.swap(
            LINUX,
            fx.LINUX_CORE,
            "pydantic_core-2.33.1-cp312-cp312-manylinux_2_17_x86_64.whl",
        )
        self.rejects("missing dependency")

    def test_unrequested_extra_and_unused_wheels_rejected(self):
        self.c.wheels["typer-0.16.0-py3-none-any.whl"] = ([], None, None)
        self.c.rows[LINUX]["files"].append("typer-0.16.0-py3-none-any.whl")
        self.rejects("unrequired wheel")

    def test_requested_extra_is_followed(self):
        self.c.wheels[self.c.app] = (["mcp[cli]==2.3.0"], ">=3.12", None)
        self.rejects("missing dependency")
        self.c.wheels["typer-0.16.0-py3-none-any.whl"] = ([], None, None)
        for row in self.c.rows.values():
            row["files"].append("typer-0.16.0-py3-none-any.whl")
        self.assets()

    def test_requires_python(self):
        self.c.wheels["anyio-4.9.0-py3-none-any.whl"] = ([], "<3.12", None)
        self.rejects("requires python")

    def test_undecidable_patch_marker(self):
        self.c.wheels["mcp-2.3.0-py3-none-any.whl"] = (
            [
                'anyio>=4.5; python_full_version < "3.12.4"',
                "pydantic-core==2.33.2",
                'pywin32>=310; sys_platform == "win32"',
            ],
            None,
            None,
        )
        self.rejects("undecidable marker")

    def test_interior_patch_marker_is_not_skipped(self):
        # Codex P2: only sampling X.Y.0 and a high patch let a 3.12.5-only dependency go missing.
        for mark in [
            'python_full_version == "3.12.5"',
            'python_full_version != "3.12.5"',
            'python_full_version >= "3.12.5" and python_full_version < "3.12.7"',
            'python_full_version == "3.12.5" or python_full_version == "3.12.6"',
        ]:
            with self.subTest(mark=mark):
                self.reset()
                self.c.wheels["mcp-2.3.0-py3-none-any.whl"] = (
                    [
                        "anyio>=4.5",
                        "pydantic-core==2.33.2",
                        'pywin32>=310; sys_platform == "win32"',
                        f"missing-package; {mark}",
                    ],
                    None,
                    None,
                )
                self.rejects("undecidable marker")

    def test_inactive_marker_lines_are_still_validated(self):
        # Codex P2: pip parses every requirement first; a bad specifier behind a false marker is invalid.
        for line in [
            'missing-package>=not-a-version; sys_platform == "does-not-exist"',
            'missing-package>=1; python_full_version == "0!3.12.5"',
            'missing-package>=1; extra == "never" and platform_release == "x"',
        ]:
            with self.subTest(line=line):
                self.reset()
                self.c.wheels["mcp-2.3.0-py3-none-any.whl"] = (
                    [
                        "anyio>=4.5",
                        "pydantic-core==2.33.2",
                        'pywin32>=310; sys_platform == "win32"',
                        line,
                    ],
                    None,
                    None,
                )
                with self.assertRaises(ValueError):
                    self.assets()

    def test_folded_metadata_headers_rejected(self):
        # Codex P2: a folded header ("mcp\n ==2.3.0") must not pass as a requirement.
        for line in ["mcp\n ==2.3.0", 'mcp==2.3.0;\n sys_platform == "win32"']:
            with self.subTest(line=line):
                self.reset()
                self.c.wheels[self.c.app] = ([line], ">=3.12", None)
                self.rejects("unsupported requirement")
        self.reset()
        self.c.wheels["anyio-4.9.0-py3-none-any.whl"] = (
            fx.WHEELS["anyio-4.9.0-py3-none-any.whl"][0],
            ">=3.9,\n !=3.12.5",
            None,
        )
        self.rejects("unsupported specifier")

    def test_epoch_forms_rejected(self):
        # Codex P2: explicit epochs (0!3.12.5) must not bypass patch sampling.
        for rp in [">=3.12,!=0!3.12.5", "!=0!3.12.5"]:
            with self.subTest(rp=rp):
                self.reset()
                self.c.wheels["anyio-4.9.0-py3-none-any.whl"] = (
                    fx.WHEELS["anyio-4.9.0-py3-none-any.whl"][0],
                    rp,
                    None,
                )
                self.rejects("unsupported specifier")

    def test_patch_invariant_markers_accepted(self):
        self.c.wheels["mcp-2.3.0-py3-none-any.whl"] = (
            [
                'anyio>=4.5; python_full_version < "3.13"',
                'pydantic-core==2.33.2; python_full_version >= "3.9.2"',
                'pywin32>=310; sys_platform == "win32"',
                'missing-package; python_full_version < "3.12"',
            ],
            None,
            None,
        )
        self.assets()

    def test_requires_python_interior_exclusion(self):
        for spec in [">=3.12,!=3.12.5", ">=3.12.3", "<3.12.9", "!=3.12.*"]:
            with self.subTest(spec=spec):
                self.reset()
                self.c.wheels["anyio-4.9.0-py3-none-any.whl"] = (
                    fx.WHEELS["anyio-4.9.0-py3-none-any.whl"][0],
                    spec,
                    None,
                )
                self.rejects("requires python")
        self.reset()
        self.c.wheels["anyio-4.9.0-py3-none-any.whl"] = (
            fx.WHEELS["anyio-4.9.0-py3-none-any.whl"][0],
            ">=3.12,!=3.11.5,<3.13",
            None,
        )
        self.assets()

    def test_spaced_extras_are_followed(self):
        # Codex P2: "mcp[ cli ]" must still pull in the extra == "cli" closure.
        for req in [
            "mcp[ cli ]==2.3.0",
            "mcp[ CLI , other ]==2.3.0",
            "mcp [cli] == 2.3.0",
        ]:
            with self.subTest(req=req):
                self.reset()
                self.c.wheels[self.c.app] = ([req], ">=3.12", None)
                self.rejects("missing dependency")

    def test_binary_abi_requires_concrete_platform(self):
        # Codex P2: python/ABI and platform are one triple; cp312/abi3 with "any" is not a real tag.
        for name in [
            "pydantic_core-2.33.2-cp312-cp312-any.whl",
            "pydantic_core-2.33.2-cp39-abi3-any.whl",
            "pydantic_core-2.33.2-py3-cp312-manylinux_2_17_x86_64.whl",
            "pydantic_core-2.33.2-py3-abi3-manylinux_2_17_x86_64.whl",
            "pydantic_core-2.33.2-cp311-cp311-manylinux_2_17_x86_64.whl",
            "pydantic_core-2.33.2-cp313-none-any.whl",
            "pydantic_core-2.33.2-py313-none-any.whl",
        ]:
            with self.subTest(name=name):
                self.reset()
                self.swap(LINUX, fx.LINUX_CORE, name)
                self.rejects("wheel platform")
        for name in [
            "pydantic_core-2.33.2-cp312-none-any.whl",
            "pydantic_core-2.33.2-py3-none-manylinux_2_17_x86_64.whl",
            "pydantic_core-2.33.2-cp312-none-manylinux_2_17_x86_64.whl",
        ]:
            with self.subTest(name=name):
                self.reset()
                self.swap(LINUX, fx.LINUX_CORE, name)
                self.assets()

    def test_macos_tags_follow_the_row_host_version(self):
        # Codex P2: a macos row is a macOS 14.0 host; accept exactly packaging's arm64 tag set for it.
        def macos_row(name):
            self.reset()
            self.c.rows[LINUX]["host"].update(os="macos", arch="arm64")
            self.swap(
                LINUX, fx.LINUX_CORE, f"pydantic_core-2.33.2-cp312-cp312-{name}.whl"
            )

        for tag in [
            "macosx_14_0_arm64",
            "macosx_11_0_arm64",
            "macosx_13_0_universal2",
            "macosx_10_9_universal2",
            "macosx_10_16_universal2",
        ]:
            with self.subTest(tag=tag):
                macos_row(tag)
                self.assets()
        for tag in [
            "macosx_14_1_arm64",
            "macosx_15_0_arm64",
            "macosx_12_3_universal2",
            "macosx_10_9_arm64",
            "macosx_10_16_x86_64",
            "macosx_10_3_universal2",
            "macosx_11_0_x86_64",
            "macosx_10_17_universal2",
            "macosx_11_0_intel",
            "win_amd64",
        ]:
            with self.subTest(tag=tag):
                macos_row(tag)
                self.rejects("wheel platform")

    def test_dist_info_directory_must_match_file_name(self):
        # Codex P2: the single .dist-info directory is the wheel's identity (pip parse_wheel).
        for info in [
            "other_pkg-2.33.2",
            "pydantic_core-2.33.1",
            "pydantic_core-2.33.2.post1",
            "pydantic_core",
            "pydantic_core-x",
        ]:
            with self.subTest(info=info):
                self.reset()
                self.c.dist_info = {fx.LINUX_CORE: info}
                self.rejects("wheel metadata")
        for info in [
            "Pydantic.Core-2.33.2",
            "pydantic-core-2.33.2",
            "pydantic_core-2.33.2.0",
        ]:
            with self.subTest(info=info):
                self.reset()
                self.c.dist_info = {fx.LINUX_CORE: info}
                self.assets()

    def test_wheel_version_header(self):
        # Codex P2: WHEEL must carry one Wheel-Version major.minor with major 1 (pip parse_wheel).
        for value in [None, "2.0", "2.1", "0.9", "1", "1.0.0", "1.x", "one", "", "١.0"]:
            with self.subTest(value=value):
                self.reset()
                self.c.wheel_version = {fx.LINUX_CORE: value}
                self.rejects("wheel metadata")
        for value in ["1.0", "1.9", " 1.10 "]:
            with self.subTest(value=value):
                self.reset()
                self.c.wheel_version = {fx.LINUX_CORE: value}
                self.assets()

    def test_non_ascii_metadata_values_fail_closed(self):
        self.c.wheels["typing_extensions-4.14.0-py3-none-any.whl"] = (
            ["caf\u00e9-pkg"],
            None,
            None,
        )
        with self.assertRaises(ValueError):
            self.assets()

    def test_substring_marker_on_version_rejected(self):
        # Codex security: "in"/"not in" on version variables escapes patch-boundary sampling.
        for mark in [
            '"12.5" in python_full_version',
            '"12.5" not in python_full_version',
            'python_version in "3.12 3.13"',
            'implementation_version not in "3.12.5"',
        ]:
            with self.subTest(mark=mark):
                self.reset()
                self.c.wheels["mcp-2.3.0-py3-none-any.whl"] = (
                    [
                        "anyio>=4.5",
                        "pydantic-core==2.33.2",
                        'pywin32>=310; sys_platform == "win32"',
                        f"missing-package; {mark}",
                    ],
                    None,
                    None,
                )
                self.rejects("unsupported marker")

    def test_unsupported_hosts(self):
        for key, value in [
            ("os", "freebsd"),
            ("arch", "arm64"),
            ("python", "3.13"),
            ("python", "3.12.1"),
            ("client", "codex"),
        ]:
            with self.subTest(**{key: value}):
                self.reset()
                self.c.rows[LINUX]["host"][key] = value
                self.rejects("unsupported host")

    def test_legacy_four_pin_layout_and_v1_rejected(self):
        self.c.payload["pins"] = dict(
            kapa_edu_1="1" * 40,
            kapa_edu_2="2" * 40,
            kapa_skills="a" * 40,
            kapa_knowledge="f" * 40,
        )
        self.rejects("source layout")
        self.reset()
        self.c.payload["schema"] = 1
        self.rejects("unsupported schema")
        for raw in [b'{"schema":"2"}', b"[]", b'{"schema":true}']:
            with self.assertRaisesRegex(ValueError, "^unsupported schema$"):
                v.validate(raw)

    def test_bundle_head_must_be_the_pin(self):
        self.c.bundles["kapa_skills"] = (
            b"# v2 git bundle\n-"
            + b"1" * 40
            + b" base\n"
            + fx.PINS["kapa_skills"].encode()
            + b" refs/heads/snapshot\n\nPACK"
        )
        self.rejects("bundle head")
        self.reset()
        self.c.bundles["kapa_skills"] = fx.bundle_bytes(
            fx.PINS["kapa_skills"], version=3
        )
        self.assets()


class Parsers(unittest.TestCase):
    def test_specifiers(self):
        yes = [
            ("2.33.2", "==2.33.2"),
            ("4.9.0", ">=4.5,<5"),
            ("2.0", "==2.0.0"),
            ("1.5.3", "!=1.4.*"),
            ("0.9", "<1.0"),
            ("1.0.1", ">1.0"),
            ("1.0rc1", "<1.0rc2"),
            ("1.0.post2", ">1.0.post1"),
            ("3.12.0", ">= 3.12"),
            ("3", ""),
            ("2.5", "==2.*"),
        ]
        no = [
            ("4.4", ">=4.5"),
            ("1.4.9", "!=1.4.*"),
            ("1.0.dev1", ">=1.0"),
            ("3.12.999", "<3.12.5"),
            ("1.0rc1", "<1.0"),
            ("1.0.dev1", "<1.0"),
            ("1.0.post1", ">1.0"),
            ("3.0", "==2.*"),
        ]
        for value, spec in yes:
            self.assertTrue(v.satisfies(value, spec), (value, spec))
        for value, spec in no:
            self.assertFalse(v.satisfies(value, spec), (value, spec))
        for value, spec in [
            ("1.0+local", ">=1"),
            ("1!1.0", ">=1"),
            ("1.0", ">=1!1.0"),
            ("1.0", ">=1.0+x"),
            ("1.0", ">=foo"),
            ("1.0", "=>1"),
            ("1.0", "~=1.4"),
            ("1.0", "===1.0"),
            ("1.0", ">=1.*"),
            ("1.0", "==1.0rc1.*"),
            ("1.0RC1", ">=1"),
            ("1.0", ">=1.0,"),
            ("1.0", ">=1.0 <2"),
        ]:
            with self.assertRaises(ValueError, msg=(value, spec)):
                v.satisfies(value, spec)
        for spec in [">=3.12.5.1", ">=3", ">=3.12rc1", "!=0!3.12.5", ">=3.12,<4.0.0+x"]:
            with self.assertRaises(ValueError, msg=spec):
                v.specifiers(spec, python=True)

    def test_markers(self):
        env = v.environments(fx.LINUX)[0]
        node = v.parse_marker(
            'sys_platform == "linux" and (python_version >= "3.10" or platform_system == "Windows")'
        )
        self.assertTrue(v.evaluate(node, env))
        self.assertFalse(
            v.evaluate(
                v.parse_marker("platform_python_implementation != 'CPython'"), env
            )
        )
        for text in [
            'platform_release == "6"',
            'sys_platform < "linux"',
            'python_version >= "3.10" garbage',
            '(sys_platform == "nt"',
            '"linux" == sys_platform',
            "'linux' in sys_platform",
            'python_full_version == "0!3.12.5"',
            'python_full_version == "3.12.5+local"',
            'python_version == "3.12.5"',
            'python_version ~= "3.12"',
            'python_version === "3.12"',
            'extra != "cli"',
            'os_name == "nt"',
            'implementation_version >= "3.12"',
            "sys_platform == linux",
            'sys_platform == " linux"',
            "",
            " ",
            "and",
            'sys_platform == "linux" and',
            '((((((((((sys_platform == "linux"))))))))))',
        ]:
            with self.assertRaises(ValueError, msg=text):
                v.parse_marker(text)

    def test_requirements(self):
        self.assertEqual(
            v.requirement('Typing_Extensions (>=4.5) ; python_version < "3.13"')[:3],
            ("typing-extensions", frozenset(), ((">=", "4.5", False),)),
        )
        self.assertEqual(v.requirement("uvicorn[Standard]>=0.31.1")[1], {"standard"})
        self.assertEqual(
            v.requirement("mcp[ cli ,  Rich_Text ]==2.3.0")[1], {"cli", "rich-text"}
        )
        for text in [
            "pkg @ https://example.invalid/pkg.whl",
            'missing-package>=not-a-version; sys_platform == "nope"',
            "pkg>=1;",
            "pkg[cli",
            "pkg (>=1",
            "pkg>=0!1.0",
            "pkg==1.0+local",
            "pkg~=1.0",
            "pkg===1.0",
            "-pkg",
            'pkg; os_name == "nt"',
            'pkg>=1 ; "12.5" in python_full_version',
        ]:
            with self.assertRaises(ValueError, msg=text):
                v.requirement(text)


if __name__ == "__main__":
    unittest.main()
