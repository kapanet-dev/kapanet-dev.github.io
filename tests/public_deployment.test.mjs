// SPDX-License-Identifier: AGPL-3.0-only
import assert from "node:assert/strict";
import test from "node:test";
import { checkPublicDeployment } from "../tools/check_public_deployment.mjs";
import { publisher } from "../tools/analytics.mjs";

const origin = "https://kapanet.dev";
const paths = ["/", "/exams/", "/market-data/", "/skills/"];
const site = {
  "/robots.txt": "User-agent: *\nAllow: /\nSitemap: " + origin + "/sitemap.xml\n",
  "/sitemap.xml": "<urlset>" + paths.map(p => "<url><loc>" + origin + p + "</loc></url>").join("") + "</urlset>",
  "/ads.txt": "google.com, " + publisher + ", DIRECT, f08c47fec0942fa0\n",
};
for (const path of paths) {
  site[path] = '<head><title>' + path + '</title><meta name="description" content="Read ' + path + '">' +
    '<link rel="canonical" href="' + origin + path + '">' +
    '<script src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-' +
    publisher + '"></script></head>' + paths.map(p => '<a href="' + p + '">Go</a>').join("");
}

function simulate(replace) {
  return checkPublicDeployment(async (url, options) => {
    const { origin: host, pathname } = new URL(url);
    assert.equal(host, origin);
    assert.equal(options.redirect, "error");
    const type = pathname.endsWith(".txt") ? "text/plain" :
      pathname.endsWith(".xml") ? "application/xml" : "text/html";
    return new Response(replace(pathname, site[pathname]), { headers: { "Content-Type": type } });
  });
}

test("published routes remain discoverable and use the configured publisher", async () => {
  assert.match(await simulate((_, text) => text), /PASS/);
  for (const [path, from, to, error] of [
    ["/robots.txt", "Allow: /", "Disallow: /", /crawl access/],
    ["/sitemap.xml", "/skills/", "/exams/", /unique canonical/],
    ["/", 'href="/skills/"', 'href="/other/"', /link missing/],
    ["/exams/", "<title>/exams/", "<title>/", /duplicate title/],
    ["/market-data/", "</head>", '<meta name="robots" content="noindex"></head>', /noindex/],
    ["/skills/", 'href="' + origin, 'href="https://example.org', /canonical or sitemap/],
    ["*", publisher, "pub-0000000000000000", /publisher/],
  ]) {
    await assert.rejects(simulate((p, text) =>
      p === path || path === "*" ? text.replace(from, to) : text), error);
  }
});
