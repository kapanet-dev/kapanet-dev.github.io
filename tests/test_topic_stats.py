# SPDX-License-Identifier: AGPL-3.0-only
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree as ET

from tools.topic_stats import correspondence, label, on_page_markdown


class TopicStats(unittest.TestCase):
    def test_both_exams(self):
        root = Path(__file__).resolve().parents[1] / "docs/topic-stats"
        for stage, subjects in [(1, 5), (2, 3)]:
            path = root / f"{stage}.md"
            page = SimpleNamespace(file=SimpleNamespace(
                src_uri=f"topic-stats/{stage}.md", abs_src_path=str(path)))
            result = on_page_markdown(path.read_text("utf8"), page)
            self.assertNotIn(".svg", result)
            tables = re.findall(r'<table class="exam-stats">.*?</table>', result)
            self.assertEqual(len(tables), subjects * 3)
            for filename, markup in zip(re.findall(r"\(([^()]+\.svg)\)", path.read_text("utf8")),
                                        [t for i, t in enumerate(tables) if i % 3], strict=True):
                table = ET.fromstring(markup)
                headers = [h.text for h in table.findall("./thead/tr/th")]
                topics = filename.endswith("heatmap.svg")
                rounds = headers[2:] if topics else headers[1:]
                if topics:
                    self.assertEqual(headers[:2], ["영역", "주제"])
                    seen = set()
                    for group in table.findall("tbody"):
                        areas = {"".join(h.itertext()) for h in group.findall("./tr/th[1]")}
                        self.assertEqual(len(areas), 1)
                        self.assertTrue(areas.isdisjoint(seen))
                        seen.update(areas)
                    if "economics" in filename:
                        mapping = {r[1].text: r[0].text for r in table.findall("./tbody/tr")}
                        for topic in ("GDP의 측정", "IS–LM 균형과 구축효과"):
                            self.assertEqual(mapping[topic], "거시경제학")
                values = []
                for row in table.findall("./tbody/tr"):
                    name = "".join(row.findall("th")[-1].itertext())
                    for exam, cell in zip(rounds, row.findall("td"), strict=True):
                        values.append(f"{exam} {name}: {cell.text}" if filename.endswith("areas.svg")
                                      else f"{name} {exam}: {cell.text}문항")
                svg = ET.parse(root / filename)
                expected = [n.text for n in svg.findall(".//{*}g//{*}title")]
                self.assertCountEqual(values, expected, filename)

    def test_laws(self):
        for name in ("구법(출제 당시)", "세 법률의 적용·행정구제", "구 통합법의 가격공시"):
            self.assertEqual(label(name), name)
        for name in ("건축법", "민법총칙", "물권법"):
            self.assertIn("https://www.law.go.kr/", label(name))

    def test_historical_correspondence(self):
        root = Path(__file__).resolve().parents[1] / "docs/topic-stats"
        report = (root / "REPORT.txt").read_text("utf8")
        first = correspondence((root / "1.md").read_text("utf8"), "1", report)
        second = correspondence((root / "2.md").read_text("utf8"), "2", report)
        for text in ("지적법 | 19~20회 | 8문항", "측량ㆍ수로조사 및 지적에 관한 법률 | 21~26회 | 24문항",
                     "27~37회 | 44문항", "29문항", "19회 35번, 21회 34번, 22회 33번",
                     "76 (10.00%) | 100 (13.16%)", "현행 영역에 합산하지 않았습니다",
                     "https://www.law.go.kr/법령/공간정보의구축및관리등에관한법률",
                     "cadastre-statistics-revision.json", "출제 당시 문구와 원정답"):
            self.assertIn(text, first)
        self.assertEqual(first.count("760문항 중 76문항"), 1)
        self.assertIn("제19·21·25회", second)
        self.assertIn("총 3대문항", second)
        self.assertIn("중복 합산하지 않았습니다", second)
        for page in (first, second):
            self.assertIn("/법령/부동산가격공시에관한법률", page)
            self.assertIn("/법령/감정평가및감정평가사에관한법률", page)
            self.assertNotIn("EXAM/", page)
        historical = re.findall(r"^\| 구법\(출제 당시\) \| ([0-9 |]+)$", report, re.M)
        self.assertEqual([sum(map(int, re.findall(r"\d+", r))) for r in historical], [132, 3])

    def test_new_report_does_not_inherit_reviewed_counts(self):
        source = "## 감정평가관계법규\n\n### 현행 법령 계열로 다시 집계하면\n76문항\n### 영역별 평균 비중\n"
        result = correspondence(source, "1", "new report")
        self.assertIn("새 판본 확인 전", result)
        self.assertIn("영역별 평균 비중", result)
        self.assertNotIn("76문항", result)
