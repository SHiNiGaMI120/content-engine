import { sessionValue } from "../_shared/lib.js";
export async function onRequestPost({ request, env }) {
  let key = ""; try { key = (await request.json()).key || ""; } catch (e) {}
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(key));
  const h = [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, "0")).join("");
  if (!env.ACCESS_HASH || h !== env.ACCESS_HASH) { await new Promise(r => setTimeout(r, 800)); return new Response("no", { status: 401 }); }
  return new Response("ok", { headers: { "Set-Cookie": `s=${await sessionValue(env)}; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Strict` } });
}
