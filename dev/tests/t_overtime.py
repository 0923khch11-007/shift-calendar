import os, tempfile, subprocess, time
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(DEV)
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')   # 화면 캡처 저장 위치 (저장소 밖)
import asyncio, json
from playwright.async_api import async_playwright
GO="([y,m])=>{currentDate=new Date(y,m,1);renderCalendar();}"
CLICK="(s)=>{const d=parseDateStr(s);currentDate=new Date(d.getFullYear(),d.getMonth(),1);renderCalendar();document.querySelectorAll('#calendarBody .day-cell')[new Date(d.getFullYear(),d.getMonth(),1).getDay()+d.getDate()-1].click()}"
FIND="([cond])=>{for(let d=1;d<=365;d++){const dt=new Date(2027,0,d);const i=getDayAllInfo(dt,undefined,true);const a3=i.s3.shifts.A,a4=i.s4.shifts.A;if(eval(cond))return formatDateStr(dt)}return null}"
ST="([y,m,t])=>{const r=calculateMonthlyStats(y,m);const a=r.stats3[t],b=r.stats4[t];const f=x=>`출근${x.workDays} 실근로${x.workHours}h 잔업${x.otxCount}회/${x.otxHours}h(밤${x.otxNightHours}) 잔업수당h${x.otxPaidHours} 수당합${x.totalAllowanceHours}`;return `3조${t} ${f(a)} | 4조${t} ${f(b)}`}"
MSG="()=>document.getElementById('attMsg').innerText.replace(/\\n/g,' / ')"
MINE="()=>document.getElementById('myShiftLines').innerText.replace(/\\n/g,' ')"
CELL="(s)=>{const d=parseDateStr(s);const c=document.querySelectorAll('#calendarBody .day-cell')[new Date(d.getFullYear(),d.getMonth(),1).getDay()+d.getDate()-1];return [...c.querySelectorAll('.memo-badge')].map(e=>e.textContent.trim()).join(' | ')}"
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        c=await br.new_context(timezone_id='Asia/Seoul', viewport={'width':360,'height':780}, is_mobile=True, has_touch=True, device_scale_factor=2)
        pg=await c.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8783/%EA%B5%90%EB%8C%80%EA%B7%BC%EB%AC%B4.html'); await pg.wait_for_timeout(800)
        dAft=await pg.evaluate(FIND,["a3.type==='afternoon'&&!a3.isOff&&!a3.isOvertime&&a4.isOff"])
        dMor=await pg.evaluate(FIND,["a3.type==='morning'&&!a3.isOff&&!a3.isOvertime&&!a4.isOff&&a4.type==='night'"])
        dOff=await pg.evaluate(FIND,["a3.isOff&&a4.isOff"])
        print('시험 날짜: 오후조', dAft, '/ 3조오전·4조야간', dMor, '/ 둘다휴무', dOff)
        print('전 1월', await pg.evaluate(ST,[2027,0,'A']))
        # ① 내 조 미선택 → 잔업 저장 시도
        await pg.evaluate(CLICK,dAft); print('① 내 조 칸:', await pg.evaluate(MINE))
        await pg.click('#attRow [data-att=ot]'); await pg.click('#otBackRow [data-h="4"]'); print('   잔업 누름:', await pg.evaluate(MSG))
        await pg.click('#saveMemoBtn'); print('   저장 →', await pg.evaluate(MSG))
        await pg.click('#myTeamRow [data-team=A]'); print('   A 선택 → 내 조:', await pg.evaluate(MINE)); print('   계산:', await pg.evaluate(MSG))
        await pg.locator('#memoModal .modal-content').screenshot(path=OUT+'ot_modal_360.png')
        await pg.click('#saveMemoBtn'); print('   저장 후 칸:', await pg.evaluate(CELL,dAft)); print('   1월', await pg.evaluate(ST,[2027,0,'A']))
        # ② 내 조 강조 A → 3조 오전 / 4조 야간 날 잔업 2h
        await pg.click('#settingsBtn'); await pg.click('.pin-btn[data-pin=A]'); await pg.click('#closeSettingsBtn')   # 하단 바 설정 창에서
        await pg.evaluate(CLICK,dMor); await pg.click('#attRow [data-att=ot]'); await pg.click('#otBackRow [data-h="2"]')
        print('② 내 조:', await pg.evaluate(MINE)); print('   계산:', await pg.evaluate(MSG))
        await pg.fill('#memoInput','라인 정비'); await pg.click('#memoCatRow [data-cat=ot]'); await pg.click('#saveMemoBtn')
        print('   칸:', await pg.evaluate(CELL,dMor)); print('   1월', await pg.evaluate(ST,[2027,0,'A']))
        # ③ 휴일 특근 날 잔업 (2027-02-08 설연휴)
        await pg.evaluate(CLICK,'2027-02-08'); await pg.click('#attRow [data-att=ot]'); await pg.click('#otBackRow [data-h="4"]'); print('③ 설연휴 2/8 계산:', await pg.evaluate(MSG))
        await pg.click('#otBackRow [data-h="4"]'); await pg.click('#otFrontRow [data-h="4"]'); print('   앞잔업으로 바꿈:', await pg.evaluate(MSG)); await pg.click('#saveMemoBtn')
        print('   2월', await pg.evaluate(ST,[2027,1,'A']))
        # ④ 연차 누르면 잔업 꺼짐·비활성, 반차+잔업
        await pg.evaluate(CLICK,dAft); print('④ 다시 열기: 잔업', await pg.evaluate("()=>document.querySelector('#attRow [data-att=ot]').classList.contains('active')"), '시간', await pg.evaluate("()=>document.querySelector('#otDetail .hour-chip.active').textContent"))
        await pg.click('#attRow [data-att=full]'); print('   연차 누름: 잔업활성', await pg.evaluate("()=>document.querySelector('#attRow [data-att=ot]').classList.contains('active')"), '잔업버튼 비활성', await pg.evaluate("()=>document.querySelector('#attRow [data-att=ot]').disabled"), '|', await pg.evaluate(MSG))
        await pg.click('#attRow [data-att=half]'); await pg.click('#attRow [data-att=ot]'); print('   반차+잔업:', await pg.evaluate(MSG)); await pg.click('#saveMemoBtn')
        print('   칸:', await pg.evaluate(CELL,dAft)); print('   1월', await pg.evaluate(ST,[2027,0,'A']))
        # ⑤ 둘 다 휴무인 날
        await pg.evaluate(CLICK,dOff); await pg.click('#attRow [data-att=ot]'); await pg.click('#saveMemoBtn'); print('⑤ 휴무날 저장 →', await pg.evaluate(MSG)); await pg.click('#closeMemoBtn'); await pg.click('#memoAskDropBtn')
        # ⑥ 각주·카드
        await pg.evaluate(GO,[2027,0])
        print('⑥ 각주:', await pg.evaluate("()=>[...document.querySelectorAll('.summary-footnote')].map(e=>e.textContent).filter(t=>/⏱️|🌴/.test(t)).join(' / ')"))
        await pg.click('#settingsBtn'); await pg.click('[data-mode="3SHIFT"]'); await pg.click('.filter-btn[data-team=A]'); await pg.click('#closeSettingsBtn'); await pg.evaluate(GO,[2027,0])
        print('   잔업 카드:', await pg.evaluate("()=>[...document.querySelectorAll('.stat-card')].filter(e=>e.textContent.includes('잔업')).map(e=>e.innerText.replace(/\\n/g,' ')).join(' / ')"))
        await pg.click('#openSummaryBtn'); await pg.wait_for_timeout(200)
        await pg.locator('#summaryModal .modal-content').screenshot(path=OUT+'ot_summary_3shift.png'); await pg.click('#closeSummaryBtn')
        await pg.click('#settingsBtn'); await pg.click('[data-mode="BOTH"]'); await pg.click('.filter-btn[data-team=ALL]'); await pg.click('#closeSettingsBtn')
        # ⑦ 예전 연차 메모 + 일반메모 호환
        await pg.evaluate("()=>{localStorage.setItem('cosmo_unified_memo_v2_2027-01-26',JSON.stringify({cat:'leave',text:'개인사유'}));localStorage.setItem('cosmo_unified_memo_v2_2027-01-27',JSON.stringify({cat:'ot',text:'대근 B조'}));renderCalendar();}")
        await pg.evaluate(CLICK,'2027-01-26'); print('⑦ 예전 연차메모 열기: 연차', await pg.evaluate("()=>document.querySelector('#attRow [data-att=full]').classList.contains('active')"), '메모종류', await pg.evaluate("()=>document.querySelector('#memoCatRow .active').textContent"), '글', await pg.input_value('#memoInput'))
        await pg.click('#closeMemoBtn'); await pg.evaluate(CLICK,'2027-01-27'); print('   예전 특근·대근 메모:', await pg.evaluate("()=>document.querySelector('#memoCatRow .active').textContent"), await pg.input_value('#memoInput')); await pg.click('#closeMemoBtn')
        # ⑧ 삭제
        await pg.evaluate(CLICK,dMor); await pg.click('#deleteMemoBtn'); print('⑧ 삭제 후:', await pg.evaluate(CELL,dMor) or '(표시 없음)', '|', await pg.evaluate(ST,[2027,0,'A']))
        await pg.evaluate(GO,[2027,0]); await pg.screenshot(path=OUT+'ot_month_360.png', full_page=True)
        # 연간
        print('⑨ 연간:', await pg.evaluate("()=>{annualYearSelect.value='2027';annualTeamSelect.value='A';renderAnnualComparison();return [...document.querySelectorAll('.summary-footnote')].map(e=>e.textContent).filter(t=>t.includes('1월~12월')).join('')}"))
        print('JS 오류:', errs or '없음')
        # PC 창 모양
        c2=await br.new_context(timezone_id='Asia/Seoul', viewport={'width':1366,'height':900}); pg2=await c2.new_page()
        await pg2.goto('http://localhost:8783/%EA%B5%90%EB%8C%80%EA%B7%BC%EB%AC%B4.html'); await pg2.wait_for_timeout(600)
        await pg2.evaluate("()=>{localStorage.setItem('cosmo_unified_pinnedTeam','A');}"); await pg2.reload(); await pg2.wait_for_timeout(600)
        await pg2.evaluate(CLICK,'2027-02-08'); await pg2.click('#attRow [data-att=ot]')
        await pg2.locator('#memoModal .modal-content').screenshot(path=OUT+'ot_modal_pc.png')
        await br.close()
srv=subprocess.Popen(['python3','-m','http.server','8783','-d',DEV],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
try:
    asyncio.run(main())
finally:
    srv.kill()
