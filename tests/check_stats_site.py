# SPDX-License-Identifier: AGPL-3.0-only
import json
import unittest
from pathlib import Path
from urllib.parse import unquote

from tools.topic_stats import crosswalk

SITE = Path(__file__).resolve().parents[1] / "site"


class PublishedStats(unittest.TestCase):
    def test_current_only(self):
        self.check_site(SITE, False)

    def check_site(self, site, candidate):
        root = site / "topic-stats"
        self.assertEqual(
            {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()},
            {"1/index.html", "2/index.html"},
        )
        exceptions = {}
        for stage, subject in [("1", "appraisal_law"), ("2", "compensation_law")]:
            path = root / stage / "index.html"
            html = path.read_text(encoding="utf8")
            for sha in (
                "d8a741b00b4854c35675823f77e3a8c8fa449e97",
                "2ea4481c7ffdc88ed2c328d83361b101a33a5f99",
            ):
                self.assertIn(
                    f'href="https://github.com/kapanet-dev/kapa_exam/commit/{sha}"',
                    html,
                )
            snippet = crosswalk(subject).strip()
            if candidate:
                snippet = snippet.replace(" data-search-exclude", "")
            exceptions[path] = snippet
            html = path.read_text(encoding="utf-8")
            self.assertEqual(html.count(snippet), 1)
            self.assertIn("현행 분류로 집계했습니다", html)
        filename = "search.json" if candidate else "search/search_index.json"
        index = json.loads((site / filename).read_text(encoding="utf-8"))
        self.assertNotIn("목차별 분류표", str(index))
        legacy = r"구법|구 지적법|측량수로지적법|구 국토계획법|토지수용법|부동산\s*가격공시\s*및\s*감정평가에\s*관한\s*법률"
        self.assertNotRegex(unquote(str(index)), legacy)
        for path in site.rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            if path in exceptions:
                text = text.replace(exceptions[path], "")
            text = unquote(text)
            self.assertNotRegex(text, legacy, str(path))
            self.assertNotRegex(
                text, r"topic-stats/[^\"'<> ]+\.(?:svg|txt|json)", str(path)
            )
