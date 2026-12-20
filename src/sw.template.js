/* SEFARIM · service worker (generado por tools/build.py; no editar sw.js a mano) */
const BUILD = '__BUILD__';
const SHELL_CACHE = 'sefarim-shell-' + BUILD;
const DATA_CACHE = 'sefarim-data';          /* los archivos de datos llevan hash: se conservan entre versiones */
const SHELL = __SHELL__;
const DATA = __DATA__;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(SHELL_CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) {
      if (k.startsWith('sefarim-shell-') && k !== SHELL_CACHE) await caches.delete(k);
    }
    const dc = await caches.open(DATA_CACHE);
    const keep = new Set(DATA.map(u => new URL(u, self.location).href));
    for (const req of await dc.keys()) if (!keep.has(req.url)) await dc.delete(req);
    await self.clients.claim();
  })());
});

/* Navegación: se abre SIEMPRE la copia guardada (arranca al instante aunque la red sea mala o esté colgada)
   y, si tiene más de 6 h, se actualiza en segundo plano. Solo se guardan respuestas correctas y directas
   (nunca un 404, un portal de wifi ni una redirección), para no pisar la copia buena. */
const MAX_EDAD_MS = 6 * 3600 * 1000;
function esBuena(r){ return r && r.ok && r.type === 'basic' && !r.redirected; }
function esVieja(r){ const d = Date.parse(r.headers.get('date') || ''); return !d || Date.now() - d > MAX_EDAD_MS; }
async function navegar(e, nombreCache){
  const cache = await caches.open(nombreCache);
  const copia = await cache.match('./index.html');
  const actualizar = () => fetch(e.request).then(r => esBuena(r) ? cache.put('./index.html', r.clone()).then(() => r) : r).catch(() => null);
  if (copia){ if (esVieja(copia)) e.waitUntil(actualizar()); return copia; }
  return (await actualizar()) || Response.error();
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (req.mode === 'navigate') { e.respondWith(navegar(e, SHELL_CACHE)); return; }
  e.respondWith(caches.match(req, { ignoreSearch: true }).then(hit => {
    if (hit) return hit;
    return fetch(req).then(r => {
      if (r.ok) {
        const copy = r.clone();
        const target = url.pathname.includes('/data/') ? DATA_CACHE : SHELL_CACHE;
        caches.open(target).then(c => c.put(req, copy));
      }
      return r;
    });
  }));
});

/* Descarga de toda la biblioteca para leer sin conexión (la pide la página). */
async function precacheAll(client) {
  const dc = await caches.open(DATA_CACHE);
  const todo = [];
  for (const u of DATA) if (!(await dc.match(u))) todo.push(u);
  let done = DATA.length - todo.length, failed = 0;
  const post = (type) => client && client.postMessage({ type, done, total: DATA.length, failed });
  post('progress');
  let i = 0;
  async function worker() {
    while (i < todo.length) {
      const u = todo[i++];
      try {
        const r = await fetch(u, { cache: 'reload' });
        if (!r.ok) throw new Error(r.status);
        await dc.put(u, r);
        done++;
      } catch (err) { failed++; }
      if ((done + failed) % 4 === 0) post('progress');
    }
  }
  await Promise.all([worker(), worker(), worker(), worker()]);
  post(failed ? 'incomplete' : 'complete');
}

self.addEventListener('message', e => {
  if (!e.data) return;
  if (e.data.type === 'precache') e.waitUntil(precacheAll(e.source));
  if (e.data.type === 'status') {
    e.waitUntil((async () => {
      const dc = await caches.open(DATA_CACHE);
      let n = 0;
      for (const u of DATA) if (await dc.match(u)) n++;
      e.source.postMessage({ type: 'status', done: n, total: DATA.length });
    })());
  }
});
