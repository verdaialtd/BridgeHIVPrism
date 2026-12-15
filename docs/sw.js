const C="prism-v9",F=["./","index.html","demodata.js","localengine.js","assoc.js","analytics.js","extras.js","mz.js","manifest.json","assets/bridgelogodark.png","assets/bridgelogolight.png","assets/verdaialogo.png","assets/verdaialogolight.png"];
self.addEventListener("install",e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));
self.addEventListener("fetch",e=>{if(e.request.method!=="GET"||new URL(e.request.url).pathname.startsWith("/api/"))return;e.respondWith(fetch(e.request).then(r=>{const k=r.clone();caches.open(C).then(c=>c.put(e.request,k));return r}).catch(()=>caches.match(e.request)))});
