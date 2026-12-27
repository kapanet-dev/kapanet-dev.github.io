# SPDX-License-Identifier: AGPL-3.0-only
"""Stage the hub's reader pages from the locked skills archive."""

import io
import json
import posixpath as path
import re
import subprocess
import zipfile
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from tools import skills

GITHUB = "https://github.com/kapanet-dev/kapa_skills"
HUB = "https://kapanet.dev/skills/"
LINK = re.compile(r"(?<=\]\()([^()\n]*(?:\([^()\n]*\)[^()\n]*)*)(?=\))")


def stage(repo: Path, dest: Path) -> None:
    sha = skills.pin()
    data = subprocess.check_output(["git", "-C", repo, "archive", "--format=zip", sha])
    pages = {
        "docs/PRACTITIONER.md": "guide/index.md",
        "docs/comparisons/land.md": "comparisons/land.md",
    }
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            parts = name.split("/")
            if (
                parts[0] in skills.GROUPS
                and parts[-1] == "SKILL.md"
                and not any(part.startswith(".") for part in parts)
            ):
                pages[name] = name
        index = json.loads(archive.read("docs/law-index.json"))
        texts = {name: archive.read(name).decode("utf-8-sig") for name in pages}

    def resolve(source: str, href: str) -> str:
        if href == GITHUB:
            return f"{GITHUB}/tree/{sha}"
        if href.rstrip("/") in (
            "https://kapanet.dev/kapa_skills",
            "https://kapanet-dev.github.io/kapa_skills",
        ):
            return HUB
        url = urlsplit(href)
        if href.startswith(GITHUB + "/blob/"):
            target = unquote(href.split("#")[0].split("/", 7)[7])
        elif url.scheme or url.netloc:
            return href
        elif url.path:
            target = path.normpath(path.join(path.dirname(source), unquote(url.path)))
        else:
            target = source

        if target in pages:
            local = path.relpath(pages[target], path.dirname(pages[source]))
            if url.fragment and f'id="{url.fragment}"' in texts[target]:
                return (local if url.path else "") + "#" + url.fragment
            return local
        if url.path.endswith("/"):
            return HUB
        # GitHub line references survive conversion. Markdown heading IDs vary.
        fragment = (
            "#" + url.fragment if re.fullmatch(r"L\d+(?:-L\d+)?", url.fragment) else ""
        )
        return f"{GITHUB}/blob/{sha}/{quote(target)}{fragment}"

    for source, output in pages.items():
        body = re.sub(
            r"\A---\r?\n.*?\n---\r?\n", "", texts[source], count=1, flags=re.S
        )
        body = LINK.sub(lambda match: resolve(source, match[1]), body)
        if source == "docs/PRACTITIONER.md":
            # Keep the locked workflow, but use the hub's current data guidance.
            intro, marker, _ = body.partition("## 시장자료: 무엇을 보여 주는가")
            if not marker:
                raise ValueError("Review the updated practitioner guide structure")
            body = intro.replace(
                f"[GitHub Pages]({HUB})", "[스킬 목록](../../skills.md)"
            )
            body += Path(__file__).with_name("guide_market.md").read_text("utf-8")
        file = dest / output
        file.parent.mkdir(parents=True, exist_ok=True)
        heading = re.search(r"^# +(.+)$", body, re.M)
        if not heading:
            raise ValueError(f"Missing skill heading: {source}")
        title = json.dumps(heading[1].strip(), ensure_ascii=False)
        body = re.sub(
            r"^(> *)[*](Unofficial project [^*\r\n]+)[*] *$",
            r'\1<em lang="en">\2</em>',
            body,
            flags=re.M,
        )
        file.write_text(f"---\ntitle: {title}\n---\n{body.lstrip()}", encoding="utf-8")

    render_index(index, dest, pages)


def render_index(index, dest, pages):
    """Use the same edition for the directory, articles and skill links."""
    by_version = {}
    for key, article in index["articles"].items():
        version, code = key.split("#")
        number = tuple(map(int, code.removeprefix("a").split("-")))
        by_version.setdefault(version, []).append((number, article))
    lines = [
        "---",
        "title: 법령·실무기준 색인",
        "---",
        "# 법령·실무기준 색인",
        "",
        "스킬에 수록된 판본입니다. 적용 시점의 효력은 국가법령정보센터 원문에서 확인하세요.",
        "",
        "[수험생 안내](../../exams.md) · [법령·실무기준 안내](../../standards.md)",
        "",
    ]

    def section(title, items):
        lines.extend(
            [
                '<details markdown="1">',
                f"<summary>{title}</summary>",
                "",
                *items,
                "",
                "</details>",
                "",
            ]
        )

    for key, law in sorted(index["laws"].items(), key=lambda pair: pair[1]["name"]):
        current = law["current"]
        seq = current["lsiSeq"]
        items = [
            f"시행일 {current['efYd']} · [국가법령정보센터 원문](https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq={seq})",
            "",
        ]
        for (num, *suffix), row in sorted(by_version.get(f"law/{key}@{seq}", [])):
            label = f"제{num}조" + "".join(f"의{i}" for i in suffix)
            status = " (삭제)" if row["deleted"] else ""
            items.append(
                f"- [{label} {row['title']}{status}](../{pages[row['skill']]})"
            )
        section(law["name"], items)
    section(
        "감정평가 실무기준",
        [
            f"- [{key.split('#')[1]} {row['title']}](../{pages[row['skill']]})"
            for key, row in sorted(index["standards"].items())
        ],
    )
    target = dest / "references" / "index.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
