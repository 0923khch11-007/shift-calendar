# 날짜 창 윗부분: 근무설정에서 고른 근무제·조만 보이는지, 다른 조로 저장된 연차·잔업이 그대로인지 (루트 앱판 기준)
import json, os, tempfile
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
S = '2026-12-29'
KEY = 'cosmo_unified_memo_v2_'
SET = "([m,t,p])=>{viewMode=m;currentTeam=t;pinnedTeam=p||'NONE';currentDate=new Date(2026,11,1);renderCalendar()}"
OPEN = "(s)=>{const d=parseDateStr(s);openMemoModal(d,s)}"
VIEW = """()=>{const v=e=>e.offsetParent!==null;
return {chips:[...document.querySelectorAll('#myTeamRow .team-chip')].filter(v).map(c=>c.dataset.team+(c.classList.contains('active')?'*':'')).join(''),
 lines:[...document.querySelectorAll('.my-shift-line')].map(e=>e.innerText.replace(/\\s+/g,' ').trim()),
 all:v(modalSchedulePreview)?[...modalSchedulePreview.children].map(e=>e.textContent.slice(0,7)):[]}}"""
FIT = "()=>[...document.querySelectorAll('#myShiftCard *')].every(e=>e.getBoundingClientRect().right<=myShiftCard.getBoundingClientRect().right)"
A3, A4 = '전체 · 3조', '전체 · 4조'
PM, NI = '오후 14:00~22:00', '야간 22:00~06:00'
CASES = [  # 근무형태, 조, 내 조 강조 → 조 버튼, 근무 줄, 전체 줄
    ('BOTH', 'B', '', 'AB*CD', [f'3조 3교대 {PM}', f'4조 3교대 {NI}'], [A3, A4]),
    ('BOTH', 'ALL', '', 'ABCD', [], [A3, A4]),
    ('3SHIFT', 'B', '', '', [f'3조 3교대 · B조 {PM}'], []),
    ('4SHIFT', 'A', '', '', [f'4조 3교대 · A조 {PM}'], []),
    ('4SHIFT', 'D', '', '', ['4조 3교대 · D조 휴무'], []),
    ('3SHIFT', 'ALL', '', 'ABC', [], [A3]),
    ('3SHIFT', 'ALL', 'B', 'AB*C', [f'3조 3교대 {PM}'], [A3]),
    ('3SHIFT', 'ALL', 'D', 'ABC', [], [A3]),
    ('4SHIFT', 'ALL', 'B', 'AB*CD', [f'4조 3교대 {NI}'], [A4]),
]
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    c = b.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2, is_mobile=True, has_touch=True,
                      timezone_id='Asia/Seoul', service_workers='block')
    pg = c.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + ROOT + '/index.html')
    def view(m, t, pin='', day=S):
        pg.evaluate(SET, [m, t, pin]); pg.evaluate(OPEN, day)
        return pg.evaluate(VIEW)
    saved = lambda day=S: json.loads(pg.evaluate("k=>localStorage.getItem(k)", KEY + day) or 'null')
    put = lambda rec, day=S: pg.evaluate("([k,v])=>localStorage.setItem(k,v)", [KEY + day, json.dumps(rec)])
    for m, t, pin, chips, lines, al in CASES:
        got = view(m, t, pin)
        assert got == {'chips': chips, 'lines': lines, 'all': al}, (m, t, pin, got)
        if (m, t) in (('BOTH', 'B'), ('3SHIFT', 'B'), ('4SHIFT', 'A')) or (m, pin) == ('3SHIFT', 'B'):
            pg.wait_for_timeout(300); pg.screenshot(path=f'{OUT}dayteam_{m}_{t}.png')
        pg.click('#closeMemoBtn')
    # 한 조만 고른 상태: 조를 누르지 않아도 그 조로 저장
    view('3SHIFT', 'B'); pg.click('#attRow [data-att=ot]'); pg.click('#otFrontRow [data-h="1"]'); pg.click('#otBackRow [data-h="2"]')
    msg = pg.inner_text('#attMsg')
    assert '3조: 오후' in msg and '4조:' not in msg, msg
    for w in (320, 360, 412):
        pg.set_viewport_size({'width': w, 'height': 800}); assert pg.evaluate(FIT), f'{w}px 넘침'
    pg.click('#saveMemoBtn'); assert saved()['team'] == 'B' and saved()['ot']['h'] == 3, saved()
    # B조로 저장한 날을 A조로 볼 때: 조 버튼과 안내가 나오고, 메모만 고쳐 저장해도 B조 기록 그대로
    got = view('3SHIFT', 'A'); assert got['chips'] == 'AB*C' and 'B조로 저장한' in pg.inner_text('#myShiftLines'), got
    pg.wait_for_timeout(300); pg.screenshot(path=OUT + 'dayteam_other.png')
    pg.fill('#memoInput', '점검'); pg.click('#saveMemoBtn')
    assert saved()['team'] == 'B' and saved()['ot']['h'] == 3 and saved()['text'] == '점검', saved()
    # D조 기록을 3조만 보기에서 열어도 D조 그대로
    day = '2026-12-28'
    put({'cat': 'general', 'text': '', 'team': 'D', 'leave': 'full'}, day)
    got = view('3SHIFT', 'B', day=day); assert got['chips'] == 'ABCD*' and got['lines'][0].startswith('4조 3교대'), got
    pg.click('#closeMemoBtn')
    # 3조 휴무·4조 근무인 날: 새 연차는 막고, 이미 저장된 연차는 메모를 고쳐 저장 가능
    off = pg.evaluate("()=>{for(let d=1;d<=31;d++){const x=new Date(2026,11,d),i=getDayAllInfo(x,undefined,true);if(i.s3.shifts.B.isOff&&!i.s4.shifts.B.isOff)return formatDateStr(x)}}")
    view('3SHIFT', 'B', day=off); pg.click('#attRow [data-att=full]'); pg.click('#saveMemoBtn')
    assert '휴무라' in pg.inner_text('#attMsg') and saved(off) is None; pg.click('#closeMemoBtn'); pg.click('#memoAskDropBtn')
    put({'cat': 'general', 'text': '', 'team': 'B', 'leave': 'full'}, off)
    view('3SHIFT', 'B', day=off); pg.fill('#memoInput', '글'); pg.click('#saveMemoBtn')
    assert saved(off)['text'] == '글' and saved(off)['leave'] == 'full', saved(off)
    b.close()
assert not errs, errs
print('날짜 창 근무설정 맞춤 점검 통과')
