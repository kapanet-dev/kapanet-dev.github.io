// SPDX-License-Identifier: AGPL-3.0-only
const byId = id => document.getElementById(id);
const say = message => { byId("status").textContent = message; };
const page = new URL(location.href).searchParams.get("page");
let session, email, config, challenge, offset = 0, generation = 0;
async function request(path, data, method = "POST") {
  const headers = {apikey:config.publishableKey,"Content-Type":"application/json"};
  if (session) headers.Authorization = "Bearer " + session.access_token;
  const res = await fetch(config.url+path,{method,headers,body:JSON.stringify(data),credentials:"omit"});
  if (!res.ok) {
    if (res.status === 401 && session) setSession(null);
    throw Error("Request failed");
  }
  if (res.status === 204 || res.status === 202 || res.headers.get("content-length")==="0") return;
  const raw = await res.text();
  if (raw) return JSON.parse(raw);
}
function setSession(value) {
  session = value;
  byId("account").hidden = !!value;
  byId("compose").hidden = byId("logout").hidden = !value;
  byId("compose").reset();
  byId("verify").hidden = true;
  byId("list").replaceChildren();
  generation++;
}
function bind(id, fn) {
  const el = byId(id);
  const form = el.tagName === "FORM";
  const button = form ? el.querySelector("button") : el;
  el.addEventListener(form ? "submit":"click", async event => {
    event.preventDefault();
    if (button.disabled) return;
    button.disabled = true;
    try { await fn(form ? Object.fromEntries(new FormData(el)) : {}); }
    catch { say("처리하지 못했습니다. 승인 상태와 인증 코드, 연결 상태를 확인하세요."); }
    finally { button.disabled = false; }
  });
}
async function load(reset = true) {
  const current = ++generation;
  const rows = await request("/rest/v1/rpc/page_comments",{target:page,skip_rows:reset?0:offset});
  if (current !== generation) return;
  if (reset) { byId("list").replaceChildren(); offset = 0; }
  for (const row of rows) {
    const article = document.createElement("article");
    const meta = document.createElement("small");
    meta.textContent = row.nickname + " · " + new Date(row.created_at).toLocaleString("ko-KR");
    const text = document.createElement("p");
    text.textContent = row.body;
    article.append(meta,text);
    if (row.mine && session) {
      const del = document.createElement("button");
      del.textContent = "내 댓글 삭제";
      del.onclick = async () => {
        if (!confirm("댓글을 삭제할까요?")) return;
        try { await request("/rest/v1/comments?id=eq."+encodeURIComponent(row.id),undefined,"DELETE"); await load(); }
        catch { say("삭제 결과를 확인하지 못했습니다."); }
      };
      article.append(del);
    }
    byId("list").append(article);
  }
  offset += rows.length;
  byId("more").hidden = rows.length < 20;
  if (!offset) byId("list").textContent = "이 페이지에 아직 댓글이 없습니다.";
}
async function start() {
  config = await (await fetch("config.json")).json();
  if (!/^[a-f0-9]{64}$/.test(page) || !/^https:\/\/[a-z0-9]+\.supabase\.co$/.test(config.url)
      || !config.publishableKey.startsWith("sb_publishable_") || !config.turnstileSiteKey) throw Error();
  byId("account").hidden = false;
  byId("account").addEventListener("toggle", () => {
    if (!byId("account").open || byId("captcha-script")) return;
    const script = document.createElement("script");
    script.id = "captcha-script";
    script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    script.onload = () => { challenge = window.turnstile.render("#challenge",{sitekey:config.turnstileSiteKey,action:"apply"}); };
    document.head.append(script);
  });
  bind("apply",async data => {
    if (challenge == null) return say("자동 가입 방지 확인을 기다려 주세요.");
    try {
      await request("/functions/v1/apply",{...data,proof:window.turnstile.getResponse(challenge)});
      byId("apply").reset();
      say("신청을 접수했습니다. 관리자 승인 안내를 받은 후 로그인하세요.");
    } finally { window.turnstile.reset(challenge); }
  });
  bind("login",async data => {
    await request("/auth/v1/otp",{email:data.email,create_user:false});
    email=data.email;
    byId("verify").hidden=false;
    say("승인된 이메일로 받은 코드를 입력하세요.");
  });
  async function verify(address, code, type) {
    const result = await request("/auth/v1/verify",{email:address,token:code.trim(),type});
    if (!result?.access_token) throw Error();
    setSession(result);
    byId("verify").reset(); byId("invite").reset();
    say("로그인했습니다. 이 창을 닫거나 새로 고치면 다시 로그인해야 합니다.");
    await load();
  }
  bind("invite", data => verify(data.email,data.code,"invite"));
  bind("verify", data => verify(email,data.code,"email"));
  bind("logout",async () => {
    try { await request("/auth/v1/logout?scope=local"); }
    finally { setSession(null); say("이 창에서 로그아웃했습니다."); await load(); }
  });
  bind("compose",async data => {
    if (!data.body.trim()) return say("내용을 입력하세요.");
    await request("/rest/v1/comments",{page_id:page,body:data.body.trim()});
    byId("compose").reset();
    say("등록했습니다.");
    await load();
  });
  bind("more",()=>load(false));
  await load();
}
start().catch(()=>say("댓글을 불러올 수 없습니다. 잠시 후 다시 시도하세요."));
