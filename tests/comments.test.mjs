// SPDX-License-Identifier: AGPL-3.0-only
import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,writeFileSync,readFileSync,rmSync,mkdirSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {embed} from "../tools/comments.mjs";
const origin="https://example.pages.dev";
test("disabled without origin and rejects arbitrary hosts",()=>{
  assert.equal(embed("missing",""),0);
  assert.throws(()=>embed("missing","https://example.pages.dev.evil"));
});
test("separate stable threads on public routes only",t=>{
  const root=mkdtempSync(join(tmpdir(),"hub-comments-"));
  t.after(()=>rmSync(root,{recursive:true,force:true}));
  const routes=["","a/","private/"];
  const template='<aside class="md-grid md-typeset" aria-label="이용 시 주의"></aside>';
  for (const r of routes) {
    mkdirSync(join(root,r),{recursive:true});
    writeFileSync(join(root,r,"index.html"),template);
  }
  const base=readFileSync("mkdocs.yml","utf8").match(/^site_url:\s*(https:\/\/\S+\/)\s*$/m)[1];
  writeFileSync(join(root,"sitemap.xml"),routes.map(x=>"<loc>"+base+x+"</loc>").join(""));
  const html=r=>readFileSync(join(root,r,"index.html"),"utf8");
  assert.equal(embed(root,origin),2);
  assert.equal(html("private"),template);
  assert.notEqual(html("a"),html(""));
  const before=html("a");
  for(const r of routes) writeFileSync(join(root,r,"index.html"),template);
  embed(root,origin,{"/a/":"/old/"});
  assert.notEqual(html("a"),before);
  assert.match(html("a"),/page=[a-f0-9]{64}/);
});
