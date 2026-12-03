/* Installation support only: no caches, credentials, API or offline admin data. */
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
/* Requests use the browser network stack; no fetch interception or cache storage. */
