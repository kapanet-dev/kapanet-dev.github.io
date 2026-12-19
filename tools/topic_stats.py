# SPDX-License-Identifier: AGPL-3.0-only
"""Render kapa_exam publishing/topic-stats artifacts without modifying them."""

import hashlib
import csv
import json
import re
from collections import Counter, defaultdict
from html import escape
from itertools import groupby
from pathlib import Path
from urllib.parse import quote


# Exact titles checked against the National Law Information Center.
LAWS = {
    "행정기본법",
    "행정절차법",
    "국가배상법",
    "행정소송법",
    "행정심판법",
    "부동산 거래신고 등에 관한 법률",
    "빈집 및 소규모주택 정비에 관한 특례법",
    "감정평가 및 감정평가사에 관한 법률",
    "건축법",
    "공간정보의 구축 및 관리 등에 관한 법률",
    "부동산 가격공시에 관한 법률",
    "국토의 계획 및 이용에 관한 법률",
    "부동산등기법",
    "도시 및 주거환경정비법",
    "동산·채권 등의 담보에 관한 법률",
    "국유재산법",
    "공익사업을 위한 토지 등의 취득 및 보상에 관한 법률",
}

ROOT = Path(__file__).with_name("current-export")
GENERATOR = "a333d898d0925c7bc23030f380022c252bdeef9b"
PIN = "5c61d0c6701336b04d570b3dca5e6b6a0d8348c9098a49d78c7cc5056dbe739c"
FIRST = dict(
    accounting="회계학",
    appraisal_law="감정평가관계법규",
    civil_law="민법",
    economics="경제학원론",
    real_estate="부동산학원론",
)
SECOND = dict(
    appraisal_practice="감정평가실무",
    appraisal_theory="감정평가이론",
    compensation_law="감정평가 및 보상법규",
)


def label(name):
    if name == "도시정비법/소규모주택정비법":
        return (
            law_link("도시정비법", "도시 및 주거환경정비법")
            + "/"
            + law_link("소규모주택정비법", "빈집 및 소규모주택 정비에 관한 특례법")
        )
    law = {
        "민법총칙": "민법",
        "물권법": "민법",
        "토지보상법": "공익사업을 위한 토지 등의 취득 및 보상에 관한 법률",
        "행정구제법(행정소송법)": "행정소송법",
        "행정구제법(행정심판법)": "행정심판법",
    }.get(name, name)
    if law != "민법" and law not in LAWS:
        return escape(name)
    return law_link(name, law)


def law_link(name, law):
    url = "https://www.law.go.kr/" + quote("법령/" + law.replace(" ", ""))
    return (
        f'<a href="{url}" aria-label="{escape(name)} (현행 {law})">{escape(name)}</a>'
    )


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
        "<summary>구법과 현행법 대응 보기</summary>"
        "<p>출제 당시 쟁점을 현행 학습 주제별로 집계한 예입니다. 조문 승계 여부나 현행 정답을 판단하지 않습니다.</p>"
        "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul></details>\n\n"
    )


def topic_guide(records):
    groups = defaultdict(list)
    for item in records:
        groups[item["law"], item["category"]].append(item["topic"])
    rows = [
        (area, category, ", ".join(topics))
        for (area, category), topics in groups.items()
    ]
    out = [
        '<details class="exam-guide"><summary>행정법 영역과 주제 분류 기준</summary>',
        "<p>문항마다 중심 쟁점을 한 번만 집계합니다. 관련 원칙은 별도로 더하지 않습니다. "
        "아래 표는 분류 기준이며 출제 횟수를 나타내지 않습니다.</p>",
        '<div class="exam-scroll" tabindex="0" role="region" aria-label="행정법 분류 기준">',
        '<table class="exam-guide-table"><thead><tr><th scope="col">영역</th>'
        '<th scope="col">주제</th><th scope="col">세부 쟁점</th></tr></thead>',
    ]
    for area, group in groupby(rows, key=lambda row: row[0]):
        block = list(group)
        out.append("<tbody>")
        for index, (_, topic, issue) in enumerate(block):
            out.append("<tr>")
            if index == 0:
                out.append(
                    f'<th scope="rowgroup" rowspan="{len(block)}">{label(area)}</th>'
                )
            out.append(
                f'<th scope="row">{escape(topic)}</th><td>{escape(issue)}</td></tr>'
            )
        out.append("</tbody>")
    out.append("</table></div></details>\n\n")
    return "".join(out)


def verified(name, digest):
    data = (ROOT / name).read_bytes()
    if b"\r" in data or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(name)
    return data.decode("utf8")


def read_manifest():
    return json.loads(verified("manifest.json", PIN))


def load(manifest=None):
    if manifest is None:
        manifest = read_manifest()
    if manifest["schema"] not in (3, 4) or (
        "group_points.csv" in manifest["sha256"]
    ) != (manifest["schema"] == 4):
        raise ValueError("공동배점 명세 불일치")
    return {
        name: list(csv.DictReader(verified(name, digest).splitlines()[1:]))
        for name, digest in manifest["sha256"].items()
    }


def round_header(subject, year):
    stage = "first" if subject in FIRST else "second"
    name = (FIRST if stage == "first" else SECOND)[subject]
    url = f"https://github.com/kapanet-dev/kapa_exam/tree/main/{stage}/{subject}/{year}"
    hint = f"{name} {year}회 원문 폴더 (GitHub)"
    return f'<a class="exam-round" href="{url}" aria-label="{hint}" title="{hint}">{year}회</a>'


TOC_URL = re.compile(
    r"https://www\.(?:law\.go\.kr/법령/[가-힣ㆍ·]+"
    r"|law\.go\.kr/LSW/admRulInfoP\.do\?admRulSeq=[0-9]+&chrClsCd=[0-9]+"
    r"|kasb\.or\.kr/front/board/ingAccountingList\.do)"
)


def topic_key(row):
    area, topic = row["major"], row["minor"]
    if row["subject"] == "appraisal_law" or (
        row["subject"] == "civil_law" and area == "민사특별법"
    ):
        law = row.get("authority", "").strip().replace("ㆍ", "·")
        if law and law != area.replace("ㆍ", "·") and not topic.startswith(law):
            topic = f"{law} › {topic}"
    return area, topic


def toc_paths(rows, subject):
    paths = {}
    for row in rows:
        if row["subject"] != subject:
            continue
        key = topic_key(row)
        levels = [
            row.get(field, "").strip()
            for field in ("authority", "part", "chapter", "section")
        ]
        url = row.get("source_url", "")
        path = None
        if levels[0] and TOC_URL.fullmatch(url):
            if levels[0] == "K-IFRS" and levels[2].isdigit():
                levels[2] = f"제{levels[2]}호"
            path = tuple(filter(None, levels)), url
        # One display row spans rounds. Leave conflicting classifications blank.
        if paths.setdefault(key, path) != path:
            paths[key] = None
    return {key: path for key, path in paths.items() if path}


def toc_link(path, compact=False):
    levels, url = path
    text = escape(" › ".join(levels))
    content = '<span aria-hidden="true">↗</span>' if compact else text
    return f'<a href="{escape(url)}" title="{text}" aria-label="{text}">{content}</a>'


def toc_guide(paths):
    if not paths:
        return ""
    grouped = defaultdict(list)
    for (area, topic), path in paths.items():
        grouped[path].append(f"{escape(area)} › {escape(topic)}")
    out = [
        '<details class="exam-toc" data-search-exclude><summary>목차별 분류표</summary>',
        '<table class="exam-guide-table"><thead><tr><th scope="col">공식 목차</th>'
        '<th scope="col">영역 › 주제</th></tr></thead><tbody>',
    ]
    for path, topics in sorted(grouped.items()):
        out.append(
            f'<tr><th scope="row">{toc_link(path)}</th><td>{"<br>".join(topics)}</td></tr>'
        )
    return "".join(out) + "</tbody></table></details>\n\n"


def table(title, rounds, groups, totals, topics=False, *, subject, paths=None):
    headers = (
        (["영역", "주제"] if topics else ["영역"])
        + ["합계"]
        + [round_header(subject, r) for r in rounds]
    )
    rows = [(key, row) for key, row in groups.items() if any(row.values())]
    peak = max((max(row.values()) for _, row in rows), default=1)
    out = [
        f'<div class="exam-scroll" role="region" tabindex="0" aria-label="{title}">',
        f'<table class="exam-stats"><caption>{title} · 값이 클수록 배경색이 진해집니다 (최대 {peak}, 합계 제외)</caption><thead><tr>',
    ]
    out.extend(f'<th scope="col">{h}</th>' for h in headers)
    out.append("</tr></thead>")
    rows.append((("전체", "합계") if topics else ("전체",), totals))
    for area, run in groupby(rows, key=lambda item: item[0][0] if topics else None):
        previous = None
        block = list(run)
        out.append("<tbody>")
        for index, (keys, row) in enumerate(block):
            out.append("<tr>")
            if topics and index == 0:
                out.append(
                    f'<th scope="rowgroup" rowspan="{len(block)}" class="exam-area">{label(area)}</th>'
                )
            path = paths.get(keys) if topics and paths and row is not totals else None
            note = ""
            if path:
                style = "exam-path-short" if path == previous else "exam-path"
                note = f'<span class="{style}" data-search-exclude>{toc_link(path, path == previous)}</span>'
            previous = path
            out.append(
                f'<th scope="row">{label(keys[-1])}{note}</th><td>{sum(row.values())}</td>'
            )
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
        key = (area,)
        if topics:
            key = topic_key(row) if first else (area, row["minor"])
        for field in metrics:
            if row[field]:
                groups[key][int(row["round"])] += int(row[field])
    rounds = sorted(totals)
    if any(sum(row[r] for row in groups.values()) != totals[r] for r in rounds):
        raise ValueError(title)
    paths = toc_paths(data[source], subject) if topics else {}
    return toc_guide(paths) + table(
        f"{title} ({rounds[0]}–{rounds[-1]}회)",
        rounds,
        groups,
        totals,
        topics,
        subject=subject,
        paths=paths,
    )


def group_scores(data, subject, totals, counts):
    shared, notes, area_only = {}, defaultdict(list), Counter()
    if "group_points.csv" not in data:  # Schema 3 predates printed group evidence.
        return shared, notes, area_only
    leaves = {
        row["id"]: row
        for row in data["second_items.csv"]
        if row["subject"] == subject and row["unit"] == "subquestions"
    }
    missing = {key for key, row in leaves.items() if not row["points"]}
    groups = set()
    pending, credited = Counter(), Counter()
    for row in data["group_points.csv"]:
        if row["subject"] not in SECOND:
            raise ValueError("공동배점 과목")
        if row["subject"] != subject:
            continue
        gid = row["group_id"]
        base, _, part = gid.partition("#")
        r, score, line = int(row["round"]), int(row["points"]), int(row["source_line"])
        children = row["child_ids"].split("|")
        if (
            gid in groups
            or not 25 <= r <= 37
            or score <= 0
            or line <= 0
            or not re.fullmatch(r"q\d+(?:\.\d+)*", part)
            or not re.fullmatch(f"{subject}/{r}/[0-9]+", base)
            or row["source"] != f"second/{base}.tex"
            or len(children) < 2
            or len(set(children)) != len(children)
            or any(c not in missing or not c.startswith(gid + ".") for c in children)
            or set(children) != {c for c in leaves if c.startswith(gid + ".")}
        ):
            raise ValueError(("공동배점 문항 또는 개별 배점 중복", gid))
        groups.add(gid)
        missing.difference_update(children)
        keys = {(leaves[c]["major"], leaves[c]["minor"]) for c in children}
        majors = {key[0] for key in keys}
        major = next(iter(majors)) if len(majors) == 1 else ""
        minor = next(iter(keys))[1] if len(keys) == 1 else ""
        mode = "topic" if minor else "area" if major else "unallocated"
        if (mode, major, minor) != (row["allocation"], row["major"], row["minor"]):
            raise ValueError(("공동배점 문항 주제 불일치", gid))
        if mode == "unallocated":
            pending[r] += score
        else:
            credited[r] += score
            if mode == "area":
                area_only[r] += score
        if mode == "topic":
            counts[(major, minor), r, "known_points"] += score
        for child in children:
            shared[child] = gid
        label = {
            "topic": "공통 주제",
            "area": "공통 영역에만",
            "unallocated": "미배분",
        }[mode]
        url = f"https://github.com/kapanet-dev/kapa_exam/blob/{GENERATOR}/{row['source']}#L{line}"
        notes[r].append(
            f'<p><a href="{url}">{int(base.split("/")[-1])}번 물음 {part[1:]}</a>'
            f" 공동배점 {score}점 · {label}</p>"
        )
    if missing:
        raise ValueError(("공동배점 누락", sorted(missing)))
    for row in leaves.values():
        credited[int(row["round"])] += int(row["points"] or 0)
    for r in range(25, 38):
        if (
            credited[r] + pending[r] != 100
            or credited[r] != totals["known_points", r]
            or pending[r] != totals.get(("unallocated_points", r), 0)
        ):
            raise ValueError(("공동배점 회차 합계", subject, r))
    return shared, notes, area_only


def second_details(data, subject, name):
    metrics = {
        "questions": "대문항 수",
        "subquestions": "소문항 수",
        "known_points": "확인 배점(점)",
    }
    totals = {
        (r["metric"], int(r["round"])): int(r["total"])
        for r in data["totals.csv"]
        if r["subject"] == subject
    }
    topics = defaultdict(dict)
    for row in data["second_topics.csv"]:
        if row["subject"] != subject:
            continue
        r = int(row["round"])
        key = row["major"], row["minor"]
        if not 19 <= r <= 37 or r in topics[key]:
            raise ValueError((subject, key, r))
        topics[key][r] = row

    items = defaultdict(list)
    counts = Counter()
    shared, notes, area_only = group_scores(data, subject, totals, counts)
    seen = set()
    for row in data["second_items.csv"]:
        if row["subject"] != subject:
            continue
        r, unit = int(row["round"]), row["unit"]
        base, _, part = row["id"].partition("#")
        number = base.split("/")[-1]
        if (
            not 25 <= r <= 37
            or not number.isdecimal()
            or base != f"{subject}/{r}/{number}"
            or unit != ("subquestions" if part else "questions")
            or (unit == "questions" and row["points"])
            or row["id"] in seen
        ):
            raise ValueError(row["id"])
        seen.add(row["id"])
        key = row["major"], row["minor"]
        if key not in topics:
            raise ValueError(key)
        counts[key, r, unit] += 1
        points = ""
        if part:
            counts[key, r, "known_points"] += int(row["points"] or 0)
            points = f" · {int(row['points'])}점" if row["points"] else " · 배점 미확인"
            if row["id"] in shared:
                group_id = shared[row["id"]]
                points = f" · 공동배점 {escape(group_id.split('#')[1])}"
        kind = "물음 " + escape(part.removeprefix("q")) if part else "대문항"
        url = f"https://github.com/kapanet-dev/kapa_exam/blob/main/second/{base}.tex"
        detail = row.get("detail", "").strip()
        issue = (
            f'<div class="exam-issue">세부 쟁점 · {escape(detail)}</div>'
            if detail and detail != key[1].strip()
            else ""
        )
        items[r].append(
            (
                int(number),
                bool(part),
                f'<li><a href="{url}">{int(number)}번 {kind} 원문</a>{points}'
                f" · {escape(key[0])} › {escape(key[1])}{issue}</li>",
            )
        )

    out = [
        "### 세부 주제별 회차 통계\n\n대문항은 19회부터, 소문항과 확인 배점은 25회부터 표시합니다.\n\n"
    ]
    paths = toc_paths(data["second_topics.csv"], subject)
    out.append(toc_guide(paths))
    for metric, title in metrics.items():
        rounds = range(19 if metric == "questions" else 25, 38)
        groups = {}
        for key in sorted(topics, key=lambda pair: pair[0]):
            values = Counter()
            for r in rounds:
                value = topics[key].get(r, {}).get(metric, "0")
                if value:
                    values[r] = int(value)
                if r >= 25 and values[r] != counts[key, r, metric]:
                    raise ValueError((subject, key, r, metric, "문항 불일치"))
            groups[key] = values
        expected = {r: totals[metric, r] for r in rounds}
        if metric == "known_points":
            for r in rounds:
                expected[r] -= area_only[r]
        for r in rounds:
            if sum(row[r] for row in groups.values()) != expected[r]:
                raise ValueError((subject, r, metric, "합계 불일치"))
        out.append(
            table(
                f"{name} 세부 주제별 {title} ({rounds.start}–37회)",
                rounds,
                groups,
                expected,
                topics=True,
                subject=subject,
                paths=paths,
            )
        )

    out.append(
        "### 문항별 분류 보기\n\n원문 링크는 해당 대문항 파일을 엽니다. 개별 배점과 공동배점을 구분합니다.\n\n"
    )
    for r in range(25, 38):
        extra = totals.get(("unallocated_points", r), 0)
        note = (
            f"<p>미배분 {extra}점은 세부 주제별 확인 배점에서 제외했습니다.</p>"
            if extra
            else ""
        )
        note += "".join(notes[r])
        out.append(
            f'<details class="exam-items"><summary>{name} {r}회</summary>{note}<ul>'
        )
        out.extend(line for _, _, line in sorted(items[r], key=lambda item: item[:2]))
        out.append("</ul></details>\n\n")
    return "".join(out)


def on_page_markdown(markdown, page, **kwargs):
    uri = page.file.src_uri
    if uri not in {"topic-stats/1.md", "topic-stats/2.md"}:
        return markdown
    stage = Path(uri).stem
    first = stage == "1"
    manifest = read_manifest()
    data = load(manifest)
    source = manifest["source_commit"]
    result = [
        f"# {stage}차 시험 과목별 주제 통계\n\n",
        "과거 출제 빈도는 미래 출제를 예측하지 않습니다. 주제는 비공식 편집 분류입니다.\n\n",
        "현행 분류로 집계했습니다. 법령 링크는 현행 조문을 엽니다. "
        "표의 회차를 누르면 해당 과목의 GitHub 원문 폴더가 열립니다. 표는 좌우로 스크롤할 수 있습니다. 모든 회차의 값이 0이거나 없는 항목은 생략합니다. —는 집계값이 없는 칸입니다.\n\n",
    ]
    if first:
        result.append(
            "부동산학원론은 27–37회, 나머지는 19–37회입니다. 영역과 주제는 같은 문항을 두 수준으로 보여줍니다.\n\n"
        )
    else:
        result.append(
            "19–24회는 집계만 제공합니다. 대문항과 법규 소문항은 19회부터, 실무·이론 소문항과 전 과목 배점은 25회부터입니다. "
            "대분류 배점에는 미배분 점수도 포함합니다. 세부 주제별 소문항과 확인 배점은 법규도 25회부터이며 해당 주제에 귀속된 점수만 표시합니다.\n\n"
        )
    result.append(
        f"[생성기 {GENERATOR[:7]}](https://github.com/kapanet-dev/kapa_exam/commit/{GENERATOR}) "
        f"· [입력 커밋 {source[:7]}](https://github.com/kapanet-dev/kapa_exam/commit/{source}) · 통계 AGPL-3.0-only · 원자료 이용조건 별도 적용\n\n"
    )
    for subject, name in (FIRST if first else SECOND).items():
        result.append(f"## {name}\n\n")
        metrics = (
            [("questions", "영역별 문항 수")]
            if first
            else [
                ("questions", "대문항 수"),
                ("subquestions", "소문항 수"),
                ("known_points", "배점(점)"),
            ]
        )
        result.append(
            f'<details class="exam-overview"><summary>{name} 영역별 합계 보기</summary>'
        )
        for metric, title in metrics:
            result.append(render(data, subject, metric, name + " " + title).strip())
        result.append("</details>\n\n")
        if first:
            result.append(
                render(data, subject, "questions", name + " 주제별 문항 수", True)
            )
        result.append(crosswalk(subject))
        if subject == "compensation_law":
            result.append(topic_guide(data["admin_topics.csv"]))
        if not first:
            result.append(second_details(data, subject, name))
    return "".join(result)
