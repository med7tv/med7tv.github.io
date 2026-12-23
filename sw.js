/* موجة 7 — the service worker is retired (23 Dec 2026).

   Why: it answered navigations from its own cache, so a reader could be served the front
   page as it stood before the last deploy. On a news site that is worse than being offline.

   This file stays on the site on purpose. Every browser that still has the old worker
   installed checks this script on its next visit; the worker below installs at once, drops
   every cache it kept, and unregisters itself, so a reader is never controlled again. */
self.addEventListener('install', function () { self.skipWaiting(); });

self.addEventListener('activate', function (event) {
  event.waitUntil((async function () {
    try {
      const keys = await caches.keys();
      await Promise.all(keys.map(function (k) { return caches.delete(k); }));
    } catch (e) {}
    try { await self.registration.unregister(); } catch (e) {}
  })());
});
