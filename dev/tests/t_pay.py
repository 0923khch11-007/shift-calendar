# 월급 계산 점검(세전만): 세전 합계, 공제·세후 표시 없음, 예전 입력값 호환, 저장·다시 열기, 좁은 폰 넘침
import os, tempfile, subprocess, time
from playwright.sync_api import sync_playwright
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
srv = subprocess.Popen(['python3','-m','http.server','8797','-d',DEV], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
bad = []
def check(name, ok, info=''):
    print('OK ' if ok else '문제', name, info)
    if not ok: bad.append(name)
URL = 'http://localhost:8797/%EA%B5%90%EB%8C%80%EA%B7%BC%EB%AC%B4.html'
GO = "([y,m])=>{currentDate=new Date(y,m,1);renderCalendar()}"
CELL = "(k)=>[...document.querySelectorAll('.pay-table tr')].filter(r=>r.cells[0].textContent.startsWith(k)).map(r=>[...r.cells].slice(1).map(c=>c.firstChild.textContent))[0]"
TXT = "()=>document.getElementById('payResult').innerText"
try:
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        for w in (412, 360, 320):
            c = br.new_context(timezone_id='Asia/Seoul', viewport={'width':w,'height':780}, is_mobile=True, has_touch=True, device_scale_factor=2)
            pg = c.new_page(); pg.on('pageerror', lambda e: bad.append(f'JS {e}'))
            pg.goto(URL); pg.wait_for_timeout(500)
            pg.evaluate("""()=>{pinnedTeam='A';localStorage.setItem('cosmo_unified_pinnedTeam','A');viewMode='BOTH';localStorage.setItem('cosmo_unified_viewMode','BOTH');
                payInfo={fam:3,kid:1,union:2,np:300000};localStorage.setItem('cosmo_unified_memo_v2_2027-01-14',JSON.stringify({cat:'general',text:'',team:'A',ot:{h:4,when:'split',f:4,b:0}}))}""")
            pg.evaluate(GO, [2027,0]); pg.click('#openSummaryBtn'); pg.wait_for_timeout(300)
            check(f'{w} 넣기 전에는 결과 없음', pg.evaluate(TXT) == '')
            pg.fill('#payBase','2200000'); check(f'{w} 시급 안내', '통상시급' in pg.evaluate(TXT))
            pg.fill('#wageInput','22500'); pg.fill('#payAllow','210000')
            g = pg.evaluate(CELL, '세전'); check(f'{w} 세전', g == ['5,155,000','5,065,000'], g)
            txt = pg.evaluate("()=>document.getElementById('payCard').innerText"); left = [x for x in ('공제','세후','국민연금','소득세','조합비') if x in txt]
            check(f'{w} 공제·세후 없음', not left, left)
            check(f'{w} 상여금 줄 없음', pg.evaluate(CELL,'상여금') is None)
            over = pg.evaluate("()=>{const c=document.getElementById('payCard'),r=c.getBoundingClientRect();return [...c.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>r.right-1).length+(c.scrollWidth>c.clientWidth?1:0)}")
            check(f'{w} 넘침 없음', over == 0, over)
            check(f'{w} 입력칸 16px', pg.evaluate("()=>[...document.querySelectorAll('#payCard input')].every(e=>parseFloat(getComputedStyle(e).fontSize)>=16)"))
            pg.locator('#summaryModal .modal-content').evaluate("e=>e.scrollTop=0"); pg.screenshot(path=OUT+f'pay_{w}_1.png')
            pg.evaluate("()=>document.querySelector('.pay-table').scrollIntoView()"); pg.screenshot(path=OUT+f'pay_{w}_2.png')
            if w != 412: c.close(); continue
            pg.evaluate(GO,[2026,11]); check('12월 근무분은 1월 지급', '1월 10일 지급' in pg.evaluate(TXT))
            pg.evaluate("()=>{viewMode='3SHIFT';renderCalendar()}"); check('3조만 보기', len(pg.evaluate(CELL,'세전')) == 1)
            pg.evaluate("()=>{pinnedTeam='D';renderCalendar()}"); check('3조 보기 + D조 안내', 'D조는' in pg.evaluate(TXT))
            pg.evaluate("()=>{pinnedTeam='NONE';renderCalendar()}"); check('내 조 없음 안내', '내 조를 고르면' in pg.evaluate(TXT))
            pg.goto(URL); pg.wait_for_timeout(400); pg.evaluate(GO,[2027,0])
            check('다시 열어도 유지', pg.input_value('#payBase') == '2,200,000' and pg.input_value('#payAllow') == '210,000' and pg.evaluate(CELL,'세전') == ['5,155,000','5,065,000'])
            pg.evaluate("()=>{document.documentElement.dataset.screen='night'}"); pg.click('#openSummaryBtn'); pg.evaluate("()=>document.querySelector('.pay-table').scrollIntoView()"); pg.wait_for_timeout(400); pg.screenshot(path=OUT+'pay_night.png')
            pg.evaluate("()=>document.querySelector('#summaryModal .modal-content').scrollTop=0"); c.close()
        br.close()
finally: srv.kill()
print('결과:', '문제 ' + ' / '.join(bad) if bad else '모두 통과')
