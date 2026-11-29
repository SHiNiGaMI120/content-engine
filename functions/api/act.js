const REPO = "SHiNiGaMI120/content-engine";
const NICHES = ["veg_market", "egypt_daily", "night_mystery", "animal_fables", "legends_adventure"];
export async function onRequestPost({ request, env }) {
  let b; try { b = await request.json(); } catch (e) { return j({ error: "bad json" }, 400); }
  const a = b.action, inputs = { action: a };
  if (!["approve", "reject", "edit", "generate", "propose", "idea_approve", "idea_reject", "idea_edit"].includes(a)) return j({ error: "bad action" }, 400);
  if (a.startsWith("idea_")) {
    if (!/^[a-z_]+-\d+$/.test(b.story || "")) return j({ error: "bad story" }, 400);
    inputs.story_id = b.story;
    if (a === "idea_edit") { if (!b.text || !String(b.text).trim()) return j({ error: "text required" }, 400); inputs.text = String(b.text).slice(0, 1500); }
  } else if (a === "propose") {
    if (!NICHES.includes(b.niche)) return j({ error: "bad niche" }, 400); inputs.niche = b.niche;
  } else if (a === "generate") {
    if (!NICHES.includes(b.niche)) return j({ error: "bad niche" }, 400);
    inputs.niche = b.niche; if (b.text) inputs.text = String(b.text).slice(0, 1500);
  } else {
    if (!/^[a-z_]+-\d+$/.test(b.story || "") || !(b.part >= 1 && b.part <= 9)) return j({ error: "bad part" }, 400);
    inputs.story_id = b.story; inputs.part = String(b.part);
    if (a === "approve" && b.confirm !== true) return j({ error: "confirm required" }, 400);
    if (a === "edit") { if (!b.text || !String(b.text).trim()) return j({ error: "text required" }, 400); inputs.text = String(b.text).slice(0, 1500); }
  }
  const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/control.yml/dispatches`, {
    method: "POST",
    headers: { Authorization: "Bearer " + env.GH_TOKEN, Accept: "application/vnd.github+json", "User-Agent": "content-dashboard", "Content-Type": "application/json" },
    body: JSON.stringify({ ref: "main", inputs }),
  });
  if (r.status !== 204) return j({ error: "github " + r.status }, 502);
  return j({ ok: true });
}
const j = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json" } });
