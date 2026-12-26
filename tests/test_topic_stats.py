# SPDX-License-Identifier: AGPL-3.0-only
import unittest
import re
from pathlib import Path
from unittest.mock import patch
from collections import Counter
from types import SimpleNamespace
from urllib.parse import unquote

from tools.topic_stats import (
    SECOND,
    group_scores,
    load,
    render,
    second_details,
    topic_key,
    on_page_markdown,
    table,
    toc_paths,
)


def page(stage):
    file = SimpleNamespace(src_uri=f"topic-stats/{stage}.md")
    html = on_page_markdown("구법(출제 당시) REPORT.txt", SimpleNamespace(file=file))
    return unquote(html)


class HubResources(unittest.TestCase):
    def test_first_difficulty_guide(self):
        docs = Path(__file__).resolve().parents[1] / "docs"
        resources = (docs / "resources.md").read_text(encoding="utf-8")
        first = (
            (docs / "exams.md").read_text(encoding="utf-8").split("## 2차 논술형")[0]
        )
        url = "https://huggingface.co/datasets/kapanet-dev/kapa-exam-1st-difficulty"
        self.assertIn(f"]({url})", resources)
        self.assertIn("](exams.md#first-difficulty)", resources)
        guide = first.split("{ #first-difficulty }")[1]
        self.assertIn(f"]({url}/tree/0bbcdd991d2d12c1a12e0adfa9fe271977903710)", guide)
        for condition in (
            "932문항",
            "eligible = 1",
            "review_state = accepted",
            "`valid`",
            "`answer-changed`",
            "`revised`",
            "as_of",
        ):
            with self.subTest(condition=condition):
                self.assertIn(condition, guide)

    def test_local_preview(self):
        readme = Path(__file__).resolve().parents[1] / "README.md"
        text = readme.read_text(encoding="utf-8")
        preview = text.split("### Zensical 로컬 미리보기", 1)[1].split("### ", 1)[0]
        self.assertNotIn("mkdocs serve", text.lower())
        for python in ("./.venv/Scripts/python.exe", ".venv/bin/python"):
            self.assertIn(f"{python} -m tools.zensical_parity --preview", preview)

    def test_preview_build_only_runs_zensical(self):
        import tempfile
        from tools import zensical_parity

        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(zensical_parity, "stage_skills") as stage,
            patch("subprocess.run") as run,
        ):
            zensical_parity.build(Path(directory), baseline=False)
            stage.assert_called_once()
            run.assert_called_once()
            self.assertEqual(
                run.call_args.args[0][1:],
                ["-m", "zensical", "build", "--clean", "--strict"],
            )

    def test_shared_workflow_license(self):
        resources = Path(__file__).resolve().parents[1] / "docs/resources.md"
        rows = resources.read_text(encoding="utf-8").splitlines()
        workflow = [row for row in rows if row.startswith("| 공통 워크플로 |")]
        self.assertEqual(len(workflow), 1)
        self.assertIn(
            "[AGPL-3.0-only](https://github.com/kapanet-dev/.github/blob/main/LICENSE)",
            workflow[0],
        )


class CurrentStats(unittest.TestCase):
    def test_exported_toc(self):
        data = load()
        for stage, file, count in [(1, "first.csv", 138), (2, "second_topics.csv", 81)]:
            rows = data[file]
            expected = {(r["subject"], *topic_key(r)) for r in rows if r["authority"]}
            self.assertEqual(len(expected), count)
            subjects = {key[0] for key in expected}
            actual = {
                (subject, *key)
                for subject in subjects
                for key in toc_paths(rows, subject)
            }
            self.assertEqual(actual, expected)
            self.assertEqual(page(stage).count("<summary>목차별 분류표"), len(subjects))
        self.assertIn("K-IFRS › 제1007호", page(1))
        self.assertIn("감정평가 실무기준 › 600 물건별 감정평가 › 610 › 3.2", page(2))

    def test_toc_safety_and_conflicts(self):
        row = dict(
            subject="civil_law",
            major="A",
            minor="a",
            authority="민법",
            chapter="제1장",
            source_url="https://www.law.go.kr/법령/민법",
        )
        for url in (
            "javascript:alert(1)",
            "//www.law.go.kr/a",
            "http://law.go.kr/a",
            "https://law.go.kr.evil.org/a",
            "https://law.go.kr@evil.org/a",
            'https://law.go.kr/"onclick="x',
            "https://law.go.kr/a\\b",
        ):
            self.assertFalse(toc_paths([dict(row, source_url=url)], "civil_law"))
        for change in (dict(authority=""), dict(chapter="제2장"), dict(source_url="")):
            self.assertFalse(toc_paths([row, dict(row, **change), row], "civil_law"))

    def test_toc_preserves_tables(self):
        data = load()
        for stage, file in [(1, "first.csv"), (2, "second_topics.csv")]:
            rows = data[file]
            for row in rows:
                row.update(authority="", source_url="")
            with patch("tools.topic_stats.load", return_value=data):
                before = page(stage)
                for row in rows:
                    if row["subject"] == rows[0]["subject"]:
                        row.update(
                            authority="기준 <A>",
                            part="편",
                            chapter="장",
                            section="절",
                            source_url="https://www.law.go.kr/LSW/admRulInfoP.do?admRulSeq=1&chrClsCd=2",
                            basis="internal",
                        )
                after = page(stage)
                self.assertEqual(after.count("<summary>목차별 분류표"), 1)
                self.assertIn('class="exam-path-short" data-search-exclude', after)
                self.assertIn("기준 &lt;A&gt; › 편 › 장 › 절", after)
                self.assertIn("admRulSeq=1&amp;chrClsCd=2", after)
                self.assertNotIn("internal", after)
                stripped = re.sub(
                    r'<details class="exam-toc" data-search-exclude>.*?</details>\n\n',
                    "",
                    after,
                    flags=re.S,
                )
                stripped = re.sub(
                    r'<span class="exam-path(?:-short)?" data-search-exclude>.*?</a></span>',
                    "",
                    stripped,
                )
                self.assertEqual(before, stripped)

    def test_consecutive_areas_only(self):
        groups = {
            ("A", "a"): {1: 1},
            ("A", "b"): {1: 2},
            ("B", "c"): {1: 3},
            ("A", "d"): {1: 4},
        }
        html = table("test", [1], groups, {1: 10}, topics=True, subject="economics")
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
            if stage == 2:
                self.assertTrue(tail.startswith("</details>"))
                tail = tail.removeprefix("</details>").strip()
            self.assertTrue(
                tail.startswith(
                    '<details class="exam-crosswalk" data-search-exclude>'
                    "<summary>구법과 현행법 대응 보기</summary>"
                )
            )
            note = tail.split("</details>", 1)[0]
            self.assertIn(example, note)
            self.assertIn("/법령/", note)

    def test_round_folders(self):
        from tools.topic_stats import FIRST, SECOND
        import re

        for stage, directory, subjects in [(1, "first", FIRST), (2, "second", SECOND)]:
            html = page(stage)
            for name in subjects.values():
                section = html.split(f"## {name}\n\n", 1)[1].split("\n## ", 1)[0]
                overview, detail = section.split("</details>", 1)
                self.assertTrue(overview.startswith('<details class="exam-overview">'))
                count = 1 if stage == 1 else 3
                self.assertEqual(overview.count('<table class="exam-stats">'), count)
                headers = re.findall(
                    r'<table class="exam-stats">.*?<thead><tr>(.*?)</tr>', detail, re.S
                )
                self.assertEqual(len(headers), count)
                for header in headers:
                    self.assertTrue(
                        header.startswith(
                            '<th scope="col">영역</th><th scope="col">주제</th><th scope="col">합계</th>'
                        ),
                        name,
                    )
            tables = re.findall(r'<table class="exam-stats">(.*?)</table>', html, re.S)
            self.assertEqual(len(tables), 10 if stage == 1 else 18)
            for tab in tables:
                (subject,) = [
                    k
                    for k, title in subjects.items()
                    if tab.startswith("<caption>" + title)
                ]
                header = tab.split("</thead>")[0]
                links = re.findall(r'href="([^"]+)"[^>]*>([0-9]+)회</a>', header)
                first = int(re.search(r"\((\d+)–37회\)", header)[1])
                expected = [
                    (
                        f"https://github.com/kapanet-dev/kapa_exam/tree/main/{directory}/{subject}/{n}",
                        str(n),
                    )
                    for n in range(first, 38)
                ]
                self.assertEqual(links, expected)

    def test_shared_area_preserves_law_titles_and_paths(self):
        subject = "appraisal_law"
        base = dict(subject=subject, round="37")
        area = "도시정비법/소규모주택정비법"
        laws = ("도시 및 주거환경정비법", "빈집 및 소규모주택 정비에 관한 특례법")
        data = {
            "totals.csv": [dict(base, metric="questions", total="3")],
            "first.csv": [
                dict(
                    base,
                    major=area,
                    minor="총칙",
                    questions=str(n),
                    authority=law,
                    chapter="제1장",
                    source_url="https://www.law.go.kr/법령/" + law.replace(" ", ""),
                )
                for n, law in enumerate(laws, 1)
            ],
        }
        summary = render(data, subject, "questions", "요약")
        self.assertIn(">소규모주택정비법</a></th><td>3</td>", summary)
        html = render(data, subject, "questions", "상세", True)
        self.assertIn('rowspan="2" class="exam-area"><a ', html)
        for n, law in enumerate(laws, 1):
            self.assertIn(f"{area} › {law} › 총칙", html)
            self.assertIn(f'{law} › 총칙<span class="exam-path"', html)
            self.assertIn(f">{law} › 제1장</a></span></th><td>{n}</td>", html)

    def test_first_shared_area_links(self):
        html = page(1)
        laws = {
            "도시정비법": "도시 및 주거환경정비법",
            "소규모주택정비법": "빈집 및 소규모주택 정비에 관한 특례법",
        }
        expected = "/".join(
            f'<a href="https://www.law.go.kr/법령/{law.replace(" ", "")}" '
            f'aria-label="{name} (현행 {law})">{name}</a>'
            for name, law in laws.items()
        )
        self.assertIn(f'<th scope="row">{expected}</th>', html)
        self.assertIn('<th scope="row">민사특별법</th>', html)
        for name, titles in [
            (expected, laws.values()),
            (
                "민사특별법",
                [
                    "집합건물의 소유 및 관리에 관한 법률",
                    "부동산 실권리자명의 등기에 관한 법률",
                    "가등기담보 등에 관한 법률",
                ],
            ),
        ]:
            header = f'class="exam-area">{name}</th>'
            self.assertIn(header, html)
            block = html.split(header, 1)[1].split("</tbody>", 1)[0]
            for law in titles:
                url = "https://www.law.go.kr/법령/" + law.replace(" ", "")
                self.assertIn(f'<a href="{url}" title="{law}', block)

    def test_second_renewal_law(self):
        html = page(2)
        law = "도시 및 주거환경정비법"
        self.assertIn("/법령/도시및주거환경정비법", html)
        self.assertEqual(
            re.findall(rf">{law}</a></th><td>([0-9]+)</td>", html), ["2", "4", "50"]
        )

    def test_practice_separate_topics(self):
        data = load()
        html = second_details(data, "appraisal_practice", "실무")
        for topic, totals in (
            ("정비사업평가", [4, 4, 60]),
            ("환지와 청산금", [2, 4, 30]),
        ):
            self.assertEqual(
                [
                    int(v)
                    for v in re.findall(
                        rf'<th scope="row">{topic}(?:<span.*?</span>)?</th><td>([0-9]+)</td>',
                        html,
                    )
                ],
                totals,
            )

        item = next(
            row
            for row in data["second_items.csv"]
            if row["subject"] == "appraisal_practice" and row["minor"] == "정비사업평가"
        )
        item["minor"] = "환지와 청산금"
        with self.assertRaisesRegex(ValueError, "문항 불일치"):
            second_details(data, "appraisal_practice", "실무")

    def test_first(self):
        html = page(1)
        self.assertEqual(html.count('class="exam-scroll"'), 10)
        self.assertIn("부동산학원론 주제별 문항 수 (27–37회)", html)
        self.assertIn("재무보고 개념체계", html)
        for area, laws in {
            "민사특별법": (
                "집합건물의 소유 및 관리에 관한 법률",
                "부동산 실권리자명의 등기에 관한 법률",
                "가등기담보 등에 관한 법률",
            ),
            "도시정비법/소규모주택정비법": (
                "도시 및 주거환경정비법",
                "빈집 및 소규모주택 정비에 관한 특례법",
            ),
        }.items():
            for law in laws:
                self.assertIn(f"{area} › {law} › ", html)
                self.assertIn(f'<th scope="row">{law} › ', html)
        self.assertIn("/법령/공간정보의구축및관리등에관한법률", html)
        self.assertEqual(
            html.count("구법"), html.count('<details class="exam-crosswalk"')
        )
        self.assertNotIn("REPORT.txt", html)

    def test_admin_guide(self):
        self.assertNotIn('<details class="exam-guide">', page(1))
        html = page(2)
        self.assertEqual(html.count('<details class="exam-guide">'), 1)
        note = html.split('<details class="exam-guide">')[1].split("</details>")[0]
        for term in (
            "평등",
            "신뢰보호",
            "권한남용금지",
            "법규명령",
            "행정규칙",
            "대집행",
            "비권력적",
            "계획재량",
            "계획보장청구권",
            "하자 치유",
            "/법령/행정기본법",
        ):
            self.assertIn(term, note)
        self.assertNotIn("exam-stats", note)

    def test_buyback_compensation(self):
        rows = [
            r
            for r in load()["second_items.csv"]
            if r["subject"] == "appraisal_practice"
            and r["minor"] == "환매권 상실 손해평가"
        ]
        expected = {}
        for question, points in [("25/02", [5, 5, 15, 5]), ("36/03", [10, 10])]:
            root = "appraisal_practice/" + question
            expected[root] = ""
            for i, score in enumerate(points, 1):
                expected[f"{root}#q{i}"] = str(score)
        self.assertEqual({r["major"] for r in rows}, {"보상평가"})
        self.assertCountEqual([(r["id"], r["points"]) for r in rows], expected.items())

    def test_zero_rows(self):
        def checked_table(title, rounds, groups, totals, *args, **kwargs):
            before = [sum(row.get(r, 0) for row in groups.values()) for r in rounds]
            html = table(title, rounds, groups, totals, *args, **kwargs)
            with self.subTest(title=title):
                rows = re.findall(r"<tr>(.*?)</tr>", html)[1:]  # Skip column headings.
                after = [0] * len(rounds)
                for row in rows[:-1]:
                    cells = re.findall(r"<td[^>]*>(.*?)</td>", row)
                    self.assertEqual(len(cells), len(rounds) + 1)
                    values = [0 if cell == "—" else int(cell) for cell in cells[1:]]
                    self.assertGreater(sum(values), 0, row)
                    self.assertEqual(int(cells[0]), sum(values))
                    after = [a + b for a, b in zip(after, values)]
                self.assertEqual(after, before)
                self.assertEqual(after, [totals[r] for r in rounds])
            return html

        for stage, count in [(1, 10), (2, 18)]:
            with patch(
                "tools.topic_stats.table", side_effect=checked_table
            ) as render_table:
                page(stage)
                self.assertEqual(render_table.call_count, count)

    def test_zero_cells_and_rowspan(self):
        groups = {("A", "empty"): {25: 0}, ("A", "mixed"): {25: 0, 26: 10}}
        html = table(
            "표",
            [25, 26, 27],
            groups,
            {25: 0, 26: 10},
            True,
            subject="appraisal_practice",
        )
        self.assertIn("최대 10, 합계 제외", html)
        self.assertIn('<td style="--share:100.000000%">10</td>', html)
        self.assertNotIn(">empty<", html)
        self.assertIn('rowspan="1" class="exam-area">A', html)
        self.assertIn(
            '>mixed</th><td>10</td><td style="--share:0.000000%">0</td>', html
        )
        self.assertEqual(html.count("<td>—</td>"), 2)

    def test_second(self):
        html = page(2)
        self.assertNotIn(
            "rowspan", html.split("### 세부")[0].split('<details class="exam-guide"')[0]
        )
        self.assertEqual(html.count("<caption>"), 18)
        self.assertIn("감정평가실무 소문항 수 (25–37회)", html)
        self.assertIn("보상법규 소문항 수 (19–37회)", html)
        self.assertEqual(html.count("배점(점) (25–37회)"), 12)
        for law in [
            "행정소송법",
            "행정심판법",
            "공익사업을위한토지등의취득및보상에관한법률",
        ]:
            self.assertIn("/법령/" + law, html)
        for area, total in [("보상평가", 360), ("목적별", 325), ("행정법 일반", 75)]:
            self.assertIn(f">{area}</th><td>{total}</td>", html)
        self.assertIn(">토지보상법</a></th><td>425</td>", html)
        self.assertIn("토지보상법상 이의신청(10점)", html)
        self.assertIn("행정법 일반의 하자 치유(15점)", html)
        self.assertEqual(html.count(">전체</th><td>1300</td>"), 3)
        self.assertEqual(html.count(">합계</th><td>1300</td>"), 3)
        self.assertNotIn(">미배분</th>", html)
        self.assertEqual(html.count('<details class="exam-items">'), 39)
        for term in ("기계기구", "영업권", "행정계획", "행정입법"):
            self.assertRegex(html, f">{term}(?:</th>|<span class=)")
        self.assertNotIn(">미확정</th>", html)
        sample = table(
            "결측",
            [25, 26],
            {("기초",): Counter({25: 1})},
            Counter({25: 1, 26: 0}),
            subject="appraisal_practice",
        )
        self.assertEqual(sample.count("<td>—</td>"), 1)
        self.assertEqual(
            html.count("구법"), html.count('<details class="exam-crosswalk"')
        )

    def test_category_totals_and_public_scope(self):
        data = load()
        actual = Counter()
        for file in ["first.csv", "law.csv", "valuation.csv"]:
            for row in data[file]:
                category = row.get("major_id") or row.get("law") or row["major"]
                for metric in [
                    "questions",
                    "subquestions",
                    "known_points",
                    "unallocated_points",
                ]:
                    if row.get(metric):
                        if int(row["round"]) < 25:
                            self.assertIn(
                                metric,
                                ["questions", "subquestions"]
                                if file == "law.csv"
                                else ["questions"],
                            )
                        actual[row["subject"], category, metric] += int(row[metric])
        expected = {
            (r["subject"], r["category"], r["metric"]): int(r["total"])
            for r in data["categories.csv"]
        }
        self.assertEqual(dict(actual), expected)

    def test_group_allocation_across_rounds(self):
        subject = "appraisal_theory"
        totals, items, groups = {}, [], []
        for r in range(25, 38):
            base = f"{subject}/{r}/01"
            mode = ("topic", "area", "unallocated")[r % 3]
            totals["known_points", r] = 90 if mode == "unallocated" else 100
            totals["unallocated_points", r] = 100 - totals["known_points", r]
            key = dict(subject=subject, round=str(r), unit="subquestions")
            items.append(dict(key, id=base + "#q1", points="90", major="A", minor="a"))
            children = [base + "#q2.1", base + "#q2.2"]
            items.append(dict(key, id=children[0], points="", major="A", minor="a"))
            items.append(
                dict(
                    key,
                    id=children[1],
                    points="",
                    major="B" if mode == "unallocated" else "A",
                    minor="a" if mode == "topic" else "b",
                )
            )
            groups.append(
                dict(
                    subject=subject,
                    round=str(r),
                    group_id=base + "#q2",
                    child_ids="|".join(children),
                    points="10",
                    source_line="12",
                    source=f"second/{base}.tex",
                    allocation=mode,
                    major="" if mode == "unallocated" else "A",
                    minor="a" if mode == "topic" else "",
                )
            )
        data = {"second_items.csv": items, "group_points.csv": groups}
        counts = Counter()
        shared, notes, areas = group_scores(data, subject, totals, counts)
        self.assertEqual(len(shared), 26)
        for r in range(25, 38):
            self.assertEqual(len(notes[r]), 1)
            self.assertEqual(
                counts[("A", "a"), r, "known_points"], 10 if r % 3 == 0 else 0
            )
            self.assertEqual(areas[r], 10 if r % 3 == 1 else 0)
        groups.append(groups[0])
        with self.assertRaisesRegex(ValueError, "공동배점 문항"):
            group_scores(data, subject, totals, Counter())

    def test_shared_practice_points(self):
        data = load()

        def practice33(name):
            return [
                r
                for r in data[name + ".csv"]
                if r["subject"] == "appraisal_practice" and r["round"] == "33"
            ]

        pair = [
            r
            for r in practice33("second_items")
            if r["id"].startswith("appraisal_practice/33/02#q3.")
        ]
        self.assertEqual(len(pair), 2)
        self.assertTrue(all(not r["points"] for r in pair))
        self.assertEqual(
            sum(int(r["points"] or 0) for r in data["second_items.csv"]), 3890
        )
        self.assertEqual(
            sum(int(r["known_points"] or 0) for r in data["second_topics.csv"]), 3900
        )
        self.assertEqual(sum(int(r["points"]) for r in data["group_points.csv"]), 10)
        self.assertEqual(
            next(
                r["known_points"]
                for r in practice33("valuation")
                if r["major"] == "기초"
            ),
            "34",
        )
        topic = next(
            r for r in practice33("second_topics") if r["minor"] == pair[0]["minor"]
        )
        self.assertEqual(topic["known_points"], "20")
        with patch("tools.topic_stats.load", return_value=data):
            html = page(2)
            self.assertIn("second/appraisal_practice/33/02.tex#L24", html)
            self.assertEqual(html.count("공동배점 q3"), 2)
            self.assertEqual(html.count("공동배점 10점"), 1)
            self.assertNotIn("미배분 10점", html)
            group = data["group_points.csv"].pop()
            with self.assertRaisesRegex(ValueError, "공동배점 누락"):
                page(2)
            data["group_points.csv"].append(group)
            topic["known_points"] = "30"
            with self.assertRaisesRegex(ValueError, "문항 불일치"):
                page(2)
            topic["known_points"] = "20"
            pair[0]["points"] = "5"
            with self.assertRaisesRegex(ValueError, "개별 배점 중복"):
                page(2)
            pair[0]["points"] = ""
            pair[0]["minor"] = "원가법·적산법과 감가수정"
            with self.assertRaisesRegex(ValueError, "공동배점 문항"):
                page(2)

    def test_second_bundle(self):
        data = load()
        data.pop("group_points.csv", None)
        # 고정 핀이 바뀌어도 과거 미배분 번들 검증을 유지한다.
        for row in data["totals.csv"]:
            if row["subject"] == "appraisal_practice" and row["round"] == "33":
                if row["metric"] == "known_points":
                    row["total"] = "90"
                elif row["metric"] == "unallocated_points":
                    row["total"] = "10"
        topics = data["second_topics.csv"] = []
        items = data["second_items.csv"] = []
        for subject in SECOND:
            for r in range(19, 38):
                values = {
                    v["metric"]: v["total"]
                    for v in data["totals.csv"]
                    if v["subject"] == subject and int(v["round"]) == r
                }
                key = dict(subject=subject, round=str(r), major="영역", minor="주제")
                topics.append(
                    dict(
                        key,
                        questions=values["questions"],
                        subquestions=values["subquestions"] if r >= 25 else "",
                        known_points=values.get("known_points", ""),
                    )
                )
                if r < 25:
                    continue
                for i in range(1, int(values["questions"]) + 1):
                    items.append(
                        dict(
                            key, unit="questions", id=f"{subject}/{r}/{i:02}", points=""
                        )
                    )
                for i in range(1, int(values["subquestions"]) + 1):
                    items.append(
                        dict(
                            key,
                            unit="subquestions",
                            id=f"{subject}/{r}/01#q{i}",
                            points=values["known_points"] if i == 1 else "",
                        )
                    )
        topics[0]["questions"] = str(int(topics[0]["questions"]) - 1)
        topics.append(dict(topics[0], minor="기타", questions="1"))
        items[0]["detail"] = "세부 <확인>"
        items[1]["detail"] = "주제"
        items[2]["detail"] = ""
        first = page(1)
        with patch("tools.topic_stats.load", return_value=data):
            self.assertEqual(page(1), first)
            html = page(2)
            self.assertEqual(html.count('class="exam-issue"'), 1)
            self.assertIn(
                '주제<div class="exam-issue">세부 쟁점 · 세부 &lt;확인&gt;</div>', html
            )
            self.assertEqual(html.count("<caption>"), 18)
            self.assertEqual(html.count('class="exam-items"'), 39)
            self.assertIn('rowspan="2" class="exam-area">영역', html)
            self.assertIn("보상법규 세부 주제별 소문항 수 (25–37회)", html)
            self.assertIn("미배분 10점", html)
            self.assertIn("/second/appraisal_practice/25/01.tex", html)
            self.assertNotRegex(html, r"/second/[^/]+/(19|2[0-4])/")
            topics[-1]["questions"] = "2"
            with self.assertRaisesRegex(ValueError, "합계"):
                page(2)
            topics.pop()
            topics[0]["questions"] = str(int(topics[0]["questions"]) + 1)
            items[-1]["points"] = "1"
            with self.assertRaisesRegex(ValueError, "문항 불일치"):
                page(2)
            items[0].update(round="24", id="appraisal_practice/24/01")
            with self.assertRaisesRegex(ValueError, "/24/"):
                page(2)
