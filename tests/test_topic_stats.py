# SPDX-License-Identifier: AGPL-3.0-only
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree as ET

from tools.topic_stats import label, on_page_markdown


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
                rounds = [h.text for h in table.findall("./thead/tr/th")[1:]]
                values = []
                for row in table.findall("./tbody/tr"):
                    name = "".join(row.find("th").itertext())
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
