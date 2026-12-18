# SPDX-License-Identifier: AGPL-3.0-only
import json
import unittest
from pathlib import Path
from urllib.parse import unquote

SITE = Path(__file__).resolve().parents[1] / "site"


class PublishedStats(unittest.TestCase):
    def test_current_only(self):
        root = SITE / "topic-stats"
        self.assertEqual({p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()},
                         {"1/index.html", "2/index.html"})
        for stage in ("1", "2"):
            html = (root / stage / "index.html").read_text(encoding="utf-8")
            self.assertIn("현행 분류로 집계했습니다", html)
        index = json.loads((SITE / "search/search_index.json").read_text(encoding="utf-8"))
        self.assertNotIn("구법", str(index))
        for path in SITE.rglob("*.html"):
            text = unquote(path.read_text(encoding="utf-8"))
            self.assertNotRegex(text, r"구법|topic-stats/[^\"'<> ]+\.(?:svg|txt|json)", str(path))
