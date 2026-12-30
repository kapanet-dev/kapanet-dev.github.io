# SPDX-License-Identifier: AGPL-3.0-only
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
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
from tools.search_metadata import apply_metadata
from tools.skill_pages import stage as stage_skills
from tools.topic_stats import on_page_markdown

ROOT = Path(__file__).resolve().parents[1]


def build(work, *, baseline=True):
    for name in ("docs", "overrides"):
        shutil.copytree(ROOT / name, work / name)
    repo = Path(os.environ.get("SKILLS_REPO", ROOT.parent / "kapa_skills"))
    stage_skills(repo, work / "docs" / "skills")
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
    if baseline:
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
            cwd=work,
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
    labels = ["수험생 안내", "실무자 안내", "시장 데이터", "법령·실무기준", "스킬"]
    routes = [
        urljoin(origin, path + "/")
        for path in ("exams", "practitioners", "market-data", "standards", "skills")
    ]
    for selector, expected in (
        (".md-tabs__list > li > a", slice(None)),
        (".md-nav--primary > ul > li > a", slice(None)),
        (".kapa-audiences a", slice(2)),
        (".kapa-hubs a", slice(2, None)),
    ):
        links = html.select(selector)
        if selector.startswith(".md-"):
            checks.assertNotIn(
                "시험 주제 통계", [a.get_text(strip=True) for a in links]
            )
            links = links[1 : 1 + len(labels)]
        checks.assertEqual([next(a.stripped_strings) for a in links], labels[expected])
        checks.assertEqual(
            [urljoin(origin, a["href"]) for a in links], routes[expected]
        )
    checks.assertIsNotNone(html.select_one("article #resources"))
    checks.assertEqual(
        urljoin(origin, html.select_one("header a.md-logo")["href"]), origin
    )
    wiki = "https://github.com/kapanet-dev/kapanet-dev.github.io/wiki"
    checks.assertEqual(
        html.select_one(f'article a[href="{wiki}"]').get_text(strip=True), "허브 위키"
    )
    targets = {a["href"] for a in html.select("article a[href]")}
    checks.assertEqual(sum(link.endswith("/wiki") for link in targets), 9)


def snapshot(root, origin, candidate):
    pages = {}
    for path in root.rglob("*.html"):
        route = path.relative_to(root).as_posix()
        if path.name == "index.html":
            route = route.removesuffix("index.html")
        pages[urljoin(origin, route)] = BeautifulSoup(
            path.read_text(encoding="utf8"), "html.parser"
        )

    listing = urljoin(origin, "skills/")
    guide_url = urljoin(listing, "guide/")
    for route in (listing, guide_url):
        if route not in pages:
            raise ValueError(route)
    for route, page in pages.items():
        if not route.startswith(listing):
            continue
        logo = page.select_one("header a.md-logo")
        if not logo or urljoin(route, logo["href"]) != origin:
            raise ValueError(f"Check hub logo on {route}")
        tabs = page.select(".kapa-skills-nav a")
        if [(a.get_text(strip=True), urljoin(route, a["href"])) for a in tabs] != [
            ("스킬 목록", listing),
            ("실무자 가이드", guide_url),
            ("법령·기준 색인", urljoin(listing, "references/")),
        ] or any(
            (a.get("aria-current") == "page") != (urljoin(route, a["href"]) == route)
            for a in tabs
        ):
            raise ValueError(f"Check skills navigation on {route}")
        for a in page.select(".kapa-network a, article a[href]"):
            target = urljoin(route, a["href"])
            if (
                target.startswith(urljoin(origin, "kapa_skills/"))
                or a.get_text(strip=True) == "허브 홈"
            ):
                raise ValueError(f"Unexpected skills exit on {route}: {target}")

    if candidate:
        apply_metadata(root, origin, pages)
        check_hubs(pages[origin], origin)
        catalog = pages[urljoin(origin, "skills/")].select_one("#skill-list")
        rows = catalog.select("section li a")
        links = {urljoin(listing, a["href"]) for a in rows}
        if (
            not rows
            or len(rows) != len(links)
            or not all(
                link.startswith(listing) and link in pages and link.endswith("/SKILL/")
                for link in links
            )
        ):
            raise ValueError("Check unique skill detail links")
        for selector in ("input[type=search]", "select", "button", "[role=status]"):
            if not catalog.select_one(selector):
                raise ValueError(selector)
        guide = urljoin(origin, "practitioners/")
        links = {
            urljoin(guide, a["href"]) for a in pages[guide].select("article a[href]")
        }
        for path in (
            "market-data/",
            "standards/",
            "skills/",
            "skills/guide/",
        ):
            if urljoin(origin, path) not in links:
                raise ValueError(path)
        exam = urljoin(origin, "exams/")
        required = {
            urljoin(origin, "skills/guide/"): {
                urljoin(origin, "practitioners/#agent-work"),
                "https://kapanet.dev/kapa_mcp/",
            },
            exam: {
                urljoin(origin, "skills/references/"),
                "https://www.law.go.kr/",
            },
            urljoin(origin, "resources/"): {
                "https://github.com/kapanet-dev/kapa_runtime#로컬-데이터-조회-mcp",
            },
        }
        for src, targets in required.items():
            actual = {
                urljoin(src, a["href"]) for a in pages[src].select("article a[href]")
            }
            if missing := targets - actual:
                raise ValueError(f"Missing direct links on {src}: {missing}")
        for src in (origin, guide):
            for a in pages[src].select("article a[href]"):
                if urljoin(src, a["href"]).startswith(urljoin(origin, "topic-stats/")):
                    raise ValueError(f"Link to exam statistics via {exam} from {src}")
        parents = {
            "topic-stats/1/": "exams/",
            "topic-stats/2/": "exams/",
            "market-data/": "practitioners/",
            "standards/": "practitioners/",
        }
        for route, html in pages.items():
            if route.endswith("/404.html"):
                continue
            canonical = html.select_one('link[rel="canonical"]')
            if not canonical or canonical.get("href") != route:
                raise ValueError(f"Invalid canonical URL for {route}")
            if route.startswith(urljoin(origin, "updates/sets/")):
                parents[route.removeprefix(origin)] = "updates/"
        for child, parent in parents.items():
            src, dst = urljoin(origin, parent), urljoin(origin, child)
            down = {
                urljoin(src, a["href"]) for a in pages[src].select("article a[href]")
            }
            up = [
                urljoin(dst, a["href"])
                for a in pages[dst].select('.kapa-network a[rel~="up"]')
            ]
            if dst not in down or up != [src]:
                raise ValueError(f"Check both directions between {src} and {dst}")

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
        for notice in article.find_all(string=re.compile(r"Unofficial project")):
            language = notice.find_parent(lang=True)
            if language is None or language["lang"].split("-")[0].lower() != "en":
                raise ValueError(f"Missing English language on disclaimer at {route}")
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


def preview():
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        origin = build(work, baseline=False)
        site = work / "site"
        snapshot(site, origin, True)
        check_stats_site.PublishedStats().check_site(site, True)
        handler = partial(SimpleHTTPRequestHandler, directory=str(site))
        with ThreadingHTTPServer(("127.0.0.1", 8000), handler) as server:
            print("http://127.0.0.1:8000/", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--preview", action="store_true", help="Build and serve Zensical only"
    )
    mode.add_argument(
        "--output", type=Path, help="New directory for the validated Zensical site"
    )
    args = parser.parse_args()
    if args.preview:
        preview()
    else:
        compare(args.output)
