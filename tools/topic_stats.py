# SPDX-License-Identifier: AGPL-3.0-only
"""Render kapa_exam publishing/topic-stats artifacts without modifying them."""
import hashlib
import csv
import json
from collections import Counter, defaultdict
from html import escape
from itertools import groupby
from pathlib import Path
from urllib.parse import quote


# Exact titles checked against the National Law Information Center.
LAWS = {
    "행정기본법", "행정절차법", "국가배상법", "행정소송법", "행정심판법",
    "부동산 거래신고 등에 관한 법률", "빈집 및 소규모주택 정비에 관한 특례법",
    "감정평가 및 감정평가사에 관한 법률", "건축법", "공간정보의 구축 및 관리 등에 관한 법률",
    "부동산 가격공시에 관한 법률", "국토의 계획 및 이용에 관한 법률", "부동산등기법",
    "도시 및 주거환경정비법", "동산·채권 등의 담보에 관한 법률", "국유재산법",
    "공익사업을 위한 토지 등의 취득 및 보상에 관한 법률",
}

ROOT = Path(__file__).with_name("current-export")
PIN = "d32ccd7c5bed1cff86e3b98d906e6ce57b6b312a4951c3ed7f83de8cf9b5ba0a"
FIRST = dict(accounting="회계학", appraisal_law="감정평가관계법규", civil_law="민법",
             economics="경제학원론", real_estate="부동산학원론")
SECOND = dict(appraisal_practice="감정평가실무", appraisal_theory="감정평가이론",
              compensation_law="감정평가 및 보상법규")


def label(name):
    law = {"민법총칙": "민법", "물권법": "민법",
           "토지보상법": "공익사업을 위한 토지 등의 취득 및 보상에 관한 법률",
           "행정구제법(행정소송법)": "행정소송법",
           "행정구제법(행정심판법)": "행정심판법"}.get(name, name)
    if law != "민법" and law not in LAWS:
        return escape(name)
    url = "https://www.law.go.kr/" + quote("법령/" + law.replace(" ", ""))
    return f'<a href="{url}" aria-label="{escape(name)} (현행 {law})">{escape(name)}</a>'


def crosswalk(subject):
    if subject not in ("appraisal_law", "compensation_law"):
        return ""
    prices = label("부동산 가격공시에 관한 법률")
    appraisal = label("감정평가 및 감정평가사에 관한 법률")
    if subject == "appraisal_law":
        items = [
            f"구 부동산 가격공시 및 감정평가에 관한 법률 70문항 중 개별지가 공시기한(19회 17번) 등 39문항은 {prices}, "
            f"입목의 평가대상 여부(26회 21번) 등 30문항은 {appraisal}에 집계했습니다.",
            f"나머지 1문항(22회 19번)은 복수 감정결과의 증명력이 쟁점이어서 {label('토지보상법')}의 보상금 증감소송으로 셌습니다.",
            f"구 지적법·측량수로지적법 계열 32문항(19회 35번 벌칙 등)은 {label('공간정보의 구축 및 관리 등에 관한 법률')}, "
            f"구 국토계획법상 토지거래허가·선매 등 20문항(25회 13번 선매 등)은 {label('부동산 거래신고 등에 관한 법률')}에 포함했습니다.",
            f"미관지구와 입지규제최소구역은 {label('국토의 계획 및 이용에 관한 법률')}의 용도지구·구역으로, "
            f"가로주택정비사업(28회 40번·29회 38번)은 {label('빈집 및 소규모주택 정비에 관한 특례법')}으로 분류했습니다.",
        ]
    else:
        items = [
            f"구 부동산 가격공시 및 감정평가에 관한 법률을 인용한 대문항 중 25회 2번(표준지공시지가 불복)은 {prices}, "
            f"27회 4번(감정평가업자 업무정지)은 {appraisal}에 각각 한 번씩 셌습니다.",
            f"소문항에서 별도로 묻는 일반 행정소송과 심판은 각각 {label('행정소송법')}과 {label('행정심판법')}으로, "
            f"보상금 증감소송은 {label('토지보상법')}으로 분류했습니다.",
            "27회 2번 첫 물음은 토지보상법상 이의신청(10점)으로 집계했습니다. "
            "30회 1번 물음 3은 행정법 일반의 하자 치유(15점)로 집계했습니다.",
        ]
    return (
        '<details class="exam-crosswalk" data-search-exclude>'
        '<summary>구법과 현행법 대응 보기</summary>'
        '<p>출제 당시 쟁점을 현행 학습 주제별로 집계한 예입니다. 조문 승계 여부나 현행 정답을 판단하지 않습니다.</p>'
        '<ul>' + "".join(f"<li>{item}</li>" for item in items) + '</ul></details>\n\n'
    )


def topic_guide(records):
    groups = defaultdict(list)
    for item in records:
        groups[item["law"], item["category"]].append(item["topic"])
    rows = [(area, category, ", ".join(topics)) for (area, category), topics in groups.items()]
    out = ['<details class="exam-guide"><summary>행정법 영역과 주제 분류 기준</summary>',
           '<p>문항마다 중심 쟁점을 한 번만 집계합니다. 관련 원칙은 별도로 더하지 않습니다. '
           '아래 표는 분류 기준이며 출제 횟수를 나타내지 않습니다.</p>',
           '<div class="exam-scroll" tabindex="0" role="region" aria-label="행정법 분류 기준">',
           '<table class="exam-guide-table"><thead><tr><th scope="col">영역</th>'
           '<th scope="col">주제</th><th scope="col">세부 쟁점</th></tr></thead>']
    for area, group in groupby(rows, key=lambda row: row[0]):
        block = list(group)
        out.append("<tbody>")
        for index, (_, topic, issue) in enumerate(block):
            out.append("<tr>")
            if index == 0:
                out.append(f'<th scope="rowgroup" rowspan="{len(block)}">{label(area)}</th>')
            out.append(f'<th scope="row">{escape(topic)}</th><td>{escape(issue)}</td></tr>')
        out.append("</tbody>")
    out.append('</table></div></details>\n\n')
    return "".join(out)


def verified(name, digest):
    data = (ROOT / name).read_bytes()
    if b"\r" in data or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(name)
    return data.decode("utf8")


def load():
    manifest = json.loads(verified("manifest.json", PIN))
    return {name: list(csv.DictReader(verified(name, digest).splitlines()[1:]))
            for name, digest in manifest["sha256"].items()}


def table(title, rounds, groups, totals, topics=False):
    headers = (["영역", "주제"] if topics else ["영역"]) + ["합계"] + [f"{r}회" for r in rounds]
    peak = max(max(row.values()) for row in groups.values()) or 1
    out = [f'<div class="exam-scroll" role="region" tabindex="0" aria-label="{title}">',
           f'<table class="exam-stats"><caption>{title} · 회차별 막대 최댓값 {peak}</caption><thead><tr>']
    out.extend(f'<th scope="col">{h}</th>' for h in headers)
    out.append("</tr></thead>")
    rows = [*groups.items(), (("전체", "합계") if topics else ("전체",), totals)]
    for area, run in groupby(rows, key=lambda item: item[0][0] if topics else None):
        block = list(run)
        out.append("<tbody>")
        for index, (keys, row) in enumerate(block):
            out.append("<tr>")
            if topics and index == 0:
                out.append(f'<th scope="rowgroup" rowspan="{len(block)}" class="exam-area">{label(area)}</th>')
            out.append(f'<th scope="row">{label(keys[-1])}</th><td>{sum(row.values())}</td>')
            for r in rounds:
                if r not in row:
                    out.append("<td>—</td>")
                else:
                    width = 0 if row is totals else row[r] * 100 / peak
                    out.append(f'<td style="--share:{width:.6f}%">{row[r]}</td>')
            out.append("</tr>")
        out.append("</tbody>")
    return "".join(out) + "</table></div>\n\n"


def render(data, subject, metric, title, topics=False):
    first = subject in FIRST
    law = subject == "compensation_law"
    source = "first.csv" if first else "law.csv" if law else "valuation.csv"
    metrics = [metric] if metric != "known_points" else [metric, "unallocated_points"]
    totals = Counter()
    for row in data["totals.csv"]:
        if row["subject"] == subject and row["metric"] in metrics:
            totals[int(row["round"])] += int(row["total"])
    groups = defaultdict(Counter)
    for row in data[source]:
        if row["subject"] != subject:
            continue
        area = row["law" if law else "major"]
        if area in ("미배분", "혼합미배분") and metric != "known_points":
            continue
        key = (area, row["minor"]) if topics else (area,)
        for field in metrics:
            if row[field]:
                groups[key][int(row["round"])] += int(row[field])
    rounds = sorted(totals)
    if any(sum(row[r] for row in groups.values()) != totals[r] for r in rounds):
        raise ValueError(title)
    return table(f"{title} ({rounds[0]}–{rounds[-1]}회)", rounds, groups, totals, topics)


def on_page_markdown(markdown, page, **kwargs):
    uri = page.file.src_uri
    if uri not in {"topic-stats/1.md", "topic-stats/2.md"}:
        return markdown
    stage = Path(uri).stem
    first = stage == "1"
    data = load()
    result = [f"# {stage}차 시험 과목별 주제 통계\n\n",
              "과거 출제 빈도는 미래 출제를 예측하지 않습니다. 주제는 비공식 편집 분류입니다.\n\n",
              "현행 분류로 집계했습니다. 법령 링크는 현행 조문을 엽니다. "
              "표를 좌우로 스크롤해 회차별 수치를 확인하세요. —는 집계값이 없는 칸입니다.\n\n"]
    if first:
        result.append("부동산학원론은 27–37회, 나머지는 19–37회입니다. 영역과 주제는 같은 문항을 두 수준으로 보여줍니다.\n\n")
    else:
        result.append("19–24회는 집계만 제공합니다. 대문항과 법규 소문항은 19회부터, 실무·이론 소문항과 전 과목 배점은 25회부터입니다. "
                      "배점 합계에는 미배분 점수가 포함됩니다. 상세 주제는 공개 집계에서 확인되는 범위만 표시합니다.\n\n")
    result.append("[kapa_exam 1387e7b](https://github.com/kapanet-dev/kapa_exam/tree/1387e7b1bebb5fc62ae6b214fa8fc27ff78aa0b3/publishing/topic-stats/current-export) "
                  "· 입력 커밋 005fa34 · 통계 AGPL-3.0-only · 원자료 이용조건 별도 적용\n\n")
    for subject, name in (FIRST if first else SECOND).items():
        result.append(f"## {name}\n\n")
        if first:
            result.append(render(data, subject, "questions", name + " 영역별 문항 수"))
            result.append(render(data, subject, "questions", name + " 주제별 문항 수", True))
        else:
            for metric, title in [("questions", "대문항 수"), ("subquestions", "소문항 수"),
                                  ("known_points", "배점(점)")]:
                result.append(render(data, subject, metric, name + " " + title))
        result.append(crosswalk(subject))
        if subject == "compensation_law":
            result.append(topic_guide(data["admin_topics.csv"]))
    return "".join(result)
