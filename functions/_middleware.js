import { PUBLIC, authed } from "./_shared/lib.js";
export async function onRequest(ctx) {
  const url = new URL(ctx.request.url);
  if (PUBLIC.has(url.pathname)) return ctx.next();
  if (!(await authed(ctx.request, ctx.env))) {
    if (url.pathname.startsWith("/api/")) return new Response("unauthorized", { status: 401 });
    return Response.redirect(url.origin + "/login", 302);
  }
  const r = await ctx.next();
  const n = new Response(r.body, r); n.headers.set("Cache-Control", "no-store"); n.headers.set("X-Robots-Tag", "noindex");
  return n;
}
