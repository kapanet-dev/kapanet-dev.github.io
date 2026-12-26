// SPDX-License-Identifier: AGPL-3.0-only
import {test} from "node:test";
import assert from "node:assert/strict";
import {runInNewContext} from "node:vm";
import {readFileSync} from "node:fs";
import {setImmediate} from "node:timers/promises";

for(const status of [202,204,200,403]) test("apply "+status,async()=>{
  const html=readFileSync("community/widget/index.html","utf8");
  const nodes=new Map();
  for(const [,tag,id] of html.matchAll(/<(\w+)[^>]* id="([^"]+)"/g)) {
    nodes.set(id,{tagName:tag.toUpperCase(),querySelector(){return this.btn??={}},reset(){this.cleared=true;},focus(){},
      addEventListener(event,fn){this[event]=fn;},replaceChildren(){}});
  }
  const calls=[];
  let expired=false, listFailure=false, uid="one";
  const fetch=async (path,opts)=>{
    if(path==="config.json") return {json:()=>({url:"https://app.supabase.co",publishableKey:"sb_publishable_test",turnstileSiteKey:"test"})};
    if(path.endsWith("/apply")) calls.push([path,opts.body && JSON.parse(opts.body)]);
    if(path.endsWith("/apply")) return new Response(null,{status});
    if (expired && path.endsWith("/comments")) return new Response("",{status:401});
    if (listFailure && path.endsWith("/page_comments")) return new Response("",{status:503});
    return new Response(JSON.stringify(path.endsWith("/verify")?{access_token:"test",user:{id:uid}}:[]));
  };
  const ctx={window:{turnstile:{reset(){}}},
    document:{getElementById:id=>nodes.get(id)},location:{href:"https://example.pages.dev/?page="+"a".repeat(64)},
    URL,fetch,FormData:class {constructor(el){return Object.entries(el.data);}}
  }; runInNewContext(readFileSync("community/widget/app.js","utf8"),ctx); await setImmediate();
  const event={preventDefault(){}};
  const submit=async (id,data)=>{const el=nodes.get(id);el.data=data;await el.submit(event);};
  const email="member@example.invalid";
  await submit("apply",{email});
  assert.equal(calls.length,0);
  nodes.get('apply').btn.disabled=false; runInNewContext('proof="mock"',ctx);
  await submit("apply",{email});
  assert.equal(calls.length,1);
  assert.equal(calls[0][1].proof,"mock");
  const msg=nodes.get("status").textContent;
  assert.match(msg,status===202?/접수됐습니다/:/처리하지 못했습니다/);
  await submit("apply",{email});
  assert.equal(calls.length,1);
});
