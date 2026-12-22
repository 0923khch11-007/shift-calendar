# 첫 화면(제목·오늘 근무 고정, 오늘 칸 보임)과 하단 바 "근무설정" 창 점검 (루트 앱판 기준)
import os, tempfile, subprocess, time, datetime
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
POS = """()=>{const r=q=>document.querySelector(q).getBoundingClientRect();const h=r('.header h1'),k=r('#heroCard'),s=r('#topSticky'),t=r('.day-cell.today'),b=r('#bottomBar');
const last=[...document.querySelectorAll('.day-cell.today .mini-badge, .day-cell.today .shift-badge')].pop().getBoundingClientRect();
return {title:h.top>=0&&h.bottom<=k.top+1, hero:k.top>=0&&k.bottom<=s.bottom, cellTop:Math.round(t.top-s.bottom), cellBottom:Math.round(b.top-t.bottom), lastBadge:Math.round(b.top-last.bottom), sticky:Math.round(s.height), over:document.documentElement.scrollWidth>innerWidth+1}}"""
srv = subprocess.Popen(['python3','-m','http.server','8791','-d',ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
bad = []
try:
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        def page(w, h, d, mobile=True):
            c = br.new_context(timezone_id='Asia/Seoul', viewport={'width':w,'height':h}, is_mobile=mobile, has_touch=mobile, device_scale_factor=2, service_workers='block')
            pg = c.new_page(); pg.on('pageerror', lambda e: bad.append(f'JS {e}'))
            pg.clock.install(time=datetime.datetime(d[0],d[1],d[2],3,tzinfo=datetime.timezone.utc))
            pg.goto('http://localhost:8791/'); pg.clock.run_for(1000); return pg
        # ① 여러 폰·날짜에서 첫 화면 (320x568 처럼 아주 작은 폰은 칸이 화면보다 길어 아래쪽 근무가 가려지는 것은 허용)
        for w, h in ((412,800),(412,915),(375,667),(360,660),(320,568),(1366,900)):
            for d in ((2026,12,1),(2026,12,10),(2026,12,22),(2026,12,25),(2026,12,31),(2027,1,31)):
                pg = page(w, h, d, w < 1000); r = pg.evaluate(POS)
                ok = r['title'] and r['hero'] and r['cellTop'] >= 0 and (r['lastBadge'] >= 0 or h < 600) and not r['over']
                print('OK ' if ok else '문제', f'{w}x{h}', d, r)
                if not ok: bad.append((w, h, d))
                if d == (2026,12,22): pg.screenshot(path=f'{OUT}first_{w}x{h}.png')
                pg.context.close()
        # ② 설정 창: 열기 → 고르기 → 달력 반영 → 닫기 → 다시 켜도 유지
        for w, h in ((412,800),(360,660)):
            pg = page(w, h, (2026,12,22)); pg.tap('#settingsBtn'); pg.clock.run_for(300)
            pg.screenshot(path=f'{OUT}settings_{w}.png')
            pg.tap('[data-mode="4SHIFT"]'); pg.tap('[data-label=SHORT]'); pg.tap('.pin-btn[data-pin=B]'); pg.tap('.filter-btn[data-team=B]')   # 한 조만 고르면 내 조 강조 줄은 숨음
            st = "()=>[viewMode,labelStyle,currentTeam,pinnedTeam].join()"
            a = pg.evaluate(st); pg.tap('#closeSettingsBtn'); closed = not pg.evaluate("()=>document.getElementById('settingsModal').classList.contains('active')")
            pg.reload(); pg.clock.run_for(1000); b = pg.evaluate(st)
            pg.tap('#settingsBtn'); pg.touchscreen.tap(5, 5); bg = not pg.evaluate("()=>document.getElementById('settingsModal').classList.contains('active')")
            print('설정 창', w, a, '닫힘', closed, '| 다시 켠 뒤', b, '| 바깥 눌러 닫힘', bg)
            if not (a == '4SHIFT,SHORT,B,B' and closed and bg and b.startswith('4SHIFT,SHORT') and b.endswith('B')): bad.append(('설정', w, a, b))
            pg.context.close()
        # ③ 옮김 안내: 처음 쓰는 폰은 안 뜸, 예전부터 쓰던 폰은 1회만
        on = "()=>document.getElementById('movedModal').classList.contains('active')"
        pg = page(360, 660, (2026,12,22)); new = pg.evaluate(on)
        pg.evaluate("()=>localStorage.setItem('cosmo_unified_ctrlOpen','0')"); pg.reload(); pg.clock.run_for(1000); first = pg.evaluate(on)
        pg.screenshot(path=f'{OUT}moved_360.png'); pg.tap('#closeMovedBtn'); closed = not pg.evaluate(on); pg.clock.run_for(300)
        pg.screenshot(path=f'{OUT}moved_after_360.png'); pos = pg.evaluate(POS); pg.reload(); pg.clock.run_for(1000); again = pg.evaluate(on)
        print('안내: 새 폰', new, '| 쓰던 폰', first, '| 닫힘', closed, '| 다시 열면', again, '| 닫은 뒤 화면', pos)
        if new or not first or not closed or again or not pos['hero']: bad.append('안내')
        br.close()
finally: srv.kill()
print('결과:', bad or '문제 없음')
