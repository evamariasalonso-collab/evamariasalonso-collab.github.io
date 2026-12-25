const C='guia-v1',F=["/", "manifest.webmanifest", "icono-192.png", "fuentes/caveat-700.woff2", "fuentes/figtree-400.woff2", "fuentes/figtree-500.woff2", "fuentes/figtree-600.woff2", "fuentes/figtree-700.woff2", "fuentes/fraunces-500.woff2", "fuentes/fraunces-600.woff2"];
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll(F)))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!=C).map(x=>caches.delete(x)))).then(()=>clients.claim())));
// primero la red, para ver siempre la última versión; sin conexión, la copia guardada
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!='GET'||u.origin!=location.origin)return;
e.respondWith(fetch(e.request).then(r=>{if(r.ok){const k=r.clone();caches.open(C).then(c=>c.put(e.request,k))}return r}).catch(async()=>await caches.match(e.request)||(e.request.mode=='navigate'?caches.match('/'):Response.error())))});
