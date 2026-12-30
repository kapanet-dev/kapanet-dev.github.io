// SPDX-License-Identifier: AGPL-3.0-only
import { pathToFileURL } from "node:url";

import { publisher as expectedPublisher } from "./analytics.mjs";

const origin = "https://kapanet.dev/";
const routes = ["", "exams/", "market-data/", "skills/"];
const sitemapUrl = new URL("sitemap.xml", origin).href;

async function read(path, type, request) {
  const url = new URL(path, origin).href;
  const response = await request(url, {
    redirect: "error",
    signal: AbortSignal.timeout(10000),
    headers: { "User-Agent": "Mozilla/5.0 KAPANET-DEV public deployment check" },
  });
  const contentType = response.headers.get("content-type")?.split(";")[0].trim();
  if (response.status !== 200 || contentType !== type || response.headers.has("cf-mitigated")) {
    throw new Error(`${url}: expected public HTTP 200 ${type}, got ${response.status} ${contentType}`);
  }
  return response.text();
}

function tags(html, name) {
  return Array.from(html.matchAll(new RegExp(`<${name}\\b[^>]*>`, "gi")), ([tag]) =>
    Object.fromEntries(Array.from(tag.matchAll(/([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g),
      ([, key, double, single]) => [key.toLowerCase(), double ?? single])));
}

export async function checkPublicDeployment(request = fetch) {
  const [robots, sitemap, ads, ...pages] = await Promise.all([
    read("robots.txt", "text/plain", request),
    read("sitemap.xml", "application/xml", request),
    read("ads.txt", "text/plain", request),
    ...routes.map(route => read(route, "text/html", request)),
  ]);

  const robotsLines = robots.trim().split(/\r?\n/).map(line => line.trim());
  if (!robotsLines.includes("User-agent: *") || !robotsLines.includes("Allow: /") ||
      !robotsLines.includes(`Sitemap: ${sitemapUrl}`) ||
      robotsLines.some(line => /^Disallow:\s*\S/i.test(line))) {
    throw new Error("robots.txt: expected public crawl access and the canonical sitemap");
  }

  const locations = Array.from(sitemap.matchAll(/<loc>([^<]+)<\/loc>/g), ([, url]) => url);
  if (!/<urlset\b[^>]*>[\s\S]*<\/urlset>\s*$/.test(sitemap) ||
      locations.length !== new Set(locations).size ||
      locations.some(url => !url.startsWith(origin) || /[?#]/.test(url))) {
    throw new Error("sitemap.xml: expected unique canonical URLs on kapanet.dev");
  }

  const publisher = /^google\.com,\s*(pub-\d{16}),\s*DIRECT,\s*f08c47fec0942fa0$/.exec(ads.trim())?.[1];
  if (publisher !== expectedPublisher) throw new Error("ads.txt: expected the configured Google DIRECT publisher");

  const titles = new Set();
  const descriptions = new Set();
  const homeLinks = new Set(tags(pages[0], "a")
    .map(link => link.href)
    .filter(href => href && URL.canParse(href, origin))
    .map(href => new URL(href, origin).href));
  for (const [index, route] of routes.entries()) {
    const url = new URL(route, origin).href;
    const head = pages[index].match(/<head\b[^>]*>([\s\S]*?)<\/head>/i)?.[1] ?? "";
    const titlesOnPage = [...head.matchAll(/<title>([^<]*)<\/title>/gi)];
    const title = titlesOnPage[0]?.[1].trim();
    const meta = tags(head, "meta");
    const summaries = meta.filter(tag => tag.name?.toLowerCase() === "description");
    const description = summaries[0]?.content?.trim();
    const canonicals = tags(head, "link").filter(tag => tag.rel?.toLowerCase() === "canonical");
    if (!locations.includes(url) || canonicals.length !== 1 || canonicals[0].href !== url) {
      throw new Error(`${url}: canonical or sitemap entry differs`);
    }
    if (titlesOnPage.length !== 1 || !title || titles.has(title) ||
        summaries.length !== 1 || !description || descriptions.has(description)) {
      throw new Error(`${url}: missing or duplicate title or description`);
    }
    if (meta.some(tag => /^(robots|googlebot)$/i.test(tag.name) && /\bnoindex\b/i.test(tag.content))) {
      throw new Error(`${url}: unexpected noindex`);
    }
    const adScripts = tags(head, "script").filter(tag => tag.src?.startsWith(
      "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?"));
    if (adScripts.length !== 1 || new URL(adScripts[0].src).searchParams.get("client") !== `ca-${publisher}`) {
      throw new Error(`${url}: AdSense publisher differs from ads.txt`);
    }
    if (route && !homeLinks.has(url)) throw new Error(`${url}: link missing on the home page`);
    titles.add(title);
    descriptions.add(description);
  }

  return `PASS: ${routes.length} public pages, robots.txt, sitemap.xml (${locations.length} URLs), ads.txt`;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    console.log(await checkPublicDeployment());
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
