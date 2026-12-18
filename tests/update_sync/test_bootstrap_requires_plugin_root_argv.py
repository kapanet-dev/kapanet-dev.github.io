# SPDX-License-Identifier: AGPL-3.0-only
"""P2 gate (3), hub side: Claude rows need ${CLAUDE_PLUGIN_ROOT} argv and host-launched, contained bootstrap evidence."""

import copy
import unittest

import v2_fixtures as fx
from v2_fixtures import v


class PluginRootArgv(unittest.TestCase):
    def check(self, host, mutate, reason):
        launch = fx.launch(host)
        mutate(launch)
        with self.assertRaisesRegex(ValueError, "^" + reason + "$"):
            v.check_launch(launch, host)

    def test_real_launch_evidence_accepted(self):
        for host in (fx.LINUX, fx.WINDOWS):
            v.check_launch(fx.launch(host), host)

    def test_boolean_only_fixture_rejected(self):
        with self.assertRaisesRegex(ValueError, "^launch fields$"):
            v.check_launch({"contained_bootstrap": True}, fx.LINUX)

    def test_declared_args_need_plugin_root_token(self):
        for host in (fx.LINUX, fx.WINDOWS):
            root = fx.launch(host)["plugin_root"]
            for args in [
                ["-I", "-B", root + "/entry.py"],
                ["-I", "-B", "entry.py"],
                ["-I", "-B", "./entry.py"],
                ["${CLAUDE_PLUGIN_ROOT}/entry.py"],
                ["-B", "${CLAUDE_PLUGIN_ROOT}/entry.py"],
                [
                    "-I",
                    "-B",
                    "${CLAUDE_PLUGIN_ROOT}/entry.py",
                    "${CLAUDE_PLUGIN_ROOT}/x",
                ],
                ["-I", "-B", "${CLAUDE_PLUGIN_ROOT}/other.py"],
            ]:
                with self.subTest(host=host["os"], args=args):

                    def mutate(L, args=args):
                        L["declared_args"] = list(args)
                        L["observed_argv"] = [L["python"]] + [
                            a.replace("${CLAUDE_PLUGIN_ROOT}", L["plugin_root"])
                            for a in args
                        ]

                    self.check(host, mutate, "plugin root argv")

    def test_host_must_substitute_the_token(self):
        def literal(L):
            L["observed_argv"][3] = "${CLAUDE_PLUGIN_ROOT}/entry.py"

        def other_root(L):
            L["observed_argv"][3] = "/home/u/project/.claude/entry.py"

        def other_python(L):
            L["observed_argv"][0] = "/usr/bin/python3"

        def dropped_isolation(L):
            del L["observed_argv"][1]

        for mutate in (literal, other_root, other_python, dropped_isolation):
            with self.subTest(mutate.__name__):
                self.check(fx.LINUX, mutate, "host substitution")

    def test_flags_compare_exactly_on_windows(self):
        # Codex P2: ntpath.normcase must not fold "-I"/"-B" (or other arguments) to lower case.
        for host in (fx.WINDOWS, fx.LINUX):
            for i, flag in ((1, "-i"), (2, "-b"), (1, "-I "), (2, "/B")):
                with self.subTest(host=host["os"], flag=flag):
                    self.check(
                        host,
                        lambda L, i=i, flag=flag: L["observed_argv"].__setitem__(
                            i, flag
                        ),
                        "host substitution",
                    )

            def extra_arg(L):
                L["declared_args"].append("--Mode=Read")
                L["observed_argv"].append("--mode=read")

            with self.subTest(host=host["os"], extra=True):
                self.check(host, extra_arg, "host substitution")
        launch = fx.launch(
            fx.WINDOWS
        )  # paths still compare case-insensitively on Windows
        launch["observed_argv"][0] = launch["observed_argv"][0].upper()
        launch["observed_argv"][3] = launch["observed_argv"][3].lower()
        v.check_launch(launch, fx.WINDOWS)

    def test_bootstrap_must_resolve_inside_plugin_root(self):
        def escaped(L):
            L["entry_realpath"] = (
                "/home/u/.claude/plugins/cache/kapanet/kapa/1.2.3/../../evil/entry.py"
            )

        self.check(fx.LINUX, escaped, "contained bootstrap")

        def sibling(L):
            L["entry_realpath"] = L["plugin_root"] + "-evil/entry.py"

        self.check(fx.LINUX, sibling, "contained bootstrap")
        self.check(
            fx.WINDOWS,
            lambda L: L.update(entry_realpath=r"C:\Users\u\entry.py"),
            "contained bootstrap",
        )

    def test_windows_paths_compare_case_insensitively(self):
        launch = fx.launch(fx.WINDOWS)
        launch["entry_realpath"] = launch["entry_realpath"].upper()
        v.check_launch(launch, fx.WINDOWS)

    def test_relative_paths_rejected(self):
        for key in ("python", "plugin_root", "entry_realpath", "cwd", "project_cwd"):
            with self.subTest(key=key):
                self.check(
                    fx.LINUX,
                    lambda L, key=key: L.update({key: "relative/path"}),
                    "launch fields",
                )
        self.check(fx.LINUX, lambda L: L.update(server_id="kapa"), "launch fields")

    def test_project_cwd_and_environment_isolation(self):
        cases = [
            lambda L: L.update(cwd=L["project_cwd"]),
            lambda L: L.update(cwd=L["project_cwd"] + "/sub"),
            lambda L: L.update(
                python=L["project_cwd"] + "/.venv/bin/python",
                observed_argv=[L["project_cwd"] + "/.venv/bin/python"]
                + L["observed_argv"][1:],
            ),
            lambda L: L["env_keys"].append("PYTHONPATH"),
            lambda L: L["env_keys"].append("UV_INDEX_URL"),
            lambda L: L["env_keys"].append("virtual_env"),
            lambda L: L["env_keys"].remove("KAPA_TRANSPORT"),
        ]
        for i, mutate in enumerate(cases):
            with self.subTest(case=i):
                self.check(fx.LINUX, mutate, "isolated launch")

    def test_report_without_launch_rejected_end_to_end(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            c = fx.Candidate(tmp)
            raw = c.build()
            bound = v.binding(raw, dict(fx.candidate_identity()), "d" * 64, c.assets)
            reports = {}
            for row in c.final["rows"]:
                e = fx.report(vars(v), c.final, bound, row)
                if row.startswith("linux"):
                    e = copy.deepcopy(e)
                    e["launch"] = {"contained_bootstrap": True}
                reports[row] = v.encode(e)
            with self.assertRaisesRegex(ValueError, "^launch fields$"):
                v.verify_reports(
                    raw, bound, reports, {k: v.sha(r) for k, r in reports.items()}, None
                )


if __name__ == "__main__":
    unittest.main()
