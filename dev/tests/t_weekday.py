# 평일 특근·휴무 지정 점검: 선택 칸, 적용 근무제(모두·3조만·4조만), 집계·월급, 원래대로, 저장, 공휴일 창은 그대로
import os, tempfile, subprocess, time
from playwright.sync_api import sync_playwright
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
srv = subprocess.Popen(['python3','-m','http.server','8798','-d',DEV], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
bad = []
def check(name, ok, info=''):
    print('OK ' if ok else '문제', name, info)
    if not ok: bad.append(name)
URL = 'http://localhost:8798/%EA%B5%90%EB%8C%80%EA%B7%BC%EB%AC%B4.html'
GO = "([y,m])=>{currentDate=new Date(y,m,1);renderCalendar()}"
CLICK = "([y,m,d])=>{document.querySelectorAll('#calendarBody .day-cell')[new Date(y,m,1).getDay()+d-1].click()}"
DAY = "(s)=>{const i=getDayAllInfo(parseDateStr(s));const f=(ts,m)=>ts.map(t=>m[t].isOff?'휴':m[t].isOvertime?'특':'일').join('');return f(TEAMS_3,i.s3.shifts)+'/'+f(TEAMS_4,i.s4.shifts)}"
ST = "([y,m])=>{const r=calculateMonthlyStats(y,m);const f=o=>Object.keys(o).filter(k=>k!=='AVG').map(t=>[o[t].workDays,o[t].otCount]);return [f(r.stats3),f(r.stats4)]}"
CHIPS = "()=>[...document.querySelectorAll('#restSetting button')].filter(c=>c.offsetParent).map(c=>c.innerText.trim()+(c.classList.contains('active')?'●':'')).join('|')"
LABEL = "([y,m,d])=>document.querySelectorAll('#calendarBody .day-cell')[new Date(y,m,1).getDay()+d-1].querySelector('.holiday-name')?.textContent||''"
SAVED = "()=>localStorage.getItem('cosmo_unified_restDays')"
S, D, M = '2027-01-13', [2027,0,13], [2027,0]   # 평범한 수요일
def add(a, b, sign=1): return [[[x[0]+sign*y[0], x[1]+sign*y[1]] for x, y in zip(p, q)] for p, q in zip(a, b)]
try:
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        c = br.new_context(timezone_id='Asia/Seoul', viewport={'width':412,'height':915}, is_mobile=True, has_touch=True, device_scale_factor=2)
        pg = c.new_page(); pg.on('pageerror', lambda e: bad.append(f'JS {e}'))
        pg.goto(URL); pg.wait_for_timeout(500); pg.evaluate(GO, M)
        base, st0 = pg.evaluate(DAY, S), pg.evaluate(ST, M); t4 = base.split('/')[1]
        def pick(*sel, save=True):
            pg.evaluate(CLICK, D)
            for x in sel: pg.click(x)
            if save: pg.click('#saveMemoBtn')
        W, O, R, N = [f'#restChoiceRow [data-rest={k}]' for k in ('work','off','reset','normal')]
        SC = lambda v: f'#dayScopeRow [data-scope="{v}"]'
        def expect(name, day, label, saved):
            got = (pg.evaluate(DAY, S), pg.evaluate(LABEL, D), pg.evaluate(SAVED) or '{}')
            check(name, got == (day, label, saved), got)
            # 집계가 그날 바뀐 만큼만 달라졌는지
            v = lambda s: [[[0 if ch=='휴' else 1, 1 if ch=='특' else 0] for ch in half] for half in s.split('/')]
            want = add(st0, add(v(day), v(base), -1))
            check(f'{name} 집계', pg.evaluate(ST, M) == want)
        pg.evaluate(CLICK, D); check('처음 선택 칸', pg.evaluate(CHIPS) == '평일 근무●|⚡ 특근|🏖️ 휴무', pg.evaluate(CHIPS)); pg.click('#saveMemoBtn')
        expect('그냥 저장하면 그대로', base, '', '{}')
        pick(W, save=False); check('특근 누름', pg.evaluate(CHIPS) == '평일 근무|⚡ 특근●|🏖️ 휴무|3조·4조●|3조만|4조만|↺ 원래대로 (달력 기본값)', pg.evaluate(CHIPS))
        pg.wait_for_timeout(300); pg.screenshot(path=OUT+'wd_modal.png'); pg.click('#closeMemoBtn'); pg.click('#memoAskDropBtn'); expect('닫기는 저장 안 함', base, '', '{}')
        w4, o4 = t4.replace('일','특'), '휴'*4
        pick(W); expect('특근 모두', '특특특/'+w4, '⚡ 특근', '{"%s":"dwork"}' % S)
        pick(SC(3)); expect('특근 3조만', '특특특/'+t4, '⚡ 특근 3조', '{"%s":"dwork:3"}' % S)
        pick(SC(4)); expect('특근 4조만', '일일일/'+w4, '⚡ 특근 4조', '{"%s":"dwork:4"}' % S)
        pick(O); expect('휴무로(4조만 유지)', '일일일/'+o4, '🏖️ 휴무 4조', '{"%s":"doff:4"}' % S)
        pick(SC(3)); expect('휴무 3조만', '휴휴휴/'+t4, '🏖️ 휴무 3조', '{"%s":"doff:3"}' % S)
        pick(SC('')); expect('휴무 모두', '휴휴휴/'+o4, '🏖️ 휴무', '{"%s":"doff"}' % S)
        pg.evaluate(CLICK, D); check('다시 열면 선택 유지', '휴무●' in pg.evaluate(CHIPS) and '3조·4조●' in pg.evaluate(CHIPS)); pg.click('#closeMemoBtn')
        check('집계 안내', '평일을 직접 바꾼 날: 휴무 1일' in pg.evaluate("()=>document.getElementById('summaryBody').textContent"))
        pg.click('#openAnnualBtn') if pg.query_selector('#openAnnualBtn') else pg.evaluate("()=>renderAnnualComparison()")
        pg.evaluate("()=>{annualYearSelect.value='2027';renderAnnualComparison()}"); check('연간 안내', '평일을 직접 바꾼 날 휴무 1일' in pg.evaluate("()=>annualModalBody.textContent"))
        pg.reload(); pg.wait_for_timeout(400); pg.evaluate(GO, M); expect('다시 켜도 유지', '휴휴휴/'+o4, '🏖️ 휴무', '{"%s":"doff"}' % S)
        pick(R); expect('원래대로', base, '', '{}')
        pick(W); pick(N); expect('평일 근무로', base, '', '{}')
        # 월급·잔업: 특근 날 잔업은 2배
        pg.evaluate("()=>{pinnedTeam='A';payInfo={base:2000000};hourlyWage=10000;renderCalendar()}")
        PAY = "()=>{const r=calculateMonthlyStats(2027,0);return [r.stats3.A.totalAllowancePay,r.stats4.A.totalAllowancePay,document.getElementById('payResult').innerText]}"
        a = pg.evaluate(PAY); pick(W); b = pg.evaluate(PAY)
        check('특근 수당 +12h', b[0]-a[0] == 120000 and b[2] != a[2], b[0]-a[0])
        pg.evaluate(CLICK, D); pg.click('#attRow [data-att=ot]'); pg.click('#otFrontRow [data-h="2"]')
        check('특근 날 잔업 2배', '휴일 8h 초과 2배' in pg.inner_text('#attMsg')); pg.click('#closeMemoBtn'); pg.click('#memoAskDropBtn')
        pick(O, '#attRow [data-att=full]'); check('휴무 날 연차 막음', '휴무라' in pg.inner_text('#attMsg')); pg.click('#closeMemoBtn'); pg.click('#memoAskDropBtn')
        # 예전 값·공휴일로 바뀐 날
        inf = lambda v, d: pg.evaluate("([v,d])=>{restDays={[d]:v};const r=(%s)(d);restDays={};return r}" % DAY, [v, d])
        check('평일의 예전 off·work 값은 무시', inf('off', S) == base and inf('work', S) == base)
        check('공휴일이 된 날의 휴무 지정 유지', inf('doff', '2027-03-01') == '휴휴휴/휴휴휴휴')
        check('공휴일이 된 날의 특근 지정', inf('dwork', '2027-03-01') == inf('', '2027-03-01'))
        # 토·공휴일 창은 예전 그대로
        pg.evaluate("()=>{restDays={};saveRestDays()}"); pg.evaluate(GO, M)
        for d in (16, 1):
            pg.evaluate(CLICK, [2027,0,d]); t = pg.evaluate(CHIPS); check(f'1/{d} 창 그대로', t.replace('●','') == '⚡ 특근 (출근·1.5배)|🏖️ 휴무 (쉬는 부서)', t); pg.click('#closeMemoBtn')
        # 달력·좁은 폰·야간 화면
        pg.evaluate("()=>{pinnedTeam='NONE';restDays={'2027-01-12':'dwork','2027-01-13':'dwork:3','2027-01-14':'doff','2027-01-15':'doff:4'};saveRestDays()}"); pg.evaluate(GO, M)
        for w in (412, 320):
            pg.set_viewport_size({'width':w,'height':780}); pg.wait_for_timeout(200)
            over = pg.evaluate("()=>[...document.querySelectorAll('.day-cell .holiday-name')].filter(e=>e.scrollWidth>e.clientWidth+1||e.getBoundingClientRect().right>e.closest('.day-cell').getBoundingClientRect().right).map(e=>e.textContent)")
            check(f'{w} 달력 표시 넘침 없음', not [x for x in over if '특근' in x or '휴무' in x], over)
            pg.evaluate("()=>window.scrollTo(0,250)"); pg.wait_for_timeout(200); pg.screenshot(path=OUT+f'wd_cal_{w}.png')
            pg.evaluate(CLICK, D); pg.wait_for_timeout(300)
            over = pg.evaluate("()=>[...document.querySelectorAll('#restSetting button')].filter(e=>e.offsetParent&&(e.scrollWidth>e.clientWidth||e.offsetHeight>42)).map(e=>e.innerText)")
            check(f'{w} 버튼 한 줄', not over, over)
            pg.evaluate("w=>{document.documentElement.dataset.screen=w==320?'night':'light'}", w); pg.wait_for_timeout(300); pg.screenshot(path=OUT+f'wd_modal_{w}.png'); pg.click('#closeMemoBtn')
        br.close()
finally: srv.kill()
print('결과:', '문제 ' + ' / '.join(bad) if bad else '모두 통과')
