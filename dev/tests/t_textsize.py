# 달력 칸 근무 글자 크기(폰), 글자 1.3배까지 칸 밖으로 넘치지 않는지, PC 크기 유지 (루트 앱판 기준)
import os, tempfile
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
SET = "([m,t,p])=>{viewMode=m;currentTeam=t;pinnedTeam=p;currentDate=new Date(2026,11,1);renderCalendar()}"
SIZE = "()=>parseFloat(getComputedStyle(document.querySelector('.mini-badge>span:last-child,.shift-badge>span:last-child')).fontSize)"
# 폰의 글자 크게 설정 흉내
ZOOM = """z=>{const a=[...document.querySelectorAll('#calendarBody *')];const f=a.map(e=>parseFloat(getComputedStyle(e).fontSize));
a.forEach((e,i)=>e.style.fontSize=f[i]*z+'px')}"""
# 글자가 근무 칸 밖으로, 근무 칸이 날짜 칸 밖으로 나간 최대 px / '오전'이 '오/전'으로 꺾인 수
FIT = """()=>{let over=0,broken=0;for(const c of document.querySelectorAll('.day-cell'))for(const b of c.querySelectorAll('.mini-badge,.shift-badge')){
const w=document.createTreeWalker(b.lastElementChild,4);const t=w.nextNode();const r=document.createRange();const y=[];
for(let i=0;i<2;i++){r.setStart(t,i);r.setEnd(t,i+1);const q=r.getBoundingClientRect();y.push(q.top);over=Math.max(over,q.right-b.getBoundingClientRect().right)}
if(Math.abs(y[0]-y[1])>2)broken++;over=Math.max(over,b.getBoundingClientRect().right-c.getBoundingClientRect().right)}
return [over,broken]}"""
bad = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (320, 360, 412, 1366):
        phone = w < 1000
        c = b.new_context(viewport={'width': w, 'height': 900}, is_mobile=phone, has_touch=phone, device_scale_factor=2,
                          timezone_id='Asia/Seoul', service_workers='block')
        g = c.new_page(); g.on('pageerror', lambda e: bad.append(str(e)))
        g.clock.install(time='2026-12-24T03:00:00Z')
        g.goto('file://' + ROOT + '/index.html')
        for mode, team, want in (('BOTH', 'ALL', 11 if w < 350 else 12), ('3SHIFT', 'ALL', 13), ('4SHIFT', 'ALL', 13), ('BOTH', 'B', 14 if w < 350 else 15)):
            for pin in (('NONE', 'B') if team == 'ALL' else ('NONE',)):
                g.evaluate(SET, [mode, team, pin])
                got = g.evaluate(SIZE)
                if got != (want if phone else (11 if mode == 'BOTH' and team == 'ALL' else 12)):
                    bad.append(f'{w} {mode} {team} 크기 {got}')
                if phone:
                    if pin == 'NONE' and w != 320:
                        g.screenshot(path=f'{OUT}textsize_{w}_{mode}_{team}.png')
                    for z in (1, 1.15, 1.3):
                        g.evaluate(SET, [mode, team, pin])
                        if z != 1: g.evaluate(ZOOM, z)
                        over, broken = g.evaluate(FIT)
                        if over > 0.5 or broken: bad.append(f'{w} {mode} {team} {pin} x{z} 넘침 {over:.1f} 꺾임 {broken}')
        c.close(); print(w, '확인')
    b.close()
assert not bad, bad
print('근무 글자 크기 점검 통과')
