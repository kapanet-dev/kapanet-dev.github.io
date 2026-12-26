// SPDX-License-Identifier: AGPL-3.0-only
const byId = id => document.getElementById(id);
const say = message => { byId("status").textContent = message; };
const page = new URL(location.href).searchParams.get("page");
let draftOwner, proof, session, email, config, challenge, offset = 0, generation = 0;
async function request(path, data, method = "POST") {
  const headers = {apikey:config.publishableKey,"Content-Type":"application/json"};
  if (session) headers.Authorization = "Bearer " + session.access_token;
  const res = await fetch(config.url+path,{method,headers,body:JSON.stringify(data),credentials:"omit"});
  if (!res.ok || (path === "/rest/v1/rpc/withdraw_membership" && res.status !== 204) || (path === "/functions/v1/apply" && res.status !== 202)) {
    if (res.status === 401 && session) {
      draftOwner = session.user?.id;
      setSession(null, true);
    }
    throw Error("Request failed");
  }
  if (res.status === 204 || res.status === 202 || res.headers.get("content-length")==="0") return;
  const raw = await res.text();
  if (raw) return JSON.parse(raw);
}
function setSession(value, expired = false) {
  if (!expired) {
    if (!draftOwner || draftOwner !== value?.user?.id) byId("compose").reset();
    draftOwner = undefined;
  }
  session = value;
  byId("withdrawal").hidden = !value;
  byId("withdrawal").open = false;
  byId("withdraw").reset();
  byId("account").hidden = !!value;
  byId("compose").hidden = byId("logout").hidden = !value;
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
    catch {
      if (draftOwner) say("세션이 만료됐습니다. 같은 계정으로 다시 로그인하면 초안이 복원됩니다.");
      else if (id === "withdraw") say("탈퇴 결과를 확인하지 못했습니다. 계정 상태를 확인해 주세요.");
      else if (id === "compose") say("등록 여부를 확인하지 못했습니다. 다시 등록하기 전 목록을 확인하세요.");
      else if (id === "apply") say("신청을 처리하지 못했습니다. 입력 내용과 자동 가입 방지 인증을 확인하세요.");
      else say("처리하지 못했습니다. 승인 상태와 인증 코드, 연결 상태를 확인하세요.");
    }
    finally { button.disabled = id === "apply" && !proof; }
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
        try { await request("/rest/v1/comments?id=eq."+encodeURIComponent(row.id),undefined,"DELETE"); await load(); byId("list").focus(); }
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
  const submit = byId("apply").querySelector("button");
  function invalidate() {
    proof = undefined;
    submit.disabled = true;
    byId("retry").hidden = false;
  }
  function render() {
    challenge = window.turnstile.render("#challenge",{
      sitekey:config.turnstileSiteKey, action:"apply",
      callback(token) { proof=token; submit.disabled=false; byId("retry").hidden=true; },
      "expired-callback":invalidate, "error-callback":invalidate, "timeout-callback":invalidate,
    });
  }
  function challengeScript() {
    if (byId("captcha-script")) return;
    const script = document.createElement("script");
    script.id = "captcha-script";
    script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    script.onload = render;
    script.onerror = () => { script.remove(); invalidate(); };
    document.head.append(script);
  }
  byId("account").addEventListener("toggle", () => {
    if (byId("account").open) challengeScript();
  });
  byId("retry").addEventListener("click", () => {
    if (challenge == null) challengeScript();
    else window.turnstile.reset(challenge);
  });
  bind("apply",async data => {
    if (!proof) return say("자동 가입 방지 확인을 기다려 주세요.");
    try {
      await request("/functions/v1/apply",{...data,proof});
      byId("apply").reset();
      say("신청 요청이 접수됐습니다. 기존 신청 내용은 변경되지 않습니다. 승인 후 초대 메일을 확인하세요.");
    } finally { invalidate(); window.turnstile.reset(challenge); }
  });
  bind("login",async data => {
    await request("/auth/v1/otp",{email:data.email,create_user:false});
    email=data.email;
    byId("verify").hidden=false;
    byId("code").focus();
    say("승인된 이메일로 받은 코드를 입력하세요.");
  });
  async function verify(address, code, type) {
    const result = await request("/auth/v1/verify",{email:address,token:code.trim(),type});
    if (!result?.access_token) throw Error();
    setSession(result);
    byId("draft").focus();
    byId("verify").reset(); byId("invite").reset();
    say("로그인했습니다. 이 창을 닫거나 새로 고치면 다시 로그인해야 합니다.");
    try { await load(); }
    catch {
      if (session === result) say("로그인했습니다. 댓글 목록을 불러오지 못했습니다.");
      else if (draftOwner) say("세션이 만료됐습니다. 다시 로그인해 주세요.");
    }
  }
  bind("invite", data => verify(data.email,data.code,"invite"));
  bind("verify", data => verify(email,data.code,"email"));
  bind("logout",async () => {
    try { await request("/auth/v1/logout?scope=local"); }
    finally { setSession(null); say("이 창에서 로그아웃했습니다."); await load(); }
  });
  bind("withdraw",async data => {
    if (!session || data.confirmed !== "yes") return;
    const member = session;
    byId("logout").disabled = true;
    try {
      await request("/rest/v1/rpc/withdraw_membership",{});
      if (session && session !== member) return;
      setSession(null);
      email = undefined;
      byId("login").reset();
      byId("more").hidden = true;
      say("회원 탈퇴가 완료됐습니다.");
      try { await load(); }
      catch { if (!session) say("회원 탈퇴가 완료됐습니다. 댓글 목록을 불러오지 못했습니다."); }
    } finally {
      byId("logout").disabled = false;
    }
  });
  bind("compose",async data => {
    if (!data.body.trim()) return say("내용을 입력하세요.");
    await request("/rest/v1/comments",{page_id:page,body:data.body.trim()});
    byId("compose").reset();
    say("등록했습니다.");
    try { await load(); }
    catch { say("댓글은 등록됐습니다. 목록만 새로 불러오지 못했습니다. 다시 등록하지 마세요."); }
  });
  bind("more",()=>load(false));
  await load();
}
start().catch(()=>say("댓글을 불러올 수 없습니다. 잠시 후 다시 시도하세요."));
