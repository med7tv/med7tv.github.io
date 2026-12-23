/* موجة 7 — service worker: the shell loads instantly, the last pages you read open offline.

   Rules, so this can never serve a stale story as if it were today's:
   - pages (navigations) are network-first: the reader gets the live page whenever the
     network answers, and the cached copy only when it does not;
   - everything else is stale-while-revalidate: the cached file is served at once and
     refreshed in the background, so style.css and app.js cannot pin an old layout for
     long;
   - a version bump drops the previous caches on activate.
   Only same-origin GETs are touched. Nothing is cached that the reader did not open. */
/* 23 Dec 2026: v9. Every reader's cached copy is dropped on the next visit, because a stale
   shell is what shows a page without the panel at the foot of the homepage. Bump this
   whenever a change must reach readers whose browser still holds yesterday's copy.
   18 Dec 2026: every page on the site now asks for style.css?v=87 and app.js?v=72, one
   version string everywhere, so a change to either file is picked up by bumping those two
   numbers across the pages. This worker's own version only has to change when the shell
   itself changes. */
const VERSION = 'mawja7-v9';
const SHELL = ['/', '/index.html', '/style.css', '/app.js', '/logo-600.png', '/favicon.svg', '/offline.html'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(VERSION).then(function (c) {
    return c.addAll(SHELL);
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== VERSION; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).then(function (res) {
        if (res && res.ok) {           // a 404 or an error page is never the offline copy
          const copy = res.clone();
          caches.open(VERSION).then(function (c) { c.put(req, copy); });
        }
        return res;
      }).catch(function () {
        return caches.match(req).then(function (hit) {
          return hit || caches.match('/index.html');
        });
      })
    );
    return;
  }

  if (/\.(css|js|png|jpg|jpeg|svg|webmanifest|woff2?)$/.test(url.pathname)) {
    e.respondWith(
      caches.match(req).then(function (hit) {
        const net = fetch(req).then(function (res) {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(VERSION).then(function (c) { c.put(req, copy); });
          }
          return res;
        }).catch(function () { return hit; });
        return hit || net;
      })
    );
  }
});
