// SPDX-License-Identifier: AGPL-3.0-only
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, sep } from "node:path";

export function publicRoutes(root) {
  const sitemap = readFileSync(join(root, "sitemap.xml"), "utf8");
  const urls = new Set(Array.from(sitemap.matchAll(/<loc>([^<]+)<\/loc>/g),
    match => new URL(match[1]).href));
  const excluded = /^(?:[._]|(?:admin|manage|management|dashboard|login|auth|account|private|internal|drafts?|preview|search|errors?|[45]\d\d)(?:$|[-_.]))/i;
  const routes = [];
  for (const entry of readdirSync(root, { recursive: true })) {
    const parts = entry.split(sep);
    if (parts.pop() !== "index.html" || parts.some(part => excluded.test(part))) continue;
    const route = "/" + parts.map(part => part + "/").join("");
    const url = new URL(route, "https://kapanet-dev.github.io");
    if (urls.has(url.href)) routes.push([route, url.pathname]);
  }
  if (!routes.length) throw new Error("No public pages in sitemap");
  return routes;
}
// Serialized into the deployment artifact. Keep this function self-contained.
function measure(token, routes) {
  const origin = "https://kapanet-dev.github.io";
  const allowed = url => routes.some(route => url === origin + route);
  const from = document.referrer;
  if (window.top !== window || !allowed(location.href)) return;
  if (from && !allowed(from) && !/^https:\/\/[a-z0-9.-]+\/$/i.test(from)) return;
  if (navigator.globalPrivacyControl ||
      [navigator.doNotTrack, window.doNotTrack, navigator.msDoNotTrack]
        .some(value => /^(1|yes)$/i.test(value))) return;

  const script = document.createElement("script");
  script.referrerPolicy = "no-referrer";
  script.dataset.cfBeacon = JSON.stringify({ token, spa: false });
  script.src = "https://static.cloudflareinsights.com/beacon.min.js";
  document.head.append(script);
}

function hasBeacon(html) {
  const sources = /<script\b[^>]*?\ssrc\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/gi;
  for (const [, double, single, bare] of html.matchAll(sources)) {
    const src = double ?? single ?? bare;
    const base = "https://kapanet-dev.github.io";
    if (URL.canParse(src, base) && new URL(src, base).hostname === "static.cloudflareinsights.com")
      return true;
  }
  return false;
}

export function inject(root, env) {
  const token = env.CLOUDFLARE_WEB_ANALYTICS_TOKEN;
  if (env.GITHUB_ACTIONS !== "true" ||
      env.GITHUB_REPOSITORY !== "kapanet-dev/kapanet-dev.github.io" ||
      env.GITHUB_REF !== "refs/heads/main" ||
      !["push", "workflow_dispatch"].includes(env.GITHUB_EVENT_NAME)) return;
  const pages = publicRoutes(root);
  const publisher = 'pub-7169884833762064';
  const adsense = `<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-${publisher}" crossorigin="anonymous"></script>`;
  writeFileSync(join(root, 'ads.txt'), `google.com, ${publisher}, DIRECT, f08c47fec0942fa0\n`);
  for (const [route] of pages) {
    const file = join(root, route, "index.html");
    const html = readFileSync(file, "utf8");
    const head = html.match(/<head\b[^>]*>([\s\S]*?)<\/head>/i)?.[1];
    const count = html.split("adsbygoogle.js").length - 1;
    if (count === 1 && head?.includes(adsense)) continue;
    if (count || head === undefined) throw new Error("Unexpected AdSense markup in " + route);
    writeFileSync(file, html.replace(/<\/head>/i, end => adsense + end));
  }
  if (!token) return;
  if (!/^[a-f0-9]{32}$/i.test(token)) throw new Error("Invalid public beacon token");
  const routes = pages.map(([, path]) => path).sort();
  const js = `(${measure})("${token}",${JSON.stringify(routes)});`;
  writeFileSync(join(root, "visitors.js"), js, { flag: "wx" });
  const tag = '<script defer referrerpolicy="no-referrer" src="/visitors.js"></script>';
  for (const [route] of pages) {
    const file = join(root, route, "index.html");
    const html = readFileSync(file, "utf8");
    if (!html.includes("</body>") || hasBeacon(html))
      throw new Error("Unexpected analytics markup in " + route);
    writeFileSync(file, html.replace("</body>", () => tag + "</body>"));
  }
}
