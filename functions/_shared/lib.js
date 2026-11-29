// Access gate. Cookie session (1 year) set by /api/login; Basic auth still accepted. Secret ACCESS_HASH = sha256(access key).
export const PUBLIC = new Set(["/login", "/login.html", "/api/login", "/manifest.webmanifest", "/icon-192.png", "/icon-512.png", "/icon-maskable.png", "/sw.js"]);
const hex = async (s) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, "0")).join("");
export const sessionValue = (env) => hex("session:" + env.ACCESS_HASH);
export async function authed(request, env) {
  if (!env.ACCESS_HASH) return false;
  const c = request.headers.get("Cookie") || "";
  const m = c.match(/(?:^|;\s*)s=([0-9a-f]{64})/);
  if (m && m[1] === (await sessionValue(env))) return true;
  const h = request.headers.get("Authorization") || "";
  if (h.startsWith("Basic ")) { try { return (await hex(atob(h.slice(6)).split(":").slice(1).join(":"))) === env.ACCESS_HASH; } catch (e) {} }
  return false;
}
