// SPDX-License-Identifier: AGPL-3.0-only
import {readFileSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {createHash} from "node:crypto";
import {publicRoutes} from "./analytics.mjs";

export function embed(root, origin, aliases = {}) {
  if (!origin) return 0;
  if (!/^https:\/\/[a-z0-9-]+\.pages\.dev$/.test(origin)) throw Error("Invalid widget origin");
  const ids = new Set();
  for (const [route,path] of publicRoutes(root)) {
    const key = aliases[path] ?? path;
    const id = createHash("sha256").update(key).digest("hex");
    if (ids.has(id)) throw Error("Duplicate comment page");
    ids.add(id);
    const file = join(root,route,"index.html");
    const html = readFileSync(file,"utf8");
    const marker = '<aside class="md-grid md-typeset" aria-label="이용 시 주의">';
    if (html.split(marker).length !== 2 || html.includes("data-hub-comments")) throw Error("Unexpected footer");
    const src = origin + "/?page=" + id;
    const box = '<section class="md-grid md-typeset" data-hub-comments><h2>이 페이지의 댓글</h2>' +
      '<iframe title="댓글 및 회원 신청" loading="lazy" referrerpolicy="no-referrer" width="100%" height="540" style="border:0" src="'+src+'"></iframe>' +
      '<a rel="noopener noreferrer" target="_blank" href="'+src+'">댓글을 새 창에서 열기 ↗</a></section>';
    writeFileSync(file,html.replace(marker,box+marker));
  }
  return ids.size;
}
