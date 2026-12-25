# 폰에서 공휴일·특근 칸이 평일 칸과 같은 크기인지: 근무 칸 높이, 날짜 줄, 이름·메모 순서, 넘침 (글자 1.3배까지), PC 유지 (루트 앱판 기준)
import os, tempfile
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
SEED = """()=>{const o={h:2,when:'split',f:0,b:2},s=(d,v)=>localStorage.setItem('cosmo_unified_memo_v2_'+d,JSON.stringify(v));
s('2027-05-04',{cat:'general',text:'회식 7시'});s('2027-05-05',{cat:'general',text:'가족모임'});
s('2027-05-12',{cat:'general',text:'병원',team:'B',ot:o});s('2027-05-13',{cat:'general',text:'절에 가기',team:'B',ot:o})}"""
SET = "([m,t,p,mo])=>{viewMode=m;currentTeam=t;pinnedTeam=p;currentDate=new Date(2027,mo,1);renderCalendar()}"
ZOOM = """z=>{const a=[...document.querySelectorAll('#calendarBody *')];const f=a.map(e=>parseFloat(getComputedStyle(e).fontSize));
a.forEach((e,i)=>e.style.fontSize=f[i]*z+'px')}"""
CHECK = """()=>{const bad=[],hs=new Set(),ys=new Set();for(const c of document.querySelectorAll('#calendarBody .day-cell')){const r=c.getBoundingClientRect(),d=c.querySelector('.date-number').textContent;
ys.add(Math.round(c.querySelector('.date-number').getBoundingClientRect().top-r.top));
c.querySelectorAll('.shift-badge,.mini-badge').forEach(b=>hs.add(Math.round(b.getBoundingClientRect().height)));
for(const e of c.querySelectorAll('.holiday-name,.shift-badge,.mini-badge')){const g=document.createRange();g.selectNodeContents(e);for(const q of g.getClientRects())if(q.width&&(q.right>r.right+.5||q.left<r.left-.5)){bad.push(d+' 넘침 '+e.textContent);break}}
const o=[...c.querySelectorAll('.date-number,.shift-badge,.dual-cell-cols,.holiday-name,.cat-otx,.cat-general')].map(e=>[e.matches('.date-number')?0:e.matches('.holiday-name')?2:e.matches('.cat-otx')?3:e.matches('.cat-general')?4:1,e.getBoundingClientRect().top]).sort((a,b)=>a[1]-b[1]).map(x=>x[0]);
if(o.some((v,i)=>i&&v<o[i-1]))bad.push(d+' 순서 '+o)}
if(hs.size>1)bad.push('근무 칸 높이 '+[...hs]);if(ys.size>1)bad.push('날짜 높이 '+[...ys]);return bad}"""
bad = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (320, 360, 412, 1366):
        phone = w < 1000
        c = b.new_context(viewport={'width': w, 'height': 900}, is_mobile=phone, has_touch=phone, device_scale_factor=2, timezone_id='Asia/Seoul', service_workers='block')
        g = c.new_page(); g.on('pageerror', lambda e: bad.append(str(e)))
        g.clock.install(time='2027-05-10T03:00:00Z')
        g.goto('file://' + ROOT + '/index.html'); g.evaluate(SEED)
        for mode, team, pin in (('3SHIFT', 'B', 'NONE'), ('3SHIFT', 'ALL', 'B'), ('4SHIFT', 'ALL', 'NONE'), ('BOTH', 'ALL', 'B'), ('BOTH', 'B', 'NONE')):
            for month in (1, 4, 9):   # 설, 어린이날·부처님오신날, 추석 뒤 대체·창립일
                g.evaluate(SET, [mode, team, pin, month])
                if phone:
                    if month == 4: g.screenshot(path=f'{OUT}holidaycell_{w}_{mode}_{team}.png', full_page=True)
                    for z in (1, 1.3):
                        if z != 1: g.evaluate(ZOOM, z)
                        bad += [f'{w} {mode} {team} {month + 1}월 x{z} {x}' for x in g.evaluate(CHECK)]
                elif month == 4 and team == 'B' and mode == '3SHIFT':
                    st = g.evaluate("()=>{const e=document.querySelector('.shift-badge.overtime');return [getComputedStyle(e).backgroundColor,e.innerText.includes('(특)'),getComputedStyle(e.querySelector('.ot-tag')).display]}")
                    if st != ['rgb(220, 38, 38)', True, 'none']: bad.append(f'PC 특근 칸 {st}')
        c.close(); print(w, '확인')
    b.close()
assert not bad, bad
print('공휴일·특근 칸 점검 통과')
