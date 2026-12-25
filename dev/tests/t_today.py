# 오늘 칸 테두리: 라이트·야간 금색 3px, 안쪽 폭이 옆 칸과 같은지(글자 1.3배까지 꺾임 없음), 옆 칸과 안 겹침, 설명서 색 안내 (루트 앱판 기준)
import os, tempfile
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
SET = "([m,t,n])=>{viewMode=m;currentTeam=t;window.screenMode.set(n);renderCalendar()}"
ZOOM = """z=>{const a=[...document.querySelectorAll('#calendarBody *')];const f=a.map(e=>parseFloat(getComputedStyle(e).fontSize));
a.forEach((e,i)=>e.style.fontSize=f[i]*z+'px')}"""
CHECK = """gold=>{const bad=[],t=document.querySelector('#calendarBody .day-cell.today'),p=t.previousElementSibling,s=getComputedStyle(t);
if(s.borderTopColor!==gold||!s.boxShadow.startsWith(gold+' 0px 0px 0px 2px'))bad.push('색 '+s.borderTopColor+' / '+s.boxShadow);
const h=c=>[c.clientWidth,...[...c.querySelectorAll('.shift-badge,.mini-badge')].map(b=>Math.round(b.getBoundingClientRect().height))].join();
if(h(t)!==h(p))bad.push('옆 칸과 크기 다름 '+h(t)+' / '+h(p));
if(t.nextElementSibling.getBoundingClientRect().left-t.getBoundingClientRect().right<3)bad.push('옆 칸과 겹침');
const i=[...document.querySelectorAll('span')].find(e=>e.textContent.trim()==='오늘'&&e.querySelector('i')).querySelector('i');
if(getComputedStyle(i).borderTopColor!==gold)bad.push('설명서 색 '+getComputedStyle(i).borderTopColor);return bad}"""
bad = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (320, 360, 412, 1366):
        phone = w < 1000
        c = b.new_context(viewport={'width': w, 'height': 900}, is_mobile=phone, has_touch=phone, device_scale_factor=2, timezone_id='Asia/Seoul', service_workers='block')
        g = c.new_page(); g.on('pageerror', lambda e: bad.append(str(e)))
        g.clock.install(time='2027-05-12T03:00:00Z')
        g.goto('file://' + ROOT + '/index.html')
        g.add_style_tag(content='*{transition:none!important}')
        for night, gold in (('light', 'rgb(245, 184, 0)'), ('night', 'rgb(255, 209, 71)')):
            for mode, team in (('3SHIFT', 'B'), ('BOTH', 'ALL')):
                g.evaluate(SET, [mode, team, night])
                if w == 412: g.screenshot(path=f'{OUT}today_{mode}_{night}.png')
                for z in ((1, 1.3) if phone else (1,)):
                    if z != 1: g.evaluate(ZOOM, z)
                    bad += [f'{w}px {mode} {night} {z}배: {x}' for x in g.evaluate(CHECK, gold)]
        c.close()
    b.close()
print('문제:', bad if bad else '없음')
