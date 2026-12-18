# SPDX-License-Identifier: AGPL-3.0-only
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote, urljoin, urlsplit

import yaml
from bs4 import BeautifulSoup

from tests import check_stats_site
from tools.topic_stats import on_page_markdown

ROOT = Path(__file__).resolve().parents[1]


def build(work):
    for name in ("docs", "overrides"):
        shutil.copytree(ROOT / name, work / name)
    config = yaml.safe_load((ROOT / "mkdocs.yml").read_text(encoding="utf8"))
    if config.pop("hooks") != ["tools/topic_stats.py"]:
        raise ValueError("Review Markdown hooks before comparing")
    for stage in (1, 2):
        uri = f"topic-stats/{stage}.md"
        page = SimpleNamespace(file=SimpleNamespace(src_uri=uri))
        source = work / "docs" / uri
        source.write_text(
            on_page_markdown(source.read_text(encoding="utf8"), page), encoding="utf8"
        )
    (work / "mkdocs.yml").write_text(
        yaml.safe_dump(config, allow_unicode=True), encoding="utf8"
    )
    subprocess.run(
        [
            sys.executable,
            "-m",
            "mkdocs",
            "build",
            "--strict",
            "-d",
            str(work / "baseline"),
        ],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "zensical", "build", "--clean", "--strict"],
        cwd=work,
        check=True,
    )
    return config["site_url"]


def check_hubs(html, origin):
    checks = unittest.TestCase()
    labels = ["시험 안내", "시장 데이터", "법령·실무기준", "스킬"]
    routes = [
        urljoin(origin, path + "/")
        for path in ("exams", "market-data", "standards", "skills")
    ]
    for selector in (
        ".md-tabs__list > li > a",
        ".md-nav--primary > ul > li > a",
        ".kapa-hubs a",
    ):
        links = html.select(selector)
        if selector != ".kapa-hubs a":
            checks.assertNotIn(
                "시험 주제 통계", [a.get_text(strip=True) for a in links]
            )
            links = links[1:5]
        checks.assertEqual([next(a.stripped_strings) for a in links], labels)
        checks.assertEqual([urljoin(origin, a["href"]) for a in links], routes)
    checks.assertIsNotNone(html.select_one("article #resources"))
    targets = {a["href"] for a in html.select("article a[href]")}
    checks.assertEqual(sum(link.endswith("/wiki") for link in targets), 9)
    checks.assertIn(urljoin(origin, "kapa_skills/docs/PRACTITIONER/"), targets)


def snapshot(root, origin, candidate):
    pages = {}
    for path in root.rglob("*.html"):
        route = path.relative_to(root).as_posix()
        if path.name == "index.html":
            route = route.removesuffix("index.html")
        pages[urljoin(origin, route)] = BeautifulSoup(
            path.read_text(encoding="utf8"), "html.parser"
        )

    if candidate:
        check_hubs(pages[origin], origin)
        exams = urljoin(origin, "exams/")
        destinations = {
            urljoin(exams, a["href"]) for a in pages[exams].select("article a[href]")
        }
        for stage in (1, 2):
            path = urljoin(origin, f"topic-stats/{stage}/")
            if path not in pages or path not in destinations:
                raise ValueError(path)

    def resolve(base, value):
        url = urlsplit(urljoin(base, value))
        if url.netloc == urlsplit(origin).netloc and not url.path.startswith("/kapa_"):
            target = url._replace(fragment="", query="").geturl()
            path = root / unquote(url.path.lstrip("/"))
            if target in pages:
                if url.fragment and not pages[target].find(id=unquote(url.fragment)):
                    raise ValueError(f"{base}: missing anchor {url.geturl()}")
            elif not path.is_file():
                raise ValueError(f"{base}: missing target {url.geturl()}")
        return url.geturl()

    content = {}
    for route, html in pages.items():
        if route == urljoin(origin, "404.html"):
            content[route] = None
            continue
        for tag in html.select("[href], [src]"):
            resolve(route, tag.get("href", tag.get("src")))
        article = html.select_one("article")
        links = sorted(resolve(route, a["href"]) for a in article.select("a[href]"))
        tables = [
            [
                [cell.get_text(" ", strip=True) for cell in row.select("th, td")]
                for row in table.select("tr")
            ]
            for table in article.select("table")
        ]
        content[route] = (links, tables)

    filename, key = (
        ("search.json", "items") if candidate else ("search/search_index.json", "docs")
    )
    entries = json.loads((root / filename).read_text(encoding="utf8"))[key]
    search = []
    for item in entries:
        location = resolve(origin, item["location"])
        title = item["title"]
        if (
            not candidate
            and title == "Index"
            and location == urljoin(origin, "updates/sets/1/")
        ):
            title = pages[location].select_one("article h1").get_text(strip=True)
        search.append((location, title, item["text"]))
    print(
        root.name,
        len(content),
        "pages,",
        sum(len(v[0]) for v in content.values() if v),
        "links,",
        sum(len(v[1]) for v in content.values() if v),
        "tables,",
        len(search),
        "search entries",
    )
    return content, sorted(search)


def compare(output=None):
    checks = unittest.TestCase()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        origin = build(work)
        baseline = snapshot(work / "baseline", origin, False)
        candidate = snapshot(work / "site", origin, True)
        for name, is_candidate in [("baseline", False), ("site", True)]:
            check_stats_site.PublishedStats().check_site(work / name, is_candidate)
        checks.assertEqual(baseline[0].keys(), candidate[0].keys())
        for route in baseline[0]:
            checks.assertEqual(baseline[0][route], candidate[0][route], route)
        checks.assertEqual(baseline[1], candidate[1])
        if output is not None:
            shutil.copytree(work / "site", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", type=Path, help="New directory for the validated Zensical site"
    )
    compare(parser.parse_args().output)
