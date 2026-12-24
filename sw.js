/* Offline support. Bump C here and in index.html (OFF_CACHE) whenever audio files change. */
const C = "dansk-v1";
const SHELL = ["./", "index.html", "manifest.json", "icon-180.png", "icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(C).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith("dansk-") && k !== C).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

/* Audio elements ask for byte ranges; Safari refuses a plain 200 from cache, so answer with a 206 slice. */
async function audio(req) {
  const c = await caches.open(C);
  let res = await c.match(req.url);
  if (!res) {
    const net = await fetch(req.url);
    if (!net.ok) return net;
    await c.put(req.url, net.clone());
    res = net;
  }
  const range = req.headers.get("range");
  if (!range) return res;
  const buf = await res.arrayBuffer(), n = buf.byteLength, m = /bytes=(\d*)-(\d*)/.exec(range) || [];
  let s = m[1] ? +m[1] : 0, e = m[2] ? +m[2] : n - 1;
  if (!m[1] && m[2]) { s = Math.max(0, n - +m[2]); e = n - 1; }
  e = Math.min(e, n - 1);
  if (s > e) return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${n}` } });
  return new Response(buf.slice(s, e + 1), { status: 206, headers: {
    "Content-Type": "audio/mpeg", "Content-Range": `bytes ${s}-${e}/${n}`,
    "Content-Length": String(e - s + 1), "Accept-Ranges": "bytes" } });
}
/* The page: fresh copy when online, cached copy when not. */
async function page(req) {
  const c = await caches.open(C);
  try { const net = await fetch(req); if (net.ok) c.put("index.html", net.clone()); return net; }
  catch (err) { return (await c.match("index.html")) || (await c.match("./")) || Response.error(); }
}
/* Everything else (icons, manifest, fonts): cached copy first, then network. */
async function asset(req) {
  const c = await caches.open(C), hit = await c.match(req);
  if (hit) return hit;
  const net = await fetch(req);
  if (net.ok || net.type === "opaque") c.put(req, net.clone());
  return net;
}
self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET") return;
  if (url.origin === location.origin && url.pathname.endsWith(".mp3")) e.respondWith(audio(req));
  else if (req.mode === "navigate") e.respondWith(page(req));
  else if (url.origin === location.origin || /fonts\.(googleapis|gstatic)\.com$/.test(url.hostname)) e.respondWith(asset(req));
});
