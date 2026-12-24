# 앞잔업·뒷잔업: 세 근무 × 앞·뒤 × 1~6시간 계산, 화면 저장, 예전 기록 합계 유지
import os, subprocess, time, tempfile, json
from playwright.sync_api import sync_playwright
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
FIND = "(c)=>{for(let d=1;d<=365;d++){const dt=new Date(2027,0,d);const i=getDayAllInfo(dt,undefined,true);const a=i.s3.shifts.A,b=i.s4.shifts.A;if(eval(c))return formatDateStr(dt)}return null}"
OPEN = "(s)=>{const d=parseDateStr(s);currentDate=new Date(d.getFullYear(),d.getMonth(),1);renderCalendar();document.querySelectorAll('#calendarBody .day-cell')[new Date(d.getFullYear(),d.getMonth(),1).getDay()+d.getDate()-1].click()}"
KEY = 'cosmo_unified_memo_v2_'
bad = []
def ok(name, got, want):
    if got != want: bad.append(name)
    print('  ' if got == want else '✗ ', name, got, '' if got == want else f'(기대 {want})')
srv = subprocess.Popen(['python3', '-m', 'http.server', '8787', '-d', DEV], stdout=-3, stderr=-3); time.sleep(1)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        c = br.new_context(timezone_id='Asia/Seoul', viewport={'width': 360, 'height': 800}, is_mobile=True, has_touch=True, device_scale_factor=2)
        g = c.new_page(); g.on('pageerror', lambda e: bad.append('JS ' + str(e)))
        g.goto('http://localhost:8787/%EA%B5%90%EB%8C%80%EA%B7%BC%EB%AC%B4.html')
        g.evaluate("localStorage.setItem('cosmo_unified_pinnedTeam','A')"); g.reload(); g.wait_for_timeout(500)
        # 1) 계산 (기대값은 분 단위로 따로 셈)
        for t, st in (('morning', 6), ('afternoon', 14), ('night', 22)):
            for pos in 'fb':
                for h in range(1, 7):
                    a = st - h if pos == 'f' else st + 8
                    n = sum(1 for m in range(a * 60, (a + h) * 60) if (m % 1440) >= 1320 or (m % 1440) < 360) / 60
                    for hol in (False, True):
                        got = g.evaluate("([t,o,f,b])=>{const x=calcOvertime({type:t,isOvertime:o},{h:f+b,f,b});return [x.nightH,x.paid]}", [t, hol, h if pos == 'f' else 0, h if pos == 'b' else 0])
                        want = [n, h * (2 if hol else 1.5) + n * .5]
                        if got != want: ok(f'{t} {pos} {h}h 특근{hol}', got, want)
        print('계산 72가지 확인')
        N = "&&!a.isOvertime&&!b.isOvertime&&!a.isOff&&!b.isOff&&"
        D = {t: g.evaluate(FIND, f"a.type==='{t}'{N}b.type==='{t}'") for t in ('morning', 'afternoon', 'night')}
        D['mix'] = g.evaluate(FIND, f"a.type==='morning'{N}b.type==='night'"); print(D)
        extra = "(s)=>{const i=getDayAllInfo(parseDateStr(s));return ['s3','s4'].map(k=>{const e=i[k].shifts.A.extra;return e?[e.h,e.nightH,e.paid]:null})}"
        # 2) 화면에서 고르고 저장
        def put(day, f, b, name):
            g.evaluate(OPEN, day)
            if 'active' not in g.get_attribute('[data-att=ot]', 'class'): g.click('[data-att=ot]')
            for r, v in (('#otFrontRow', f), ('#otBackRow', b)):
                if v: g.click(f'{r} [data-h="{v}"]')
            print('   ', g.inner_text('#otTimeF'), '|', g.inner_text('#otTimeB')); g.wait_for_timeout(200)
            g.locator('#memoModal .modal-content').screenshot(path=OUT + f'ots_{name}.png')
            g.click('#saveMemoBtn')
        put(D['afternoon'], 4, 0, 'aft_f'); ok('오후 앞4', g.evaluate(extra, D['afternoon']), [[4, 0, 6], [4, 0, 6]])
        put(D['morning'], 4, 0, 'mor_f'); ok('오전 앞4', g.evaluate(extra, D['morning']), [[4, 4, 8], [4, 4, 8]])
        put(D['night'], 2, 2, 'nig_fb'); ok('야간 앞2뒤2', g.evaluate(extra, D['night']), [[4, 0, 6], [4, 0, 6]])
        put(D['mix'], 4, 0, 'mix'); ok('3조오전/4조야간 앞4', g.evaluate(extra, D['mix']), [[4, 4, 8], [4, 0, 6]])
        put(D['afternoon'], 0, 2, 'aft_fb'); ok('오후 앞4에 뒤2 추가', g.evaluate(extra, D['afternoon']), [[6, 2, 10], [6, 2, 10]])
        ok('저장 값', json.loads(g.evaluate("k=>localStorage.getItem(k)", KEY + D['afternoon']))['ot'], {'h': 6, 'when': 'split', 'f': 4, 'b': 2})
        g.screenshot(path=OUT + 'ots_cal.png', full_page=True)
        ov = g.evaluate("()=>[...document.querySelectorAll('.memo-badge.cat-otx')].map(e=>[e.innerText,e.scrollWidth>e.clientWidth])"); print('   달력(글자, 잘림):', ov); ok('달력 글자 안 잘림', any(x[1] for x in ov), False)
        # 3) 고르지 않으면 저장 안 됨 / 다시 누르면 해제
        g.evaluate("localStorage.removeItem('%s')" % (KEY + D['morning'])); g.evaluate(OPEN, D['morning']); g.click('[data-att=ot]')
        g.click('#otFrontRow [data-h="3"]'); g.click('#otFrontRow [data-h="3"]'); g.click('#saveMemoBtn')
        ok('선택 없이 저장 막힘', [g.evaluate("k=>localStorage.getItem(k)", KEY + D['morning']), g.is_visible('#memoModal'), 'error' in g.get_attribute('#attMsg', 'class')], [None, True, True])
        g.click('#closeMemoBtn'); g.click('#memoAskDropBtn')
        # 4) 예전 기록: 계산 유지, 메모만 고쳐 저장해도 유지
        for t, w, want in (('morning', 'auto', 6), ('afternoon', 'auto', 8), ('night', 'auto', 6), ('afternoon', 'day', 6), ('afternoon', 'night', 8), ('morning', 'night', 8), ('morning', 'day', 6), ('night', 'night', 8), ('mix', 'night', 8), ('mix', 'auto', 6)):
            g.evaluate("([k,w])=>localStorage.setItem(k,JSON.stringify({cat:'general',text:'',team:'A',ot:{h:4,when:w}}))", [KEY + D[t], w])
            b4 = [x[2] for x in g.evaluate(extra, D[t])]
            g.evaluate(OPEN, D[t]); g.fill('#memoInput', '메모'); g.click('#saveMemoBtn')
            ok(f'예전 {t} {w}', [b4, [x[2] for x in g.evaluate(extra, D[t])]], [[want, want]] * 2)
        g.evaluate("([k])=>localStorage.setItem(k,JSON.stringify({cat:'general',text:'',team:'A',ot:{h:4,when:'day'}}))", [KEY + D['afternoon']])
        g.evaluate(OPEN, D['afternoon']); print('   예전 낮 기록 안내:', g.inner_text('#attMsg').split('\n')[-1])
        g.click('#otFrontRow [data-h="4"]'); g.click('#saveMemoBtn')
        ok('예전 낮 → 앞4로 바꿈', json.loads(g.evaluate("k=>localStorage.getItem(k)", KEY + D['afternoon']))['ot'], {'h': 4, 'when': 'split', 'f': 4, 'b': 0})
        g.evaluate("document.documentElement.setAttribute('data-screen','night')"); g.evaluate(OPEN, D['mix']); g.wait_for_timeout(200)
        g.locator('#memoModal .modal-content').screenshot(path=OUT + 'ots_nightmode.png')
        br.close()
finally:
    srv.kill()
print('결과:', '모두 통과' if not bad else f'실패 {bad}')
raise SystemExit(bool(bad))
