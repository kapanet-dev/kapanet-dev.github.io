# SPDX-License-Identifier: AGPL-3.0-only
"""Run python tools/skills.py ../kapa_skills after changing the stable pin."""

import io
import json
import subprocess
import sys
import zipfile
from html import escape
from pathlib import Path


DOCS = Path(__file__).resolve().parents[1] / "docs"
GROUPS = {
    "00-kapa-start": "시작하기",
    "appraisal-practice-standards": "실무기준",
    "laws": "관계법령",
    "rules": "이용 규칙",
}


def pin():
    updates = DOCS / "updates"
    seq = json.loads((updates / "stable.lock").read_bytes())["sequence"]
    return json.loads((updates / "sets" / str(seq) / "set.json").read_bytes())[
        "plugin"
    ]["commit"]


def catalog(repo):
    sha = pin()
    data = subprocess.check_output(["git", "-C", repo, "archive", "--format=zip", sha])
    groups = {key: [] for key in GROUPS}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for path in sorted(archive.namelist()):
            root = path.split("/")[0]
            if (
                not path.endswith("/SKILL.md")
                or root in {"plugins", "packaging"}
                or any(x.startswith(".") for x in path.split("/"))
            ):
                continue
            meta = dict(
                line.split(": ", 1)
                for line in archive.read(path)
                .decode("utf8")
                .split("---", 2)[1]
                .splitlines()
                if ": " in line
            )
            desc = escape(" ".join(meta["description"].split()))
            name = escape(meta["name"])
            href = "https://kapanet-dev.github.io/kapa_skills/" + path[:-3] + "/"
            groups[root].append(
                f'<li><a href="{escape(href)}">{desc}</a> ({name})</li>'
            )
    total = sum(map(len, groups.values()))
    lines = [
        f'<div id="skill-list" data-pin="{sha}">',
        '<div hidden data-controls><label>스킬 검색 <input type="search" placeholder="예: 어업권, 영업손실"></label> <label>분류 <select><option value="">전체 분류</option>',
        *(f"<option>{label}</option>" for label in GROUPS.values()),
        '</select></label> <button type="button">초기화</button></div>',
        f'<p role="status">전체 {total}개</p>',
    ]
    for key, items in groups.items():
        lines.extend(
            [
                f'<section data-group="{GROUPS[key]}"><h2>{GROUPS[key]} ({len(items)})</h2><ul>',
                *items,
                "</ul></section>",
            ]
        )
    return "\n".join(
        [*lines, "</div>", '<script src="../javascripts/skills.js" defer></script>']
    )


if __name__ == "__main__":
    page = DOCS / "skills.md"
    source = page.read_text("utf8")
    before, rest = source.split("<!-- catalog -->")
    _, after = rest.split("<!-- end catalog -->")
    updated = (
        before
        + "<!-- catalog -->\n"
        + catalog(sys.argv[1])
        + "\n<!-- end catalog -->"
        + after
    )
    if "--check" in sys.argv:
        if updated != source:
            raise SystemExit("Refresh docs/skills.md with tools/skills.py")
    else:
        page.write_text(updated, "utf8")
