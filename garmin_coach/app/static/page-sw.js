// Service worker de la page « Séance du jour » : la page s'ouvre instantanément et hors ligne.
// Coquille (page, manifeste, icône) : servie depuis le cache puis mise à jour en arrière-plan.
// Données (api) : jamais mises en cache ici ; la page garde elle-même le dernier chargement.
const CACHE = "seance-v1";
const COQUILLE = ["./", "manifest.webmanifest", "icon.svg"];

self.addEventListener("install", ev => {
  ev.waitUntil(caches.open(CACHE).then(c => c.addAll(COQUILLE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", ev => {
  ev.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith("seance-") && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", ev => {
  const req = ev.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const portee = new URL(self.registration.scope);
  if (url.origin !== portee.origin || !url.pathname.startsWith(portee.pathname)) return;
  if (url.pathname.endsWith("/api") || url.pathname.endsWith("/sw.js")) return;
  ev.respondWith(caches.open(CACHE).then(async c => {
    const cle = req.mode === "navigate" ? "./" : req;
    const enCache = await c.match(cle);
    const reseau = fetch(req).then(r => { if (r.ok) c.put(cle, r.clone()); return r; }).catch(() => null);
    if (enCache) { ev.waitUntil(reseau); return enCache; }
    return (await reseau) || new Response("Hors ligne", { status: 503 });
  }));
});
