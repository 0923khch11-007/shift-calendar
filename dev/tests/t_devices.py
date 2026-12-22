import os, tempfile, subprocess, time
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(DEV)
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')   # 화면 캡처 저장 위치 (저장소 밖)
import asyncio, subprocess, time
from playwright.async_api import async_playwright
UAS={
 '갤럭시·삼성인터넷':'Mozilla/5.0 (Linux; Android 15; SM-S938N) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/28.0 Chrome/130.0.0.0 Mobile Safari/537.36',
 '안드로이드·크롬':'Mozilla/5.0 (Linux; Android 15; SM-S938N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Mobile Safari/537.36',
 '갤럭시·카카오톡':'Mozilla/5.0 (Linux; Android 15; SM-S938N Build/AP3A; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/141.0.0.0 Mobile Safari/537.36;KAKAOTALK 2610110',
 '아이폰·사파리':'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1',
 '아이폰·카카오톡':'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 KAKAOTALK 26.1.0',
}
BAD="()=>{const t=document.body.innerText;return ['NaN','undefined','Infinity','[object'].filter(k=>t.includes(k))}"
async def swipe(cdp,x0,y,x1):
    await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x0,'y':y}]})
    for i in range(1,9):
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/8,'y':y}]}); await asyncio.sleep(0.015)
    await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); await asyncio.sleep(0.35)
async def run(br,label,ua,w):
    c=await br.new_context(timezone_id='Asia/Seoul',user_agent=ua,viewport={'width':w,'height':844},is_mobile=True,has_touch=True)
    pg=await c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('http://localhost:8766/'); await pg.wait_for_timeout(1200)
    issues=[]
    for mode in ['BOTH','3SHIFT','4SHIFT']:
        for team in ['ALL','A','B','C','D']:
            for lab in ['FULL','SHORT']:
                await pg.evaluate(f"()=>{{viewMode='{mode}';currentTeam='{team}';labelStyle='{lab}';renderCalendar();}}")
                b=await pg.evaluate(BAD); ow=await pg.evaluate("()=>document.documentElement.scrollWidth>innerWidth+1")
                if b or ow: issues.append(f'{mode}/{team}/{lab}:{b}{" 가로넘침" if ow else ""}')
    await pg.evaluate("()=>{viewMode='BOTH';currentTeam='ALL';labelStyle='FULL';renderCalendar();}")
    for y in (2026,2027,2028):
        for m in range(12):
            await pg.evaluate(f"()=>{{currentDate=new Date({y},{m},1);renderCalendar();}}")
            if await pg.evaluate(BAD): issues.append(f'{y}-{m+1}')
    await pg.click('.hero-date')
    # 메모·특근↔휴무
    await pg.evaluate("()=>{currentDate=new Date(2026,1,1);renderCalendar();document.querySelectorAll('#calendarBody .day-cell')[new Date(2026,1,1).getDay()+16].click()}")
    await pg.click('#restChoiceRow [data-rest=off]'); await pg.fill('#memoInput','설날 휴무'); await pg.click('#saveMemoBtn')
    rest=await pg.evaluate("()=>getDayAllInfo(new Date(2026,1,17)).isRest"); memo=await pg.evaluate("()=>document.querySelectorAll('.memo-badge').length")
    await pg.reload(); await pg.wait_for_timeout(600); keep=await pg.evaluate("()=>getDayAllInfo(new Date(2026,1,17)).isRest")
    if not (rest and memo and keep): issues.append(f'메모·휴무 저장 {rest}/{memo}/{keep}')
    # 밀어서 넘기기
    await pg.click('.hero-date'); cdp=await c.new_cdp_session(pg)
    y=await pg.evaluate("()=>{const e=document.querySelector('#calendarBody .day-cell:nth-child(12)');e.scrollIntoView({block:'center'});const b=e.getBoundingClientRect();return b.y+b.height/2}")
    await asyncio.sleep(0.2); m0=await pg.text_content('#monthDisplay'); await swipe(cdp,w-80,y,80); m1=await pg.text_content('#monthDisplay'); await swipe(cdp,80,y,w-80); m2=await pg.text_content('#monthDisplay')
    if not (m0!=m1 and m2==m0): issues.append(f'밀기 {m0}->{m1}->{m2}')
    # 설치 안내
    await pg.evaluate("()=>window.scrollTo(0,0)"); btn=await pg.text_content('#a2hsBtn'); await pg.click('#a2hsBtn'); await pg.wait_for_timeout(200)
    env=await pg.text_content('#a2hsEnv')
    # 입력칸 글자 크기 (아이폰은 16px 미만이면 누를 때 화면 확대)
    small=await pg.evaluate("()=>[...document.querySelectorAll('input,select,textarea')].filter(e=>parseFloat(getComputedStyle(e).fontSize)<16).map(e=>(e.id||e.className)+':'+getComputedStyle(e).fontSize)")
    print(f'[{label} {w}px] 문제:{issues or "없음"} | 버튼:{btn} | {env} | 16px 미만 입력칸:{small} | JS오류:{errs or "없음"}')
    await c.close()
async def main():
    srv=subprocess.Popen(['python3','-m','http.server','8766','-d',ROOT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
    try:
      async with async_playwright() as p:
        br=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for label,ua in UAS.items():
            for w in ((412,360) if '삼성' in label or '사파리' in label else (412,)):
                if '사파리' in label and w==360: w=375
                await run(br,label,ua,w)
        # 설치 조건 + 오프라인 (크롬 기준)
        c=await br.new_context(user_agent=UAS['안드로이드·크롬'],viewport={'width':412,'height':844},is_mobile=True,has_touch=True)
        pg=await c.new_page(); await pg.goto('http://localhost:8766/'); await pg.wait_for_timeout(1500)
        cdp=await c.new_cdp_session(pg); ins=(await cdp.send('Page.getInstallabilityErrors'))['installabilityErrors']
        await pg.reload(); await pg.wait_for_timeout(800); await c.set_offline(True); await pg.reload(); await pg.wait_for_timeout(800)
        print('[설치·오프라인] 설치 불가 사유:',[e['errorId'] for e in ins],'| 인터넷 끊김 후 달력 칸:',await pg.evaluate("()=>document.querySelectorAll('#calendarBody .day-cell').length"))
        await c.close(); await br.close()
    finally: srv.kill()
asyncio.run(main())
