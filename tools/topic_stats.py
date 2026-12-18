# SPDX-License-Identifier: AGPL-3.0-only
"""Render kapa_exam publishing/topic-stats artifacts without modifying them."""
import hashlib
import re
from html import escape
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

# Exact titles checked against the National Law Information Center.
LAWS = {
    "감정평가 및 감정평가사에 관한 법률", "건축법", "공간정보의 구축 및 관리 등에 관한 법률",
    "부동산 가격공시에 관한 법률", "국토의 계획 및 이용에 관한 법률", "부동산등기법",
    "도시 및 주거환경정비법", "동산·채권 등의 담보에 관한 법률", "국유재산법",
    "공익사업을 위한 토지 등의 취득 및 보상에 관한 법률",
}
IMAGE = re.compile(r"^!\[[^\]]*\]\(([12]-[\w-]+)-(areas|heatmap)\.svg\)(?:\{.*\})? *$", re.M)
TABLE = re.compile(r"^\| 영역 \| 전체 평균 비중 \| 최근 5회 평균 비중 \|\n(?:\|[^\n]+\|(?:\n|$))+", re.M)


def label(name):
    law = "민법" if name in ("민법총칙", "물권법") else name
    if law != "민법" and law not in LAWS:
        return escape(name)
    url = "https://www.law.go.kr/" + quote("법령/" + law.replace(" ", ""))
    return f'<a href="{url}" aria-label="{escape(name)} (현행 {law})">{escape(name)}</a>'


def rows(block):
    return [[cell.strip() for cell in line.strip("|").split("|")]
            for line in block.strip().splitlines() if line.startswith("|")]


def table(title, headers, data, *, topics=False):
    limit = max(int(v) for row in data for v in row[2:]) if topics else 100
    scale = f"최댓값 {limit}문항" if topics else "100%"
    caption = escape(f"{title} · 막대 기준 {scale}")
    out = [f'<div class="exam-scroll" role="region" tabindex="0" aria-label="{caption}">',
           f'<table class="exam-stats"><caption>{caption}</caption><thead><tr>']
    out.extend(f'<th scope="col">{escape(h)}</th>' for h in headers)
    out.append("</tr></thead><tbody>")
    previous = None
    for row in data:
        name, *values = row[1:] if topics else row
        if len(row) != len(headers):
            raise ValueError(f"회차 누락: {name}")
        heading = escape(name) if topics else label(name)
        if topics and previous is not None and previous != row[0]:
            out.append("</tbody><tbody>")
        out.append("<tr>")
        if topics:
            previous = row[0]
            out.append(f'<th scope="row" class="exam-area">{label(previous)}</th>')
        out.append(f'<th scope="row">{heading}</th>')
        for value in values:
            width = float(value.removesuffix("%")) * 100 / (limit or 1)
            out.append(f'<td style="--share:{width:.6f}%">{escape(value)}</td>')
        out.append("</tr>")
    return "".join(out) + "</tbody></table></div>\n\n"


def chart(root, report, key, kind):
    before, section = report.split(f"(`{key.split('-', 1)[1]}`)", 1)
    subject = before.splitlines()[-1].split(" (")[0].strip("# ")
    block = section.split("#### 영역별 회차 문항 수", 1)[1].strip().split("\n\n", 1)[0]
    headers, _, *areas = rows(block)
    rounds = headers[1:]
    if kind == "areas":
        totals = [sum(map(int, col)) for col in zip(*(r[1:] for r in areas), strict=True)]
        shares = [[name, *(f"{100 * int(n) / total:.1f}%" for n, total in zip(nums, totals))]
                  for name, *nums in areas]
        return table(subject + " 영역별 회차 비중", headers, shares)

    # Read explicit counts only. Keep repeated topic names in source order.
    svg = ET.parse(root / f"{key}-heatmap.svg")
    data = []
    for i, node in enumerate(svg.findall(".//{*}rect/{*}title")):
        name, exam, count = re.fullmatch(r"(.+) (\d+회): (\d+)문항", node.text).groups()
        col = i % len(rounds)
        if not col:
            data.append([name])
        if exam != rounds[col] or name != data[-1][0]:
            raise ValueError(f"회차 불일치: {key} {name}")
        data[-1].append(count)
    # The v2 exporter uses the same ranked list for both artifacts.
    # A title alone may identify several topics.
    block = section.split("#### 상위 말단 주제", 1)[1].strip().split("\n\n", 1)[0]
    groups = {area[0]: [] for area in areas}
    for (area, name, total, *_), row in zip(rows(block)[2:], data, strict=True):
        if name != row[0] or int(total) != sum(map(int, row[1:])):
            raise ValueError(f"세부 주제 불일치: {key} {name}")
        groups[area].append([area, *row])
    grouped = [row for group in groups.values() for row in group]
    return table(subject + " 상위 세부 주제별 문항 수", ["영역", "주제", *rounds],
                 grouped, topics=True)


# Bind editorial counts to the reviewed HF report. New exports retain their
# own text and tables until the correspondence has been checked again.
REPORT_SHA = "30d23efb4a9b67b6da82d778422f3a1bd6bd90f211275e0b47db54c4b1581dfd"
EXAM = "https://github.com/kapanet-dev/kapa_exam/blob/00d1bd943a6c19813acd81c589aea06a8e0be8ea"


def correspondence(markdown, stage, report):
    subject = "감정평가관계법규" if stage == "1" else "감정평가 및 보상법규"
    heading = f"## {subject}\n"
    before, found, rest = markdown.partition(heading)
    if not found:
        return markdown
    if "### 영역별 평균 비중" in rest and rest.startswith("\n### 현행 법령 계열로 다시 집계하면\n"):
        rest = rest[rest.index("### 영역별 평균 비중"):]
    if hashlib.sha256(report.encode()).hexdigest() != REPORT_SHA:
        return before + found + "\n현행 분류 대응은 새 판본 확인 전입니다.\n" + rest
    note = Path(__file__).with_name(f"law-{stage}.md").read_text(encoding="utf8")
    note = note.replace("EXAM/", EXAM + "/publishing/").replace("BASE/", EXAM + "/")
    return before + found + "\n" + note + "\n\n" + rest


def on_page_markdown(markdown, page, **kwargs):
    if page.file.src_uri not in {"topic-stats/1.md", "topic-stats/2.md"}:
        return markdown
    root = Path(page.file.abs_src_path).parent
    report = (root / "REPORT.txt").read_text(encoding="utf-8")
    def average(match):
        headers, _, *data = rows(match.group())
        return table("영역별 평균 비중", headers, data)

    markdown = correspondence(markdown, Path(page.file.src_uri).stem, report)
    markdown = markdown.replace("\n## ", "\n법령 링크는 현행 법령을 엽니다. 출제 당시 조문과 다를 수 있습니다. 넓은 표는 좌우로 스크롤하세요.\n\n## ", 1)
    return IMAGE.sub(lambda m: chart(root, report, *m.groups()), TABLE.sub(average, markdown))
