# SPDX-License-Identifier: AGPL-3.0-only
import unittest
from collections import Counter
from types import SimpleNamespace
from urllib.parse import unquote

from tools.topic_stats import load, on_page_markdown, table


def page(stage):
    file = SimpleNamespace(src_uri=f"topic-stats/{stage}.md")
    html = on_page_markdown("구법(출제 당시) REPORT.txt", SimpleNamespace(file=file))
    return unquote(html)


class CurrentStats(unittest.TestCase):
    def test_consecutive_areas_only(self):
        groups = {("A", "a"): {1: 1}, ("A", "b"): {1: 2},
                  ("B", "c"): {1: 3}, ("A", "d"): {1: 4}}
        html = table("test", [1], groups, {1: 10}, topics=True)
        blocks = html.split("<tbody>")[1:]
        self.assertEqual(len(blocks), 4)
        for block, area, size in zip(blocks, ["A", "B", "A", "전체"], [2, 1, 1, 1]):
            self.assertEqual(block.count('scope="rowgroup"'), 1)
            self.assertIn(f'rowspan="{size}" class="exam-area">{area}</th>', block)
            self.assertEqual(block.count('scope="row"'), size)
        self.assertIn('<tr><th scope="row">b</th><td>2</td>', blocks[0])

    def test_crosswalk(self):
        for stage, subject, count, example in [
            (1, "감정평가관계법규", 2, "22회 19번"),
            (2, "감정평가 및 보상법규", 3, "27회 2번 첫 물음"),
        ]:
            blocks = page(stage).split("<caption>")[1:]
            self.assertEqual(sum(b.startswith(subject) for b in blocks), count)
            for block in blocks:
                tail = block.split("</table></div>")[1].strip()
                if block.startswith(subject):
                    self.assertTrue(tail.startswith('<details class="exam-crosswalk" data-search-exclude>'
                                                    '<summary>구법과 현행법 대응 보기</summary>'))
                    self.assertIn(example, tail)
                    self.assertIn("/법령/", tail)
                    self.assertIn("</details>", tail)
                else:
                    self.assertNotIn("exam-crosswalk", tail)

    def test_first(self):
        html = page(1)
        self.assertEqual(html.count('class="exam-scroll"'), 10)
        self.assertIn("부동산학원론 주제별 문항 수 (27–37회)", html)
        self.assertIn("재무보고 개념체계", html)
        self.assertIn("/법령/공간정보의구축및관리등에관한법률", html)
        self.assertEqual(html.count("구법"), html.count('<details class="exam-crosswalk"'))
        self.assertNotIn("REPORT.txt", html)

    def test_second(self):
        html = page(2)
        self.assertNotIn("rowspan", html)
        self.assertEqual(html.count("<caption>"), 9)
        self.assertIn("감정평가실무 소문항 수 (25–37회)", html)
        self.assertIn("보상법규 소문항 수 (19–37회)", html)
        self.assertEqual(html.count("배점(점) (25–37회)"), 6)
        for law in ["행정소송법", "행정심판법", "공익사업을위한토지등의취득및보상에관한법률"]:
            self.assertIn("/법령/" + law, html)
        for area, total in [("보상평가", 310), ("미배분", 10), ("혼합미배분", 25)]:
            self.assertIn(f">{area}</th><td>{total}</td>", html)
        self.assertEqual(html.count(">전체</th><td>1300</td>"), 3)
        self.assertIn("<td>—</td>", html)
        self.assertEqual(html.count("구법"), html.count('<details class="exam-crosswalk"'))

    def test_category_totals_and_public_scope(self):
        data = load()
        actual = Counter()
        for file in ["first.csv", "law.csv", "valuation.csv"]:
            for row in data[file]:
                category = row.get("major_id") or row.get("law") or row["major"]
                for metric in ["questions", "subquestions", "known_points", "unallocated_points"]:
                    if row.get(metric):
                        if int(row["round"]) < 25:
                            self.assertIn(metric, ["questions", "subquestions"] if file == "law.csv" else ["questions"])
                        actual[row["subject"], category, metric] += int(row[metric])
        expected = {(r["subject"], r["category"], r["metric"]): int(r["total"])
                    for r in data["categories.csv"]}
        self.assertEqual(dict(actual), expected)
