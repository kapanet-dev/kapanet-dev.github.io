// SPDX-License-Identifier: AGPL-3.0-only
import {test} from "node:test";
import assert from "node:assert/strict";
import {runInNewContext} from "node:vm";
import {readFileSync} from "node:fs";
import {setImmediate} from "node:timers/promises";

test("invite confirmation precedes subsequent passwordless login",async()=>{
  const html=readFileSync("community/widget/index.html","utf8");
  const nodes=new Map();
  for(const [,tag,id] of html.matchAll(/<(\w+)[^>]* id="([^"]+)"/g)) {
    nodes.set(id,{tagName:tag.toUpperCase(),querySelector:()=>({}),reset(){this.cleared=true;},focus(){},
      addEventListener(event,fn){this[event]=fn;},replaceChildren(){}});
  }
  const calls=[];
  let expired=false, listFailure=false, uid="one";
  const fetch=async (path,opts)=>{
    if(path==="config.json") return {json:()=>({url:"https://app.supabase.co",publishableKey:"sb_publishable_test",turnstileSiteKey:"test"})};
    calls.push([path,opts.body && JSON.parse(opts.body)]);
    if (expired && path.endsWith("/comments")) return new Response("",{status:401});
    if (listFailure && path.endsWith("/page_comments")) return new Response("",{status:503});
    return new Response(JSON.stringify(path.endsWith("/verify")?{access_token:"test",user:{id:uid}}:[]));
  };
  runInNewContext(readFileSync("community/widget/app.js","utf8"),{
    document:{getElementById:id=>nodes.get(id)},location:{href:"https://example.pages.dev/?page="+"a".repeat(64)},
    URL,fetch,FormData:class {constructor(el){return Object.entries(el.data);}}
  });
  await setImmediate();
  const event={preventDefault(){}};
  const submit=async (id,data)=>{const el=nodes.get(id);el.data=data;await el.submit(event);};
  const email="member@example.invalid";
  await submit("invite",{email,code:"11111111"});
  assert.equal(nodes.get("compose").hidden,false);
  await nodes.get("logout").click(event);
  assert.equal(nodes.get("compose").hidden,true);
  await submit("login",{email});
  await submit("verify",{code:"22222222"});
  assert.deepEqual(calls.filter(([path])=>path.endsWith("/verify")).map(([,body])=>body.type),["invite","email"]);
  assert.deepEqual(calls.find(([path])=>path.endsWith("/otp"))[1],{email,create_user:false});
  assert.equal(nodes.get("compose").hidden,false);
  const compose=nodes.get("compose");
  compose.cleared=false;
  expired=true;
  await submit("compose",{body:"draft"});
  assert.equal(compose.hidden,true);
  assert.equal(compose.cleared,false);
  await submit("verify",{code:"33333333"});
  assert.equal(compose.cleared,false);
  await submit("compose",{body:"draft"});
  uid="two";
  await submit("verify",{code:"44444444"});
  assert.equal(compose.cleared,true);
  expired=false;
  listFailure=true;
  await submit("compose",{body:"sent"});
  assert.match(nodes.get("status").textContent,/댓글은 등록됐습니다/);
});
