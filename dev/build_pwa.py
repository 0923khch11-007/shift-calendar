# dev/교대근무.html(링크판 원본) → 저장소 루트(GitHub Pages 앱판: index.html·manifest·sw.js) 만들기
# 사용: python3 dev/build_pwa.py   (어느 폴더에서 실행해도 됨)
import re, json, os
DEV = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(DEV)
src = open(os.path.join(DEV, '교대근무.html'), encoding='utf-8').read()
h = src
h = re.sub(r'<link rel="icon" type="image/png" sizes="192x192" href="data:image/png;base64,[^"]+">',
           '<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">', h, count=1)
h = re.sub(r'<link rel="apple-touch-icon" sizes="180x180" href="data:image/png;base64,[^"]+">',
           '<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">\n    <link rel="manifest" href="manifest.webmanifest">\n    <script>window.SHIFT_APP_SITE = true;</script>', h, count=1)
assert 'manifest.webmanifest' in h and 'SHIFT_APP_SITE = true' in h and 'base64' not in h.split('</head>')[0]
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(h)

manifest = {
    "id": "./",
    "name": "교대근무 달력",
    "short_name": "교대근무",
    "description": "3조 3교대·4조 3교대 근무 달력과 특근·수당 집계",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "background_color": "#f1f5f9",
    "theme_color": "#3730a3",
    "lang": "ko",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
    ]
}
open(os.path.join(ROOT, 'manifest.webmanifest'), 'w', encoding='utf-8').write(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')

import hashlib
ver = hashlib.sha256(h.encode()).hexdigest()[:10]   # 내용이 바뀌면 저장본 이름도 바뀜
open(os.path.join(ROOT, 'sw.js'), 'w', encoding='utf-8').write(f"""// 교대근무 앱: 인터넷이 끊겨도 열리게 저장 (새 버전은 인터넷 연결 시 바로 반영)
const CACHE = 'shift-calendar-{ver}';
const CORE = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './icon-maskable-512.png', './apple-touch-icon.png'];

self.addEventListener('install', (e) => {{
    e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)).then(() => self.skipWaiting()));
}});

self.addEventListener('activate', (e) => {{
    e.waitUntil(caches.keys()
        .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
        .then(() => self.clients.claim()));
}});

// 인터넷 우선: 연결되면 항상 최신 파일, 끊기면 저장본
self.addEventListener('fetch', (e) => {{
    const req = e.request;
    if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
    e.respondWith(
        fetch(req, {{ cache: 'no-cache' }})
            .then((res) => {{
                if (res.ok) {{ const copy = res.clone(); caches.open(CACHE).then((c) => c.put(req, copy)); }}
                return res;
            }})
            .catch(() => caches.match(req, {{ ignoreSearch: true }})
                .then((r) => r || (req.mode === 'navigate' ? caches.match('./index.html') : undefined)))
    );
}});
""")
open(os.path.join(ROOT, '.nojekyll'), 'w').write('')
print('ok', ver)
