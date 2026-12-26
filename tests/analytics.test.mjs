// SPDX-License-Identifier: AGPL-3.0-only
import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, mkdtempSync, readFileSync, writeFileSync, mkdirSync, rmSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { runInNewContext } from "node:vm";
import { inject } from "../tools/analytics.mjs";

test("Pages deployment and browser privacy gates", t => {
  const dir = mkdtempSync(join(tmpdir(), "hub-test-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  cpSync(process.argv[2] || "site", dir, { recursive: true });
  const read = path => readFileSync(join(dir, path), "utf8");
  const token = "a".repeat(32);
  const env = { GITHUB_ACTIONS: "true", GITHUB_REF: "refs/heads/main",
    GITHUB_REPOSITORY: "kapanet-dev/kapanet-dev.github.io",
    GITHUB_EVENT_NAME: "push", CLOUDFLARE_WEB_ANALYTICS_TOKEN: token };
  for (const override of [{ GITHUB_ACTIONS: "" }, { GITHUB_EVENT_NAME: "pull_request" },
    { GITHUB_REF: "refs/heads/test" }, { GITHUB_REPOSITORY: "other/fork" }]) {
    inject(dir, { ...env, ...override });
    assert.ok(!existsSync(join(dir, "ads.txt")));
    assert.ok(!read("index.html").includes("adsbygoogle.js"));
    assert.ok(!existsSync(join(dir, "visitors.js")));
    assert.ok(!read("index.html").includes("visitors.js"));
  }
  const adsOnly = { ...env, CLOUDFLARE_WEB_ANALYTICS_TOKEN: "" };
  inject(dir, adsOnly);
  assert.equal(read("ads.txt"), "google.com, pub-7169884833762064, DIRECT, f08c47fec0942fa0\n");
  assert.ok(!existsSync(join(dir, "visitors.js")));
  assert.ok(read("index.html").includes("adsbygoogle.js"));
  assert.throws(() => inject(dir, { ...env, CLOUDFLARE_WEB_ANALYTICS_TOKEN: "<script>" }));
  const origin = "https://kapanet-dev.github.io";
  const blocked = ["preview", "admin", "nested/private", "search", "error", "_hidden", "404"];
  const original = read('sitemap.xml');
  let xml = original;
  for (const path of blocked) {
    mkdirSync(join(dir, path), { recursive: true });
    writeFileSync(join(dir, path, "index.html"), "</body>");
    xml = xml.replace("</urlset>", `<url><loc>${origin}/${path}/</loc></url></urlset>`);
  }
  writeFileSync(join(dir, "sitemap.xml"), xml);
  inject(dir, env);
  assert.equal(read("ads.txt"), "google.com, pub-7169884833762064, DIRECT, f08c47fec0942fa0\n");
  for (const path of blocked) assert.equal(read(path + "/index.html"), "</body>");
  assert.ok(!read("404.html").includes("visitors.js"));
  assert.ok(!read("404.html").includes("adsbygoogle.js"));
  const js = read("visitors.js");
  const detail = origin + "/skills/guide/";
  function load(href, referrer = "", navigator = {}) {
    const window = {};
    window.top = window;
    const scripts = [];
    const document = { referrer, createElement: () => ({ dataset: {} }),
      head: { append: script => scripts.push(script) } };
    runInNewContext(js, { window, document, navigator, location: { href } });
    return scripts;
  }
  for (const [, url] of original.matchAll(/<loc>([^<]+)<\/loc>/g)) {
    const html = read(decodeURI(new URL(url).pathname) + "index.html");
    assert.ok(html.includes("/visitors.js"));
    assert.equal(html.split("adsbygoogle.js").length, 2);
    assert.ok(html.split("</head>")[0].includes('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-7169884833762064" crossorigin="anonymous"></script>'));
    const [script] = load(new URL(url).href, detail);
    assert.deepEqual(JSON.parse(script.dataset.cfBeacon), { token, spa: false });
  }
  for (const url of [detail + "?q=x", detail + "#x", origin + "/unknown/",
    "https://localhost/", origin + ".example/", ...blocked.map(p => origin + "/" + p + "/")]) {
    assert.equal(load(url).length, 0);
    if (!url.endsWith(".example/") && url !== "https://localhost/")
      assert.equal(load(detail, url).length, 0);
  }
  for (const signal of [{ doNotTrack: "1" }, { globalPrivacyControl: true }])
    assert.equal(load(detail, "", signal).length, 0);
  assert.equal(load(detail, "https://example.org/path").length, 0);
  assert.equal(load(detail, "https://example.org/").length, 1);
});

test("analytics checks the script hostname", t => {
  const env = { GITHUB_ACTIONS: "true", GITHUB_REF: "refs/heads/main",
    GITHUB_REPOSITORY: "kapanet-dev/kapanet-dev.github.io",
    GITHUB_EVENT_NAME: "push", CLOUDFLARE_WEB_ANALYTICS_TOKEN: "a".repeat(32) };
  const host = "static.cloudflareinsights.com";
  for (const [src, duplicate] of [
    [`https://${host}/beacon.min.js`, true],
    [`//${host.toUpperCase()}/beacon.min.js`, true],
    [`https://${host}.example/a.js`, false],
    [`https://other.example/a.js?q=${host}`, false],
    [`https://${host}@other.example/a.js`, false],
  ]) {
    const dir = mkdtempSync(join(tmpdir(), "hub-host-"));
    t.after(() => rmSync(dir, { recursive: true, force: true }));
    writeFileSync(join(dir, "sitemap.xml"), "<loc>https://kapanet-dev.github.io/</loc>");
    const file = join(dir, "index.html");
    writeFileSync(file, `<head><script async src='${src}'></script></head><body></body>`);
    if (duplicate) assert.throws(() => inject(dir, env), /Unexpected analytics markup/, src);
    else inject(dir, env);
    assert.equal(readFileSync(file, "utf8").includes("/visitors.js"), !duplicate, src);
  }
});
