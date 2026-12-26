# SPDX-License-Identifier: AGPL-3.0-only
from html import escape
import re
from xml.etree import ElementTree

PAGES = {
    "topic-stats/1/": (
        "감정평가사 1차 시험 과목별 출제 통계",
        "민법, 경제학원론, 부동산학원론, 감정평가관계법규, 회계학의 회차별 출제 빈도를 영역과 주제별로 살펴봅니다.",
    ),
    "topic-stats/2/": (
        "감정평가사 2차 시험 과목별 출제 통계",
        "감정평가실무, 감정평가이론, 감정평가 및 보상법규의 출제 주제를 소문항과 회차별로 비교합니다.",
    ),
    "skills/guide/": (
        "감정평가 실무자를 위한 스킬 사용법",
        "평가 목적과 대상 물건에 따라 첫 스킬을 선택하고 근거 조문과 실무기준 원문을 확인하는 순서를 안내합니다.",
    ),
    "skills/references/": (
        "감정평가 관련 법령과 실무기준 색인",
        "수험생과 실무자가 법령별 스킬과 수록 판본을 찾아 국가법령정보센터 원문과 대조할 수 있습니다.",
    ),
    "skills/comparisons/land/": (
        "토지 감정평가의 목적별 비교와 선택",
        "토지 평가 목적에 맞는 검토 절차와 근거 자료를 비교하고 적용 범위와 한계를 확인합니다.",
    ),
    "": (
        "감정평가사 시험과 감정평가 실무 자료",
        "감정평가사 기출문제와 출제 통계, 전국 부동산 시장 데이터, 법령·실무기준과 업무별 스킬을 한곳에서 찾습니다.",
    ),
    "exams/": (
        "감정평가사 1·2차 시험 기출문제와 출제 통계",
        "회차별 기출문제 원문과 과목별 출제 통계를 찾아보고 시험에 관련된 법령을 확인합니다.",
    ),
    "market-data/": (
        "전국 부동산 거래·임대 사례와 가격 통계",
        "실거래와 임대 사례, 가격지수, 공시가격 통계의 수록 지역·기간과 단위를 확인하고 원천별 데이터셋을 선택합니다.",
    ),
    "skills/": (
        "감정평가 업무별 스킬 목록",
        "감정평가 업무에 필요한 스킬을 찾아 검토 절차와 참고 자료를 확인합니다. 실무자 가이드와 수험생을 위한 법령 안내도 제공합니다.",
    ),
    "standards/": (
        "감정평가 법령과 실무기준",
        "감정평가에 사용하는 법령과 실무기준을 찾고 적용 시점에 맞는 원문을 확인합니다.",
    ),
    "practitioners/": (
        "감정평가 실무자 안내",
        "평가 절차에 따라 시장 자료와 법령, 실무기준을 찾고 업무별 검토 도구를 선택합니다.",
    ),
    "resources/": (
        "감정평가 자료 출처와 이용 안내",
        "감정평가 자료의 출처, 이용 조건과 공식 확인 경로, 사이트의 방문 통계 및 광고 설정을 안내합니다.",
    ),
}


def apply_metadata(root, origin, pages):
    locations = [
        n.text for n in ElementTree.parse(root / "sitemap.xml").iterfind(".//{*}loc")
    ]
    if len(set(locations)) != len(locations) or set(locations) != set(pages) - {
        origin + "404.html"
    }:
        raise ValueError("Sitemap and published pages differ")
    files = {
        origin + p.relative_to(root).as_posix().removesuffix("index.html"): p
        for p in root.rglob("index.html")
    }
    skills = {
        a["href"].lstrip("/"): a.get_text(" ", strip=True)
        for a in pages[origin + "skills/"].select("#skill-list section li a[href]")
    }
    descriptions = set()
    titles = set()
    for url in locations:
        page = pages[url]
        route = url.removeprefix(origin)
        path = files[url]
        source = path.read_text(encoding="utf8")
        title = page.title.get_text(strip=True).removesuffix(" - KAPANET-DEV")
        if route in PAGES:
            title, summary = PAGES[route]
        elif route in skills:
            summary = skills[route]
            title = summary.rstrip(".")
            if len(title) > 78:
                title = title[:74].rsplit(" ", 1)[0] + "…"
        else:
            intro = next(
                (
                    " ".join(p.stripped_strings)
                    for p in page.select("article > p")
                    if len(p.get_text(strip=True)) >= 18
                ),
                "",
            )
            if len(intro) > 155:
                intro = intro[:155].rsplit(" ", 1)[0] + "…"
            summary = (
                title
                + " — "
                + (
                    intro
                    or " · ".join(
                        h.get_text(strip=True) for h in page.select("article h2")[:3]
                    )
                )
            )
            summary = " ".join(summary.split()).rstrip(" —")
        if not summary or summary in descriptions or not title or title in titles:
            raise ValueError(f"Missing or duplicate metadata on {url}")
        descriptions.add(summary)
        titles.add(title)
        for pattern, tag in [
            (r"<title>[^<]*</title>", f"<title>{escape(title)} - KAPANET-DEV</title>"),
            (
                r'<meta name="description" content="[^"]*">',
                f'<meta name="description" content="{escape(summary)}">',
            ),
        ]:
            source, count = re.subn(pattern, lambda _: tag, source)
            if count != 1:
                raise ValueError(f"Unexpected head on {url}")
        path.write_text(source, encoding="utf8", newline="\n")
    (root / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {origin}sitemap.xml\n",
        encoding="utf8",
        newline="\n",
    )
