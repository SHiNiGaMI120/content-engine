const REPO = "SHiNiGaMI120/content-engine";
export async function onRequestGet({ request, env }) {
  const u = new URL(request.url), sid = u.searchParams.get("sid") || "", n = u.searchParams.get("n") || "";
  if (!/^[a-z_]+-\d+$/.test(sid) || !/^[1-9]$/.test(n)) return new Response("bad", { status: 400 });
  const h = { Authorization: "Bearer " + env.GH_TOKEN, Accept: "application/vnd.github+json", "User-Agent": "content-dashboard" };
  const rel = await fetch(`https://api.github.com/repos/${REPO}/releases/tags/v-${sid}-part${n}`, { headers: h });
  if (!rel.ok) return new Response("no video yet", { status: 404 });
  const asset = ((await rel.json()).assets || []).find(a => a.name === `part${n}.mp4`);
  if (!asset) return new Response("no video yet", { status: 404 });
  const hh = { ...h, Accept: "application/octet-stream" };
  const rg = request.headers.get("Range"); if (rg) hh.Range = rg;
  const r = await fetch(asset.url, { headers: hh });
  const out = new Headers({ "Content-Type": "video/mp4", "Accept-Ranges": "bytes", "Cache-Control": "private, max-age=3600" });
  for (const k of ["Content-Length", "Content-Range"]) if (r.headers.get(k)) out.set(k, r.headers.get(k));
  return new Response(r.body, { status: r.status, headers: out });
}
