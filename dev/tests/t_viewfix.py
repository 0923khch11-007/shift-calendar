# 근무설정과 화면 맞춤(이 날 근무·오늘 근무 표시·연차 합계), 저장 전 확인, 메모 글자 그대로, 뒤로가기 (루트 앱판 기준)
import json, os, tempfile
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
KEY = 'cosmo_unified_memo_v2_'
SET = "([m,t,p])=>{viewMode=m;currentTeam=t;pinnedTeam=p||'NONE';currentDate=new Date(2026,11,1);renderCalendar()}"
SHOWN = """()=>[...document.querySelectorAll('#restSetting button')].filter(e=>e.offsetParent)
 .map(e=>(e.dataset.rest||e.dataset.wteam||'범위'+e.dataset.scope)+(e.classList.contains('active')?'*':'')).join(' ')"""
bad = []
def check(name, got, want=True):
    if got != want: bad.append(name); print('X', name, got, '!=', want)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    c = b.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2, is_mobile=True, has_touch=True,
                      timezone_id='Asia/Seoul', service_workers='block')
    g = c.new_page(); g.on('pageerror', lambda e: bad.append(str(e)))
    g.clock.install(time='2026-12-24T03:00:00Z')
    g.goto('about:blank'); g.goto('file://' + ROOT + '/index.html')
    view = lambda *a: g.evaluate(SET, list(a))
    def op(d): g.evaluate("s=>openMemoModal(parseDateStr(s),s)", d); g.clock.run_for(50)
    rest = lambda: g.evaluate("()=>restDays")
    setrest = lambda v: g.evaluate("v=>{restDays=v;saveRestDays();renderCalendar()}", v)
    put = lambda d, r: g.evaluate("([k,v])=>localStorage.setItem(k,v)", [KEY + d, json.dumps(r)])
    on = lambda i: g.evaluate("i=>document.getElementById(i).classList.contains('active')", i)
    save = lambda: (g.click('#saveMemoBtn'), g.wait_for_timeout(60))
    cell = lambda n: g.evaluate("n=>[...document.querySelectorAll('.day-cell:not(.other-month)')][n-1].innerText", n)
    # 1) 4조만: 토·일은 지정 칸 없음, 저장된 3조 특근 지정은 그대로 / 공휴일은 특근이 기본
    setrest({'2026-12-20': 'work:B'}); view('4SHIFT', 'B')
    check('4조만 일요일 특근 표시 없음', '⚡' in cell(20), False)
    op('2026-12-20'); check('4조만 일요일 칸 숨김', g.evaluate(SHOWN), ''); g.fill('#memoInput', 'x'); save()
    check('3조 지정 유지', rest(), {'2026-12-20': 'work:B'}); setrest({})
    op('2026-12-25'); check('4조만 성탄절', g.evaluate(SHOWN), 'work* off')
    g.click('[data-rest=off]'); check('휴무 선택', g.evaluate(SHOWN), 'work off* reset'); save(); check('휴무 저장', rest(), {'2026-12-25': 'off'})
    op('2026-12-25'); g.click('[data-rest=work]'); check('다시 특근', g.evaluate(SHOWN), 'work* off reset'); save(); check('특근 복귀', rest(), {})
    # 주말 공휴일(2027-10-03 일요일 개천절): 4조만에서 특근 → 휴무 → 특근
    op('2027-10-03'); check('일요일 공휴일', g.evaluate(SHOWN), 'work* off'); g.click('[data-rest=off]'); save(); check('일요일 공휴일 휴무', rest(), {'2027-10-03': 'off'}); setrest({})
    setrest({'2027-10-03': 'work:A'}); op('2027-10-03'); g.click('[data-rest=off]'); g.click('[data-rest=work]'); save(); check('3조 지정 유지(공휴일)', rest(), {'2027-10-03': 'work:A'}); setrest({})
    # 2) 3조만·4조만: 고른 근무제·조에 자동 적용
    view('3SHIFT', 'B'); op('2026-12-29'); g.click('[data-rest=off]'); check('3조만 평일', g.evaluate(SHOWN), 'normal work off* reset'); save(); check('3조만 저장', rest(), {'2026-12-29': 'doff:3'}); setrest({})
    op('2026-12-20'); g.click('[data-rest=work]'); check('3조 B 일요일', g.evaluate(SHOWN), 'work* off reset'); save(); check('B조 특근', rest(), {'2026-12-20': 'work:B'})
    check('달력 표시', '오전' in cell(20) or '야간' in cell(20) or '오후' in cell(20)); setrest({})
    view('4SHIFT', 'ALL'); op('2026-12-29'); g.click('[data-rest=work]'); save(); check('4조만 저장', rest(), {'2026-12-29': 'dwork:4'}); setrest({})
    view('3SHIFT', 'ALL'); op('2026-12-20'); g.click('[data-rest=work]'); check('3조 전체 조는 직접 고름', g.evaluate(SHOWN), 'work* off reset A B C'); g.click('#closeMemoBtn')
    g.wait_for_timeout(60); check('조를 안 골랐으면 안 물어봄', on('memoModal'), False)
    view('BOTH', 'B'); op('2026-12-29'); g.click('[data-rest=off]'); check('동시 비교 그대로', g.evaluate(SHOWN), 'normal work off* 범위* 범위3 범위4 reset'); save(); check('모두 저장', rest(), {'2026-12-29': 'doff'})
    view('3SHIFT', 'B'); op('2026-12-29'); check('다르게 저장된 날은 버튼 보임', '범위*' in g.evaluate(SHOWN)); save(); check('기록 그대로', rest(), {'2026-12-29': 'doff'})
    setrest({'2026-12-20': 'work:AC'}); op('2026-12-20'); check('다른 조 특근 보임', 'A* B C*' in g.evaluate(SHOWN)); save(); check('다른 조 특근 유지', rest(), {'2026-12-20': 'work:AC'}); setrest({})
    # 3) 오늘 근무 표시와 강조
    mine = "()=>[...document.querySelectorAll('.hero-line')].map(l=>[...l.querySelectorAll('.mine b')].map(e=>e.textContent).join('')).join('/')"
    for a, w in ((('3SHIFT','B','A'),'B/'), (('4SHIFT','B'),'/B'), (('BOTH','B'),'B/B'), (('BOTH','ALL','A'),'A/A'), (('3SHIFT','ALL','D'),'/'), (('BOTH','ALL','D'),'/D'), (('BOTH','ALL'),'/')):
        view(*a); check(f'오늘 근무 {a}', g.evaluate(mine), w)
    view('3SHIFT', 'ALL', 'D'); check('흐려짐 없음', g.evaluate("()=>document.querySelectorAll('.dimmed-team').length"), 0)
    # 4) 연차: 내 조만
    for d, t in (('2026-12-28','A'), ('2026-12-29','B'), ('2026-12-30','B')): put(d, {'cat':'general','text':'','team':t,'leave':'full'})
    card = "()=>document.querySelector('.leave-card').textContent"
    view('3SHIFT', 'B'); t = g.evaluate(card); check('B조 2일', '사용 2일' in t and 'B조' in t and '다른 조로 저장한 연차 1일' in t)
    check('안내 줄도 B조만', g.evaluate("()=>summaryBody.innerText.includes('B조 연차 2일') && !summaryBody.innerText.includes('A조·B조')"))
    view('BOTH', 'ALL'); check('조를 안 고르면 모두', '사용 3일' in g.evaluate(card))
    view('3SHIFT', 'B'); op('2026-12-30'); check('날짜 창 연차 합계', '사용 2일' in g.inner_text('#attMsg')); g.click('#closeMemoBtn'); g.wait_for_timeout(60)
    # 5) 저장 전 확인
    D = '2026-12-22'; rec = lambda: json.loads(g.evaluate("k=>localStorage.getItem(k)", KEY + D) or 'null')
    op(D); g.click('#closeMemoBtn'); check('안 바꿨으면 바로 닫힘', on('memoModal') or on('memoAskModal'), False); g.wait_for_timeout(60)
    op(D); g.fill('#memoInput', 'A<B 비교 & "따옴표"'); g.touchscreen.tap(200, 6); check('바깥 → 물어봄', on('memoAskModal') and on('memoModal'))
    g.clock.run_for(300); g.screenshot(path=OUT + 'ask.png')
    g.click('#memoAskBackBtn'); check('계속 쓰기', on('memoModal') and g.input_value('#memoInput').startswith('A<B'))
    g.click('#memoXBtn'); g.click('#memoAskSaveBtn'); g.wait_for_timeout(60); check('저장하고 닫힘', (on('memoModal'), rec()['text']), (False, 'A<B 비교 & "따옴표"'))
    # 6) 글자 그대로
    check('메모 그대로', 'A<B 비교 & "따옴표"' in cell(22))
    op(D); g.click('#attRow [data-att=ot]'); g.click('#closeMemoBtn'); g.click('#memoAskSaveBtn'); check('저장 안 되면 창 유지', on('memoModal') and '골라' in g.inner_text('#attMsg'))
    g.click('#closeMemoBtn'); g.click('#memoAskDropBtn'); g.wait_for_timeout(60); check('버리고 닫기', (on('memoModal'), 'ot' in rec()), (False, False))
    # 7) 뒤로가기: 창만 닫힘, 창이 없으면 원래대로 나감
    back = lambda: (g.evaluate("()=>{history.back()}"), g.wait_for_timeout(120))
    home = lambda: g.url.startswith('file:')
    for btn, m in (('openSummaryBtn','summaryModal'), ('openAnnualBtn','annualModal'), ('helpBtn','helpModal'), ('settingsBtn','settingsModal')):
        g.click('#' + btn); g.wait_for_timeout(60); check(m + ' 열림', on(m)); back(); check(m + ' 뒤로가기', (on(m), home()), (False, True))
        g.click('#' + btn); g.wait_for_timeout(60); g.evaluate("m=>document.querySelector('#'+m+' .btn-close-foot').click()", m); g.wait_for_timeout(120)
        check(m + ' 닫기 뒤 기록 정리', g.evaluate("()=>!(history.state&&history.state.shiftModal)"))
    op(D); g.wait_for_timeout(60); g.fill('#memoInput', '새 메모'); back(); check('뒤로가기 → 물어봄', (on('memoAskModal'), on('memoModal'), home()), (True, True, True))
    back(); check('한 번 더 → 쓰던 창', (on('memoAskModal'), on('memoModal'), home()), (False, True, True))
    g.click('#closeMemoBtn'); g.click('#memoAskDropBtn'); g.wait_for_timeout(120)
    g.go_back(); check('창이 없으면 나감', home(), False)
    b.close()
print('결과:', bad or '문제 없음')
raise SystemExit(bool(bad))
