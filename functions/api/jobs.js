const REPO = "SHiNiGaMI120/content-engine";
export async function onRequestGet({ env }) {
  const h = { Authorization: "Bearer " + env.GH_TOKEN, Accept: "application/vnd.github+json", "User-Agent": "content-dashboard" };
  const out = [];
  for (const wf of ["control.yml", "daily.yml"]) {
    const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${wf}/runs?per_page=6`, { headers: h });
    if (!r.ok) continue;
    for (const x of (await r.json()).workflow_runs || []) out.push({ id: x.id, wf: wf === "daily.yml" ? "daily" : "control", title: x.display_title, status: x.status, conclusion: x.conclusion, at: x.created_at, url: x.html_url });
  }
  out.sort((a, b) => (a.at < b.at ? 1 : -1));
  return new Response(JSON.stringify(out.slice(0, 8)), { headers: { "Content-Type": "application/json" } });
}
