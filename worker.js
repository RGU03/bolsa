// Cloudflare Worker (gratis): datos de Yahoo + listas guardadas (KV) + lanzar la búsqueda
// Ajustes del Worker: KV namespace "LISTAS"; variables APP_KEY, GH_TOKEN, GH_REPO ("usuario/repo")
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "content-type,x-key",
  "access-control-allow-methods": "GET,PUT,POST,OPTIONS",
};
const json = (o, s = 200) =>
  new Response(JSON.stringify(o), { status: s, headers: { ...CORS, "content-type": "application/json" } });

async function yahoo(u) {
  let target;
  if (u.pathname === "/chart") {
    const s = encodeURIComponent(u.searchParams.get("symbol") || "");
    const r = encodeURIComponent(u.searchParams.get("range") || "2y");
    target = `https://query1.finance.yahoo.com/v8/finance/chart/${s}?range=${r}&interval=1d`;
  } else {
    const q = encodeURIComponent(u.searchParams.get("q") || "");
    target = `https://query1.finance.yahoo.com/v1/finance/search?q=${q}&quotesCount=8&newsCount=0`;
  }
  const r = await fetch(target, { headers: { "User-Agent": "Mozilla/5.0" }, cf: { cacheTtl: 300, cacheEverything: true } });
  return new Response(r.body, { status: r.status, headers: { ...CORS, "content-type": "application/json" } });
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    const u = new URL(req.url);
    if (u.pathname === "/chart" || u.pathname === "/search") return yahoo(u);
    if (!env.APP_KEY || req.headers.get("x-key") !== env.APP_KEY) return json({ error: "clave incorrecta" }, 401);

    if (u.pathname === "/lists" && req.method === "GET")
      return json(JSON.parse((await env.LISTAS.get("listas")) || "{}"));
    if (u.pathname === "/lists" && req.method === "PUT") {
      await env.LISTAS.put("listas", JSON.stringify(await req.json()));
      return json({ ok: true });
    }
    if (u.pathname === "/scan" && req.method === "POST") {
      const r = await fetch(`https://api.github.com/repos/${env.GH_REPO}/actions/workflows/alerts.yml/dispatches`, {
        method: "POST",
        headers: { authorization: `Bearer ${env.GH_TOKEN}`, "user-agent": "bolsa-worker", accept: "application/vnd.github+json" },
        body: JSON.stringify({ ref: "main" }),
      });
      return json({ ok: r.status === 204, status: r.status }, r.status === 204 ? 200 : 502);
    }
    return json({ error: "no encontrado" }, 404);
  },
};
