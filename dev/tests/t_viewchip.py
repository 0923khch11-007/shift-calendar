# 년·월 옆 근무설정 표시 버튼: 글자·색, 누르면 근무설정 창, 폰 폭별 한 줄 유지 (루트 앱판 기준)
import os, tempfile
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
NAME = {'BOTH': '3조·4조', '3SHIFT': '3조3', '4SHIFT': '4조3'}
FIT = """()=>{const bar=document.querySelector('.month-bar').getBoundingClientRect();
const e=['#prevBtn','#monthPickerBtn','#viewChip','#nextBtn'].map(q=>document.querySelector(q).getBoundingClientRect());
return e.every((r,i)=>!i||r.left>=e[i-1].right-0.5) && e[0].left>=bar.left && e[3].right<=bar.right+0.5
 && document.querySelector('#monthDisplay').getClientRects().length===1 && document.documentElement.scrollWidth<=innerWidth+1}"""
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (320, 360, 412, 1100):
        pg = b.new_page(viewport={'width': w, 'height': 800}, service_workers='block')
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('file://' + ROOT + '/index.html')
        pg.evaluate("currentDate = new Date(2026, 11, 1); renderCalendar()")
        colors = set()
        for mode, name in NAME.items():
            for team in ('ALL', 'B', 'D'):
                if mode == '3SHIFT' and team == 'D':
                    continue
                pg.click('#viewChip')
                assert pg.is_visible('#settingsModal'), '근무설정 창이 안 열림'
                pg.click(f'.mode-btn[data-mode="{mode}"]')
                pg.click(f'.filter-btn[data-team="{team}"]')
                pg.click('#closeSettingsBtn')
                want = name if team == 'ALL' else f'{name} · {team}조'
                assert pg.inner_text('#viewChip') == want, (pg.inner_text('#viewChip'), want)
                assert pg.evaluate(FIT), f'{w}px {want} 넘침'
            colors.add(pg.evaluate("getComputedStyle(viewChip).backgroundColor"))
        assert len(colors) == 3, colors
        # 4조 D조를 보다가 3조만으로 바꾸면 전체 조로 돌아감
        pg.evaluate("document.querySelector('[data-mode=\"3SHIFT\"]').click()")
        assert pg.inner_text('#viewChip') == '3조3'
        # 가장 긴 글자로 새로 열어도 유지
        pg.evaluate("document.querySelector('[data-mode=\"BOTH\"]').click(); document.querySelector('[data-team=\"B\"]').click()")
        pg.reload()
        assert pg.inner_text('#viewChip') == '3조·4조 · B조'
        pg.screenshot(path=f'{OUT}viewchip_{w}.png')
        print(w, 'OK')
        pg.close()
    b.close()
assert not errs, errs
print('년·월 옆 근무설정 표시 점검 통과')
