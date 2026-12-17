// 교대근무 앱: 인터넷이 끊겨도 열리게 저장 (새 버전은 인터넷 연결 시 바로 반영)
const CACHE = 'shift-calendar-88b9f524f4';
const CORE = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './icon-maskable-512.png', './apple-touch-icon.png'];

self.addEventListener('install', (e) => {
    e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
    e.waitUntil(caches.keys()
        .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
        .then(() => self.clients.claim()));
});

// 인터넷 우선: 연결되면 항상 최신 파일, 끊기면 저장본
self.addEventListener('fetch', (e) => {
    const req = e.request;
    if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
    e.respondWith(
        fetch(req, { cache: 'no-cache' })
            .then((res) => {
                if (res.ok) { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); }
                return res;
            })
            .catch(() => caches.match(req, { ignoreSearch: true })
                .then((r) => r || (req.mode === 'navigate' ? caches.match('./index.html') : undefined)))
    );
});
