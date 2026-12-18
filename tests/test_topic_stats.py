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
        for stage, last_caption, example in [
            (1, "감정평가관계법규 주제별 문항 수", "구 지적법·측량수로지적법 계열"),
            (2, "감정평가 및 보상법규 배점(점)", "27회 2번 첫 물음"),
        ]:
            html = page(stage)
            self.assertEqual(html.count('class="exam-crosswalk"'), 1)
            block = html.split("<caption>" + last_caption, 1)[1]
            tail = block.split("</table></div>", 1)[1].strip()
            self.assertTrue(tail.startswith('<details class="exam-crosswalk" data-search-exclude>'
                                            '<summary>구법과 현행법 대응 보기</summary>'))
            note = tail.split("</details>", 1)[0]
            self.assertIn(example, note)
            self.assertIn("/법령/", note)

    def test_first(self):
        html = page(1)
        self.assertEqual(html.count('class="exam-scroll"'), 10)
        self.assertIn("부동산학원론 주제별 문항 수 (27–37회)", html)
        self.assertIn("재무보고 개념체계", html)
        self.assertIn("/법령/공간정보의구축및관리등에관한법률", html)
        self.assertEqual(html.count("구법"), html.count('<details class="exam-crosswalk"'))
        self.assertNotIn("REPORT.txt", html)

    def test_admin_guide(self):
        self.assertNotIn("exam-guide", page(1))
        html = page(2)
        self.assertEqual(html.count('<details class="exam-guide">'), 1)
        note = html.split('<details class="exam-guide">')[1].split('</details>')[0]
        for term in ("평등", "신뢰보호", "권한남용금지", "법규명령", "행정규칙", "대집행",
                     "비권력적", "계획재량", "계획보장청구권", "하자 치유", "/법령/행정기본법"):
            self.assertIn(term, note)
        self.assertNotIn("exam-stats", note)

    def test_second(self):
        html = page(2)
        self.assertNotIn("rowspan", html.split('<details class="exam-guide"')[0])
        self.assertEqual(html.count("<caption>"), 9)
        self.assertIn("감정평가실무 소문항 수 (25–37회)", html)
        self.assertIn("보상법규 소문항 수 (19–37회)", html)
        self.assertEqual(html.count("배점(점) (25–37회)"), 6)
        for law in ["행정소송법", "행정심판법", "공익사업을위한토지등의취득및보상에관한법률"]:
            self.assertIn("/법령/" + law, html)
        for area, total in [("보상평가", 310), ("미배분", 10), ("혼합미배분", 0), ("행정법 일반", 75)]:
            self.assertIn(f">{area}</th><td>{total}</td>", html)
        self.assertIn(">토지보상법</a></th><td>445</td>", html)
        self.assertIn("토지보상법상 이의신청(10점)", html)
        self.assertIn("행정법 일반의 하자 치유(15점)", html)
        self.assertEqual(html.count(">전체</th><td>1300</td>"), 3)
        self.assertNotIn(">미확정</th>", html)
        sample = table("결측", [25, 26], {("기초",): Counter({25: 1})}, Counter({25: 1, 26: 0}))
        self.assertEqual(sample.count("<td>—</td>"), 1)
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
