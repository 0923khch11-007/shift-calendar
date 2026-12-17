import os, tempfile, subprocess, time
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(DEV)
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')   # 화면 캡처 저장 위치 (저장소 밖)
import asyncio
from playwright.async_api import async_playwright
GO="([y,m])=>{currentDate=new Date(y,m,1);renderCalendar();}"
CLICK="([y,m,d])=>{document.querySelectorAll('#calendarBody .day-cell')[new Date(y,m,1).getDay()+d-1].click()}"
DAY="(s)=>{const i=getDayAllInfo(parseDateStr(s));return (i.isRest?'[휴무지정]':'')+(i.isWork?'[특근지정]':'')+' 3조 '+TEAMS_3.map(t=>t+':'+i.s3.shifts[t].short+(i.s3.shifts[t].isOvertime?'(특)':'')).join(' ')+' | 4조 '+TEAMS_4.map(t=>t+':'+i.s4.shifts[t].short+(i.s4.shifts[t].isOvertime?'(특)':'')).join(' ')}"
ST="([y,m])=>{const r=calculateMonthlyStats(y,m);return 'A조 출근'+r.stats3.A.workDays+' 특근'+r.stats3.A.otCount}"
CHIPS="()=>[...document.querySelectorAll('#restChoiceRow .rest-chip')].filter(c=>!c.classList.contains('hidden')).map(c=>c.textContent.trim().slice(0,6)+(c.classList.contains('active')?'●':'○')).join(' ')"
CELL="(d)=>{const c=document.querySelectorAll('#calendarBody .day-cell')[d];return c.querySelector('.holiday-name')?.outerHTML.replace(/ title=\"[^\"]*\"/,'')}"
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        c=await br.new_context(timezone_id='Asia/Seoul', viewport={'width':412,'height':915}, is_mobile=True, has_touch=True, device_scale_factor=2)
        pg=await c.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8781/%EA%B5%90%EB%8C%80%EA%B7%BC%EB%AC%B4.html'); await pg.wait_for_timeout(800)
        print('① 기본 2027-02-07:', await pg.evaluate(DAY,'2027-02-07'))
        print('   2027-02-06:', await pg.evaluate(DAY,'2027-02-06'))
        print('   2027년 2월', await pg.evaluate(ST,[2027,1]))
        await pg.evaluate(GO,[2027,1]); await pg.evaluate(CLICK,[2027,1,7])
        print('② 2/7 창 버튼:', await pg.evaluate(CHIPS))
        await pg.click('#restChoiceRow [data-rest=off]'); print('   휴무 누름:', await pg.evaluate(CHIPS))
        await pg.click('#saveMemoBtn'); print('   저장 후:', await pg.evaluate(DAY,'2027-02-07'), '|', await pg.evaluate(ST,[2027,1]))
        await pg.evaluate(CLICK,[2027,1,7]); print('   다시 열기:', await pg.evaluate(CHIPS))
        await pg.click('#restChoiceRow [data-rest=reset]'); await pg.click('#saveMemoBtn')
        print('   원래대로 저장:', await pg.evaluate(DAY,'2027-02-07'), '| 저장값:', await pg.evaluate("()=>JSON.stringify(restDays)"))
        # 일요일 다른 공휴일 (광복절 2027-08-15)
        print('③ 기본 2027-08-15:', await pg.evaluate(DAY,'2027-08-15'))
        await pg.evaluate(GO,[2027,7]); await pg.evaluate(CLICK,[2027,7,15]); print('   창 버튼:', await pg.evaluate(CHIPS))
        await pg.click('#restChoiceRow [data-rest=work]')
        for t in 'ABC': await pg.click(f'#workTeamRow [data-wteam={t}]')   # 3조 휴무일 특근은 조를 직접 고름
        print('   특근 누름(A·B·C 선택):', await pg.evaluate(CHIPS))
        await pg.click('#saveMemoBtn'); print('   저장 후:', await pg.evaluate(DAY,'2027-08-15'), '|', await pg.evaluate(ST,[2027,7]))
        print('   칸 표시:', await pg.evaluate(CELL, await pg.evaluate("()=>new Date(2027,7,1).getDay()+14")))
        print('   월 각주:', await pg.evaluate("()=>[...document.querySelectorAll('.summary-footnote')].map(e=>e.textContent).filter(t=>t.includes('⚡')).join(' / ')"))
        await pg.screenshot(path=OUT+'sunwork_aug.png')
        await pg.reload(); await pg.wait_for_timeout(600); print('   새로고침 후 유지:', await pg.evaluate(DAY,'2027-08-15'))
        await pg.evaluate(GO,[2027,7]); await pg.evaluate(CLICK,[2027,7,15]); print('   다시 열기:', await pg.evaluate(CHIPS))
        await pg.click('#restChoiceRow [data-rest=reset]'); print('   원래대로 누름:', await pg.evaluate(CHIPS)); await pg.click('#saveMemoBtn')
        print('   원래대로 저장:', await pg.evaluate(DAY,'2027-08-15'), '| 저장값:', await pg.evaluate("()=>JSON.stringify(restDays)"))
        # 평일 공휴일 특근→휴무→특근 (기존 기능)
        await pg.evaluate(GO,[2027,1]); await pg.evaluate(CLICK,[2027,1,8]); await pg.click('#restChoiceRow [data-rest=off]'); await pg.click('#saveMemoBtn')
        print('④ 2/8 휴무 지정:', await pg.evaluate(DAY,'2027-02-08'))
        await pg.evaluate(CLICK,[2027,1,8]); print('   다시 열기:', await pg.evaluate(CHIPS)); await pg.click('#restChoiceRow [data-rest=work]'); await pg.click('#saveMemoBtn')
        print('   특근 누름 저장:', await pg.evaluate(DAY,'2027-02-08'), '| 저장값:', await pg.evaluate("()=>JSON.stringify(restDays)"))
        # 예전 저장값(true) 호환
        await pg.evaluate("()=>{restDays['2027-02-09']=true;}"); print('⑤ 예전 저장값 true:', await pg.evaluate(DAY,'2027-02-09'))
        await pg.evaluate("()=>{delete restDays['2027-02-09'];}")
        # 화면 캡처 2월
        await pg.evaluate(GO,[2027,1]); await pg.screenshot(path=OUT+'sunwork_feb.png', full_page=False)
        print('JS 오류:', errs or '없음')
        await br.close()
srv=subprocess.Popen(['python3','-m','http.server','8781','-d',DEV],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
try:
    asyncio.run(main())
finally:
    srv.kill()
