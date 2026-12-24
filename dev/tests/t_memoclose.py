# 날짜 창 아래 버튼(닫기·저장·삭제) 크기와 키보드가 올라왔을 때 가려지지 않는지 점검 (루트 앱판 기준, 키보드는 visualViewport 를 흉내)
import os, tempfile, subprocess, time, datetime
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
FAKE = """(()=>{const v=new EventTarget();Object.assign(v,{scale:1,offsetTop:0,height:innerHeight,width:innerWidth});
Object.defineProperty(window,'visualViewport',{value:v,configurable:true});
window.kb=(h,top=0)=>{v.height=innerHeight-h;v.offsetTop=top;v.dispatchEvent(new Event('resize'));v.dispatchEvent(new Event('scroll'))}})()"""
BOX = """()=>Object.fromEntries(['deleteMemoBtn','closeMemoBtn','saveMemoBtn','memoXBtn','memoInput'].map(i=>{const r=document.getElementById(i).getBoundingClientRect();return [i,{l:Math.round(r.left),t:Math.round(r.top),w:Math.round(r.width),h:Math.round(r.height),b:Math.round(r.bottom),r:Math.round(r.right)}]}))"""
ON = "()=>document.getElementById('memoModal').classList.contains('active')"
srv = subprocess.Popen(['python3','-m','http.server','8795','-d',ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
bad = []
def check(name, ok, info=''):
    print('OK ' if ok else '문제', name, info)
    if not ok: bad.append(name)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        for w, h, kb in ((412,800,300),(360,660,270),(375,667,290),(320,568,250),(1366,900,0)):
            m = w < 1000
            c = br.new_context(timezone_id='Asia/Seoul', viewport={'width':w,'height':h}, is_mobile=m, has_touch=m, device_scale_factor=2, service_workers='block')
            pg = c.new_page(); pg.on('pageerror', lambda e: bad.append(f'JS {e}')); pg.add_init_script(FAKE)
            pg.clock.install(time=datetime.datetime(2026,12,22,3,tzinfo=datetime.timezone.utc))
            pg.goto('http://localhost:8795/'); pg.evaluate("()=>localStorage.setItem('cosmo_unified_pinnedTeam','B')"); pg.reload(); pg.clock.run_for(1000)
            def tap(q): (pg.tap if m else pg.click)(q)
            def day(): tap('.day-cell.today'); pg.clock.run_for(300)
            n = f'{w}x{h}'
            day(); b = pg.evaluate(BOX); pg.screenshot(path=f'{OUT}close_{w}_new.png')
            check(n+' 새 날짜: 닫기·저장 크게, 삭제 없음', b['closeMemoBtn']['w'] >= 120 and b['closeMemoBtn']['h'] >= 56 and b['closeMemoBtn']['w'] == b['saveMemoBtn']['w'] and b['deleteMemoBtn']['w'] == 0 and b['saveMemoBtn']['b'] <= h, b['closeMemoBtn'])
            tap('[data-att=ot]'); pg.fill('#memoInput', '시험'); tap('#closeMemoBtn'); tap('#memoAskDropBtn')
            check(n+' 닫기 = 저장 안 함', not pg.evaluate(ON) and not pg.evaluate("()=>localStorage.getItem('cosmo_unified_memo_v2_2026-12-22')"))
            day(); tap('[data-att=ot]'); tap('#otBackRow [data-h="4"]'); pg.fill('#memoInput', '대근 확인'); pg.focus('#memoInput')
            if kb:
                for top in (0, 120):
                    pg.evaluate('([k,t])=>kb(k,t)', [kb, top]); pg.clock.run_for(300); b = pg.evaluate(BOX); vis = (top, top + h - kb)
                    pg.screenshot(path=f'{OUT}close_{w}_kb{top}.png')
                    check(f'{n} 키보드(밀림 {top}): 버튼·✕·메모 칸 보임', all(b[i]['t'] >= vis[0] and b[i]['b'] <= vis[1] for i in ('closeMemoBtn','saveMemoBtn','memoXBtn')) and b['memoInput']['t'] < b['closeMemoBtn']['t'] - 40, (vis, b['closeMemoBtn'], b['memoInput']))
                pg.evaluate('()=>kb(0)')
                check(n+' 키보드 내리면 원래대로', pg.evaluate("()=>{const m=document.getElementById('memoModal');return !m.classList.contains('kb-open')&&!m.style.top&&!m.style.height}"))
            tap('#saveMemoBtn'); check(n+' 저장', bool(pg.evaluate("()=>localStorage.getItem('cosmo_unified_memo_v2_2026-12-22')")))
            day(); b = pg.evaluate(BOX); pg.screenshot(path=f'{OUT}close_{w}_saved.png')
            check(n+' 기록 있는 날: 삭제는 작게', 40 <= b['deleteMemoBtn']['w'] < b['closeMemoBtn']['w'] and b['deleteMemoBtn']['r'] <= b['closeMemoBtn']['l'] - 8, (b['deleteMemoBtn'], b['closeMemoBtn']))
            tap('#deleteMemoBtn'); check(n+' 삭제', not pg.evaluate("()=>localStorage.getItem('cosmo_unified_memo_v2_2026-12-22')"))
            # 특근·휴무 지정만 있는 날: 삭제 숨김 / 메모까지 있으면 삭제 보임, 눌러도 지정은 남음
            pg.evaluate("()=>{restDays['2026-12-26']='work:B';restDays['2026-12-25']='off';saveRestDays();renderCalendar()}")
            for d, v in (('2026-12-26','work:B'), ('2026-12-25','off')):
                op = lambda: pg.evaluate("d=>openMemoModal(new Date(d+'T00:00:00'),d)", d)
                op(); pg.clock.run_for(300); b = pg.evaluate(BOX); pg.screenshot(path=f'{OUT}close_{w}_rest_{v[:3]}.png')
                check(f'{n} 지정만 있는 날({v}) 삭제 숨김', b['deleteMemoBtn']['w'] == 0 and b['closeMemoBtn']['w'] == b['saveMemoBtn']['w'])
                pg.fill('#memoInput', '메모'); tap('#saveMemoBtn'); op(); shown = pg.evaluate(BOX)['deleteMemoBtn']['w'] > 0
                if shown: tap('#deleteMemoBtn')
                check(f'{n} 메모 삭제해도 지정({v}) 유지', shown and pg.evaluate("d=>JSON.parse(localStorage.getItem('cosmo_unified_restDays'))[d]", d) == v)
            day(); tap('#memoXBtn'); check(n+' ✕로 닫힘', not pg.evaluate(ON)); c.close()
        br.close()
finally: srv.kill()
print('결과:', bad or '문제 없음')
