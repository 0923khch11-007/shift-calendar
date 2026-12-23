# 화면 모드(라이트·야간) 점검: 처음은 라이트, 고르면 바로 반영·다시 열어도 유지, 예전 '자동' 값은 라이트로, 야간 글자 대비 (루트 앱판 기준)
import base64, os, tempfile, subprocess, time, datetime
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
# 보이는 글자마다 뒤 바탕색과의 명암비를 계산해 3 미만이면 알림 (흐리게 한 칸·바탕이 그라데이션인 곳은 제외)
LOW = """()=>{const P=c=>{const m=c.match(/[\\d.]+/g).map(Number);return m.length<4?[...m,1]:m};
const L=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
const out=new Set();const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(w.nextNode()){const e=w.currentNode.parentElement;if(!w.currentNode.data.trim()||!e.getClientRects().length||/SCRIPT|STYLE|OPTION/.test(e.tagName))continue;
let layers=[],skip=false,n=e;for(;n;n=n.parentElement){const s=getComputedStyle(n);if(+s.opacity<1||s.visibility==='hidden'){skip=true;break}if(s.backgroundImage!=='none'){skip=true;break}const b=P(s.backgroundColor);if(b[3]>0){layers.push(b);if(b[3]>=1)break}}
if(skip||!layers.length)continue;let b=layers.pop();while(layers.length){const t=layers.pop();b=[0,1,2].map(i=>t[i]*t[3]+b[i]*(1-t[3])).concat(1)}
const a=L(P(getComputedStyle(e).color)),c=L(b),r=(Math.max(a,c)+.05)/(Math.min(a,c)+.05);if(r<3)out.add(`${e.className||e.tagName} "${w.currentNode.data.trim().slice(0,12)}" ${r.toFixed(2)}`)}return [...out]}"""
srv = subprocess.Popen(['python3','-m','http.server','8796','-d',ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
bad = []
def check(name, ok, info=''):
    print('OK ' if ok else '문제', name, info)
    if not ok: bad.append(name)
try:
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        for w, h in ((412,870),(360,660),(320,568)):
            c = br.new_context(timezone_id='Asia/Seoul', viewport={'width':w,'height':h}, is_mobile=True, has_touch=True, device_scale_factor=2, service_workers='block', color_scheme='dark')
            pg = c.new_page(); pg.on('pageerror', lambda e: bad.append(f'JS {e}'))
            pg.clock.install(time=datetime.datetime(2026,12,22,3,tzinfo=datetime.timezone.utc))
            go = lambda: (pg.goto('http://localhost:8796/'), pg.clock.run_for(1000))
            st = lambda: pg.evaluate("()=>[document.documentElement.dataset.screen, document.querySelector('meta[name=theme-color]').content, document.querySelector('[data-screen-mode].active').dataset.screenMode].join()")
            go(); check(f'{w} 처음은 라이트(폰이 다크모드여도)', st() == 'light,#3730a3,light', st())
            pg.evaluate("()=>localStorage.setItem('cosmo_unified_memo_v2_2026-12-22','{\"cat\":\"general\",\"text\":\"기록\"}')")
            pg.tap('#settingsBtn'); pg.tap('[data-screen-mode=night]'); check(f'{w} 야간', st() == 'night,#0f141d,night', st())
            fit = pg.evaluate("()=>[...document.querySelectorAll('#screenModeFilter .seg-btn')].every(b=>b.scrollWidth<=b.clientWidth+1&&b.getBoundingClientRect().height<50)")
            check(f'{w} 버튼 글자가 칸 안에 한 줄', fit)
            pg.screenshot(path=f'{OUT}screenmode_{w}.png'); pg.tap('#closeSettingsBtn')
            go(); check(f'{w} 다시 열어도 야간', st().startswith('night'))
            check(f'{w} 버튼은 두 개', pg.evaluate("()=>[...document.querySelectorAll('[data-screen-mode]')].map(b=>b.dataset.screenMode).join()") == 'light,night')
            pg.evaluate("()=>localStorage.setItem('cosmo_unified_screenMode','auto')"); go(); check(f'{w} 예전 자동 → 라이트', st() == 'light,#3730a3,light', st())
            pg.tap('#settingsBtn'); pg.tap('[data-screen-mode=night]')
            pg.tap('[data-screen-mode=light]'); check(f'{w} 라이트로 되돌림', st().startswith('light'))
            pg.tap('[data-screen-mode=night]'); pg.tap('#closeSettingsBtn')
            check(f'{w} 메모 기록 그대로', pg.evaluate("()=>JSON.parse(localStorage.getItem('cosmo_unified_memo_v2_2026-12-22')).text") == '기록')
            pg.add_style_tag(content='*{transition:none!important}'); pg.clock.run_for(500); pg.wait_for_timeout(500); low = pg.evaluate(LOW)
            for m in ('settingsModal','helpModal','summaryModal','annualModal','a2hsModal','movedModal'):
                if not pg.evaluate("m=>!!document.getElementById(m)&&(document.getElementById(m).classList.add('active'),true)", m): bad.append('없는 창 '+m); continue
                low += pg.evaluate(LOW); pg.evaluate("m=>document.getElementById(m).classList.remove('active')", m)
            for q in ('.day-cell.today', '.day-cell:nth-child(35)'):
                pg.evaluate("q=>document.querySelector(q).click()", q); pg.clock.run_for(300)
                pg.evaluate("()=>{document.querySelector('.team-chip').click();document.querySelector('.att-chip[data-att=ot]').click()}")
                low += pg.evaluate(LOW); pg.evaluate("()=>document.getElementById('memoModal').classList.remove('active')")
            check(f'{w} 야간 글자가 잘 보임(명암비 3 이상)', not low, sorted(set(low)))
            c.close()
        br.close()
        # 브라우저가 강제로 어둡게 칠하는 기능을 켠 상태: 라이트는 밝게, 야간은 야간 색 그대로여야 함
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--blink-settings=forceDarkModeEnabled=true'])
        for mode, want in (('light', 'rgb(242, 244, 246)'), ('night', 'rgb(15, 20, 29)')):
            c = br.new_context(viewport={'width':412,'height':870}, is_mobile=True, color_scheme='dark', service_workers='block')
            c.add_init_script(f"localStorage.setItem('cosmo_unified_screenMode','{mode}')")
            pg = c.new_page(); pg.goto('http://localhost:8796/'); pg.wait_for_timeout(300)
            shot = base64.b64encode(pg.screenshot()).decode()
            got = pg.evaluate("""async s=>{const i=new Image();i.src='data:image/png;base64,'+s;await i.decode();const c=document.createElement('canvas');c.width=i.width;c.height=i.height;const x=c.getContext('2d');x.drawImage(i,0,0);return 'rgb('+[...x.getImageData(2,300,1,1).data].slice(0,3).join(', ')+')'}""", shot)
            check(f'강제 다크에서도 {mode} 색 유지', got == want, got); c.close()
        br.close()
finally: srv.kill()
print('결과:', bad or '문제 없음')
