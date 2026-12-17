# 3조 휴무일(토·일·공휴일) 조별 특근 지정 · 인쇄 삭제 · 제목 점검
import os, tempfile, subprocess, time, asyncio
from playwright.async_api import async_playwright
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
GO="([y,m])=>{currentDate=new Date(y,m,1);renderCalendar();}"
CLICK="([y,m,d])=>{document.querySelectorAll('#calendarBody .day-cell')[new Date(y,m,1).getDay()+d-1].click()}"
DAY="(s)=>{const i=getDayAllInfo(parseDateStr(s));return (i.isRest?'[휴무지정]':'')+(i.isWork?'[특근지정]':'')+' 3조 '+TEAMS_3.map(t=>t+':'+i.s3.shifts[t].short+(i.s3.shifts[t].isOvertime?'(특)':'')).join(' ')+' | 4조 '+TEAMS_4.map(t=>t+':'+i.s4.shifts[t].short+(i.s4.shifts[t].isOvertime?'(특)':'')).join(' ')}"
ST="([y,m])=>{const r=calculateMonthlyStats(y,m);return TEAMS_3.map(t=>t+'조 출근'+r.stats3[t].workDays+' 특근'+r.stats3[t].otCount).join(' / ')}"
CHIPS="()=>[...document.querySelectorAll('#restChoiceRow .rest-chip, #workTeamRow:not(.hidden) .work-team-chip')].filter(c=>!c.classList.contains('hidden')).map(c=>c.textContent.trim().slice(0,5)+(c.classList.contains('active')?'●':'○')).join(' ')"
CELL="([y,m,d])=>{const c=document.querySelectorAll('#calendarBody .day-cell')[new Date(y,m,1).getDay()+d-1];return c.querySelector('.holiday-name')?.textContent||'(표시 없음)'}"
async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        c=await br.new_context(timezone_id='Asia/Seoul', viewport={'width':412,'height':915}, is_mobile=True, has_touch=True, device_scale_factor=2)
        pg=await c.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('http://localhost:8782/%EA%B5%90%EB%8C%80%EA%B7%BC%EB%AC%B4.html'); await pg.wait_for_timeout(800)
        print('제목:', await pg.evaluate("()=>document.querySelector('h1').textContent"),
              '| 부제목:', await pg.evaluate("()=>!!document.querySelector('.subtitle')"),
              '| 인쇄버튼:', await pg.evaluate("()=>!!document.getElementById('printBtn')"),
              '| 제작 문구:', await pg.evaluate("()=>document.body.innerText.includes('노사대책국장')"))
        await pg.evaluate(GO,[2027,0]); await pg.screenshot(path=OUT+'team_top.png')
        S='2027-01-16'   # 평범한 토요일
        print('① 기본', S, await pg.evaluate(DAY,S), '|', await pg.evaluate(ST,[2027,0]))
        await pg.evaluate(CLICK,[2027,0,16]); print('   창:', await pg.evaluate(CHIPS))
        await pg.click('#restChoiceRow [data-rest=work]'); print('   특근 누름(조 기본선택 없음):', await pg.evaluate(CHIPS), '| 안내:', await pg.evaluate("()=>!document.getElementById('workTeamHint').classList.contains('hidden')"))
        await pg.screenshot(path=OUT+'team_modal_empty.png')
        print('   조 안 고르고 미리보기:', await pg.evaluate("()=>document.getElementById('modalSchedulePreview').innerText.split('\\n')[0]"))
        await pg.click('#workTeamRow [data-wteam=B]'); print('   B조 누름:', await pg.evaluate(CHIPS))
        await pg.screenshot(path=OUT+'team_modal.png')
        await pg.click('#saveMemoBtn'); print('   저장:', await pg.evaluate(DAY,S), '| 칸:', await pg.evaluate(CELL,[2027,0,16]), '| 저장값:', await pg.evaluate("()=>JSON.stringify(restDays)"))
        print('   집계:', await pg.evaluate(ST,[2027,0]))
        await pg.screenshot(path=OUT+'team_cal.png')
        await pg.evaluate(CLICK,[2027,0,16]); print('② 다시 열기:', await pg.evaluate(CHIPS))
        await pg.click('#workTeamRow [data-wteam=C]'); await pg.click('#saveMemoBtn'); print('   C조 추가:', await pg.evaluate(DAY,S), '| 칸:', await pg.evaluate(CELL,[2027,0,16]))
        await pg.evaluate(CLICK,[2027,0,16]); await pg.click('#workTeamRow [data-wteam=A]'); print('   A조 추가(전체):', await pg.evaluate(CHIPS)); await pg.click('#saveMemoBtn')
        print('   저장:', await pg.evaluate(DAY,S), '| 칸:', await pg.evaluate(CELL,[2027,0,16]), '| 저장값:', await pg.evaluate("()=>JSON.stringify(restDays)"))
        await pg.evaluate(CLICK,[2027,0,16]); await pg.click('#restChoiceRow [data-rest=reset]'); await pg.click('#saveMemoBtn')
        print('   원래대로:', await pg.evaluate(DAY,S), '| 저장값:', await pg.evaluate("()=>JSON.stringify(restDays)"))
        # 휴무 지정 조에 잔업 (B조만 특근 → B조 잔업 = 휴일 2배)
        await pg.evaluate(CLICK,[2027,0,16]); await pg.click('#restChoiceRow [data-rest=work]'); await pg.click('#workTeamRow [data-wteam=B]')
        await pg.click('#myTeamRow [data-team=B]') if await pg.query_selector('#myTeamRow [data-team=B]') else None
        await pg.click('#attRow [data-att=ot]'); await pg.wait_for_timeout(100)
        print('③ B조 잔업 계산:', (await pg.evaluate("()=>document.getElementById('otCalc')?.innerText||document.querySelector('.memo-body').innerText.match(/3조:[^\\n]*/)?.[0]")))
        await pg.click('#saveMemoBtn'); print('   집계:', await pg.evaluate(ST,[2027,0]))
        await pg.evaluate(CLICK,[2027,0,16]); await pg.click('#myTeamRow [data-team=A]') if await pg.query_selector('#myTeamRow [data-team=A]') else None
        await pg.evaluate(CLICK,[2027,0,23]); await pg.click('#restChoiceRow [data-rest=work]'); await pg.click('#saveMemoBtn')
        print('⑥ 1/23 특근만 누르고 조 없이 저장:', await pg.evaluate(DAY,'2027-01-23'), '| 저장값:', await pg.evaluate("()=>JSON.stringify(restDays)"))
        # 공휴일(일요일 광복절 2027-08-15) 조별
        await pg.evaluate(GO,[2027,7]); await pg.evaluate(CLICK,[2027,7,15]); await pg.click('#restChoiceRow [data-rest=work]'); await pg.click('#workTeamRow [data-wteam=A]'); await pg.click('#saveMemoBtn')
        print('④ 광복절 A조만:', await pg.evaluate(DAY,'2027-08-15'), '| 칸:', await pg.evaluate(CELL,[2027,7,15]))
        # 3조 근무일(평일)엔 조 선택 줄 없음
        await pg.evaluate(GO,[2027,0]); await pg.evaluate(CLICK,[2027,0,13]); print('⑤ 평일 창 조선택 줄 보임:', await pg.evaluate("()=>!document.getElementById('restSetting').classList.contains('hidden') && !document.getElementById('workTeamRow').classList.contains('hidden')"))
        print('JS 오류:', errs or '없음')
        await br.close()
srv=subprocess.Popen(['python3','-m','http.server','8782','-d',DEV],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
try: asyncio.run(main())
finally: srv.kill()
