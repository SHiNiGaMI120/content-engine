// Access gate: HTTP Basic auth. Any username; password = access key (compared by SHA-256 to secret ACCESS_HASH).
export async function onRequest(ctx) {
  const h = ctx.request.headers.get("Authorization") || "";
  let ok = false;
  if (h.startsWith("Basic ") && ctx.env.ACCESS_HASH) {
    try {
      const pw = atob(h.slice(6)).split(":").slice(1).join(":");
      const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(pw));
      const hex = [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, "0")).join("");
      ok = hex === ctx.env.ACCESS_HASH;
    } catch (e) {}
  }
  if (!ok) return new Response("Login required", { status: 401, headers: { "WWW-Authenticate": 'Basic realm="dashboard", charset="UTF-8"' } });
  const r = await ctx.next();
  const n = new Response(r.body, r); n.headers.set("Cache-Control", "no-store"); n.headers.set("X-Robots-Tag", "noindex");
  return n;
}
