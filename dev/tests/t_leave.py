# 연차 잔여일: 연도별 총 일수 입력·저장, 사용(연차 1·반차 0.5)·남은 일수, 이전 연도 값 이어쓰기, 날짜 창 안내
import os, tempfile, subprocess, time, asyncio
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
from playwright.async_api import async_playwright
GO="([y,m])=>{currentDate=new Date(y,m,1);renderCalendar();}"
CLICK="(s)=>{const d=parseDateStr(s);currentDate=new Date(d.getFullYear(),d.getMonth(),1);renderCalendar();document.querySelectorAll('#calendarBody .day-cell')[new Date(d.getFullYear(),d.getMonth(),1).getDay()+d.getDate()-1].click()}"
FIND="([n])=>{const out=[];for(let d=1;d<=365&&out.length<n;d++){const dt=new Date(2027,0,d);const i=getDayAllInfo(dt,undefined,true);if(!i.s3.shifts.A.isOff&&!i.s3.shifts.A.isOvertime)out.push(formatDateStr(dt))}return out}"
CARD="()=>{const e=document.querySelector('#summaryBody .leave-card');return e?e.innerText.replace(/\\n/g,' / '):'(없음)'}"
MSG="()=>document.getElementById('attMsg').innerText.replace(/\\n/g,' / ')"
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        c=await br.new_context(timezone_id='Asia/Seoul', viewport={'width':360,'height':780}, is_mobile=True, has_touch=True, device_scale_factor=2)
        pg=await c.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8784/%EA%B5%90%EB%8C%80%EA%B7%BC%EB%AC%B4.html'); await pg.wait_for_timeout(800)
        await pg.evaluate("()=>{pinnedTeam='A';localStorage.setItem('cosmo_unified_pinnedTeam','A');}")
        await pg.evaluate(GO,[2027,0])
        print('① 입력 전:', await pg.evaluate(CARD))
        await pg.click('#openSummaryBtn'); await pg.wait_for_timeout(200)
        print('   라벨:', await pg.evaluate("()=>document.getElementById('leaveTotalLabel').textContent"))
        await pg.fill('#leaveTotalInput','15'); await pg.dispatch_event('#leaveTotalInput','input')
        print('② 15일 넣음:', await pg.evaluate(CARD), '| 저장:', await pg.evaluate("()=>localStorage.getItem('cosmo_unified_leaveTotal')"))
        await pg.click('#closeSummaryBtn')
        days=await pg.evaluate(FIND,[3])
        await pg.evaluate(CLICK,days[0]); await pg.click('#attRow [data-att=full]'); print('③ 연차 누름 안내:', await pg.evaluate(MSG)); await pg.click('#saveMemoBtn')
        await pg.evaluate(CLICK,days[1]); await pg.click('#attRow [data-att=half]'); print('   반차 누름 안내:', await pg.evaluate(MSG)); await pg.click('#saveMemoBtn')
        await pg.evaluate(CLICK,days[0]); print('   저장된 연차 다시 열기:', await pg.evaluate(MSG))
        await pg.locator('#memoModal .modal-content').screenshot(path=OUT+'leave_modal.png'); await pg.click('#closeMemoBtn')
        await pg.evaluate(GO,[2027,5]); print('④ 6월 화면 카드:', await pg.evaluate(CARD))
        await pg.click('#openSummaryBtn'); await pg.wait_for_timeout(200)
        await pg.locator('#summaryModal .modal-content').screenshot(path=OUT+'leave_summary.png')
        print('   입력칸 글자 크기:', await pg.evaluate("()=>getComputedStyle(document.getElementById('leaveTotalInput')).fontSize"))
        await pg.click('#closeSummaryBtn')
        await pg.evaluate(GO,[2028,0]); print('⑤ 2028년(값 없음 → 2027 이어씀):', await pg.evaluate(CARD), '| 칸 값:', await pg.input_value('#leaveTotalInput'), '| 안내:', await pg.evaluate("()=>document.getElementById('leaveTotalInput').placeholder"))
        await pg.click('#openSummaryBtn'); await pg.wait_for_timeout(200)
        await pg.fill('#leaveTotalInput','16.5'); await pg.dispatch_event('#leaveTotalInput','input'); print('   2028 16.5일:', await pg.evaluate(CARD))
        await pg.evaluate(GO,[2027,0]); print('   2027 그대로:', await pg.evaluate(CARD))
        await pg.fill('#leaveTotalInput','1'); await pg.dispatch_event('#leaveTotalInput','input'); print('⑥ 1일로(초과):', await pg.evaluate(CARD))
        await pg.fill('#leaveTotalInput',''); await pg.dispatch_event('#leaveTotalInput','input'); print('⑦ 지움:', await pg.evaluate(CARD), '| 저장:', await pg.evaluate("()=>localStorage.getItem('cosmo_unified_leaveTotal')"))
        await pg.click('#closeSummaryBtn'); await pg.reload(); await pg.wait_for_timeout(600); await pg.evaluate(GO,[2028,3]); print('⑧ 새로고침 후 2028:', await pg.evaluate(CARD))
        await pg.evaluate(GO,[2027,0]); await pg.click('#openSummaryBtn'); await pg.wait_for_timeout(200)
        await pg.fill('#leaveTotalInput','15.5'); await pg.dispatch_event('#leaveTotalInput','input'); print('⑨ 15.5일·시급 없음:', await pg.evaluate(CARD))
        await pg.fill('#wageInput','12000'); await pg.dispatch_event('#wageInput','input'); print('⑩ 시급 12,000:', await pg.evaluate(CARD))
        await pg.locator('#summaryModal .modal-content').screenshot(path=OUT+'leave_pay.png')
        print('JS 오류:', errs or '없음')
        await br.close()
srv=subprocess.Popen(['python3','-m','http.server','8784','-d',DEV],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(main())
finally: srv.kill()
