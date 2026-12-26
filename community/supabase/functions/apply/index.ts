// SPDX-License-Identifier: AGPL-3.0-only
const origin = Deno.env.get("WIDGET_ORIGIN")!;
const headers = {
  "Access-Control-Allow-Origin": origin,
  "Access-Control-Allow-Headers": "content-type, apikey",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Cache-Control": "no-store",
};
Deno.serve(async req => {
  const reply = (status: number) => new Response(null, {status, headers});
  if (!origin || req.headers.get("origin") !== origin) return reply(403);
  if (req.method === "OPTIONS") return reply(204);
  if (req.method !== "POST" || !req.headers.get("content-type")?.startsWith("application/json")) return reply(405);
  try {
    const size = Number(req.headers.get("content-length"));
    if (!size || size > 4096) return reply(413);
    const {email, nickname, proof} = await req.json();
    if (typeof email !== "string" || email.length > 254 || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)
        || typeof nickname !== "string" || !/^[\p{L}\p{N}_-]{2,24}$/u.test(nickname)
        || typeof proof !== "string" || !proof || proof.length > 2048) return reply(400);
    const check = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
      method:"POST", body:new URLSearchParams({secret:Deno.env.get("TURNSTILE_SECRET")!,response:proof}),
    });
    const verdict = await check.json();
    if (!verdict.success || verdict.hostname !== new URL(origin).hostname || verdict.action !== "apply") return reply(403);
    const key = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
    const result = await fetch(Deno.env.get("SUPABASE_URL") + "/rest/v1/applications", {
      method:"POST", headers:{apikey:key,Authorization:"Bearer "+key,"Content-Type":"application/json"},
      body:JSON.stringify({email:email.toLowerCase(),nickname}),
    });
    return reply(result.ok || result.status === 409 ? 202 : 503);
  } catch { return reply(400); }
});
