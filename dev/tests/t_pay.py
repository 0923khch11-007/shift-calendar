# 월급 계산 점검: 간이세액표 표본 대조, 세전·세후 합계, 저장·다시 열기, 요율 연도 전환, 좁은 폰 넘침
import json, os, tempfile, subprocess, time
from playwright.sync_api import sync_playwright
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(tempfile.gettempdir(), 'shift-test-')
# 소득세법 시행령 별표 2 (2026-02-27 개정) 표본: 월급여 구간 시작(천원) → 가족 1명부터의 세액
TABLE = {1060:[1040,0,0,0],1100:[1600],1200:[2990],1300:[4740,0],1400:[6800,2300],1500:[8920,4420,0,0],1600:[10980,6480],1800:[15110,10610,2630],2000:[19520,14750,6600,3220],
2200:[25950,18950,10570,7190,3820],2400:[32380,25380,14530,11160,7780,4410,1030],2500:[35600,28600,16530,13150],2700:[48250,35450,21890,17390,14020,10640,7270],2990:[73060,55560,31450,26200],
3000:[74350,56850,31940,26690,21440,17100,13730,10350,6980,3600,0],3040:[77770,60270,33260,28010,22760,17950,14580],3140:[86330,68830,36560,31310,26060,20810,16700],3300:[102770,82520,46720,36580],
3400:[114990,91080,54640,41510,34500,29250,24000],3500:[127220,102220,62460,49340],3560:[134550,109550,67150,54030,40900,34260,29010],3700:[151670,126670,78110,64980,51860,38730,33390],
3900:[182610,154670,97370,83110,69990,56860,43740],4000:[195960,167950,109590,91670,78550],4200:[222660,194500,134040,115290,96540,82540,69410],4340:[241350,213080,151160,132410,113660,94910,81390],
4500:[262840,234460,170850,152100,133350],4580:[276560,248120,183670,164920],4600:[279370,250910,186250,167500],4700:[293390,264860,199150,180400,161650,142900,124150],
4880:[318640,289970,222370,203620,184870,166120,147370,128620,109870,91120,76990],4900:[321440,292760,224950,206200,187450,168700,149950,131200,112450,93700,78800],
5000:[335470,306710,237850,219100,200350,181600,162850,144100,125350,106600,87850],5040:[341080,312290,243010,224260,205510,186760,168010],5100:[349490,320660,250750,232000,213250,194500,175750],
5300:[377540,348560,276550,257800],5400:[391570,362510,289450,270700,251950,233200,214450],5500:[405590,376460,302350,283600,264850],5700:[433640,404360,328150,309400,290650,271900,253150],
5800:[447670,418310,341050,322300,303550,284800,266050,247300,228550,209800,191050],5820:[450470,421100,343630,324880],5840:[470380,441000,372100,353350],5860:[475720,446320,377240,358490],
6000:[505900,466060,395720,376970,358220,339470,320720,301970,283220,264470,245720],6040:[514980,471700,401000,382250,363500,344750,326000],6200:[551260,503810,422120,403370,384620,365870,347120],
6360:[587550,539910,443240,424490,405740,386990,368240],6500:[619300,571490,461720,442970],6800:[687340,639170,515110,485110,463820,445070,426320],7000:[732700,684290,557350,527350,497350],
7040:[741780,693320,565800,535800,505800,476750,458000],7200:[778060,729410,599590,569590,539590,509590,479590],7340:[809820,761000,629160,599160,569160,539160,509160],7500:[846100,797090,662950,632950],
7800:[914140,864770,726310,696310,666310,636310,606310],8000:[959500,909890,768550,738550,708550],8040:[968580,918920,777000,747000,717000,687000,657000],
8380:[1046100,996030,849210,819210,789210,759210,729210,699210,669210,639210,609210],8400:[1050780,1000680,853580,823580,793580,763580,733580,703580,673580,643580,613580],
8640:[1106940,1056560,906000,876000,846000,816000,786000],8800:[1144380,1093800,940940,910940,880940,850940,820940],9000:[1191180,1140360,984620,954620,924620],
9040:[1200540,1149680,993360,963360,933360,903360,873360],9400:[1306070,1233480,1071980,1041980,1011980,981980,951980],9540:[1353840,1278790,1102560,1072560,1042560,1012560,982560],
9700:[1408440,1333110,1137500,1107500,1077500,1047500,1017500],9880:[1469870,1394220,1176810,1146810,1116810,1086810,1056810],9980:[1503990,1428170,1198650,1168650],10000:[1507400,1431570,1200840,1170840]}
srv = subprocess.Popen(['python3','-m','http.server','8797','-d',DEV], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
bad = []
def check(name, ok, info=''):
    print('OK ' if ok else '문제', name, info)
    if not ok: bad.append(name)
URL = 'http://localhost:8797/%EA%B5%90%EB%8C%80%EA%B7%BC%EB%AC%B4.html'
GO = "([y,m])=>{currentDate=new Date(y,m,1);renderCalendar()}"
CELL = "(k)=>[...document.querySelectorAll('.pay-table tr')].filter(r=>r.cells[0].textContent.startsWith(k)).map(r=>[...r.cells].slice(1).map(c=>c.firstChild.textContent))[0]"
TXT = "()=>document.getElementById('payResult').innerText"
try:
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        for w in (412, 360, 320):
            c = br.new_context(timezone_id='Asia/Seoul', viewport={'width':w,'height':780}, is_mobile=True, has_touch=True, device_scale_factor=2)
            pg = c.new_page(); pg.on('pageerror', lambda e: bad.append(f'JS {e}'))
            pg.goto(URL); pg.wait_for_timeout(500)
            if w == 412:
                miss = pg.evaluate("(t)=>{const o=[];for(const k in t)t[k].forEach((v,i)=>{const g=monthlyIncomeTax(k*1000,i+1,0);if(g!==v)o.push([k,i+1,v,g])});return o}", {str(k): v for k, v in TABLE.items()})
                check(f'간이세액표 {len(TABLE)}개 구간 {sum(map(len,TABLE.values()))}칸', not miss, miss)
                check('자녀 1·2·3명 공제', pg.evaluate("()=>[1,2,3].map(k=>monthlyIncomeTax(5000000,5,0)-monthlyIncomeTax(5000000,5,k))") == [20830,45830,79160])
                check('1천만원 초과', pg.evaluate("()=>monthlyIncomeTax(12000000,1,0)") == 1507400+25000+686000)
            pg.evaluate("""()=>{pinnedTeam='A';localStorage.setItem('cosmo_unified_pinnedTeam','A');viewMode='BOTH';localStorage.setItem('cosmo_unified_viewMode','BOTH');
                localStorage.setItem('cosmo_unified_memo_v2_2027-01-14',JSON.stringify({cat:'general',text:'',team:'A',ot:{h:4,when:'split',f:4,b:0}}))}""")
            pg.evaluate(GO, [2027,0]); pg.click('#openSummaryBtn'); pg.wait_for_timeout(300)
            check(f'{w} 넣기 전에는 결과 없음', pg.evaluate(TXT) == '')
            pg.fill('#payBase','2200000'); check(f'{w} 시급 안내', '통상시급' in pg.evaluate(TXT))
            pg.fill('#wageInput','22500'); pg.fill('#payAllow','210000')
            pg.click('.pay-more summary'); pg.fill('#payFam','3'); pg.fill('#payKid','1')
            g, d, n = (pg.evaluate(CELL, k) for k in ('세전','공제','세후'))
            check(f'{w} 세전', g == ['7,355,000','7,265,000'], g); check(f'{w} 공제', d == ['-1,410,010','-1,386,920'], d); check(f'{w} 세후', n == ['5,944,990','5,878,080'], n)
            over = pg.evaluate("()=>{const c=document.getElementById('payCard'),r=c.getBoundingClientRect();return [...c.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>r.right-1).length+(c.scrollWidth>c.clientWidth?1:0)}")
            check(f'{w} 넘침 없음', over == 0, over)
            check(f'{w} 입력칸 16px', pg.evaluate("()=>[...document.querySelectorAll('#payCard input')].every(e=>parseFloat(getComputedStyle(e).fontSize)>=16)"))
            pg.locator('#summaryModal .modal-content').evaluate("e=>e.scrollTop=0"); pg.screenshot(path=OUT+f'pay_{w}_1.png')
            pg.evaluate("()=>document.querySelector('.pay-table').scrollIntoView()"); pg.screenshot(path=OUT+f'pay_{w}_2.png')
            if w != 412: c.close(); continue
            pg.fill('#payNp','300000'); pg.fill('#payHi','250000')
            check('직접 입력', pg.evaluate(CELL,'국민연금') == ['-300,000']*2 and pg.evaluate(CELL,'장기요양') == ['-34,750']*2, pg.evaluate(CELL,'장기요양'))
            pg.fill('#payNp',''); pg.fill('#payHi','')
            pg.fill('#payUnion','0'); check('조합비 0%', pg.evaluate(CELL,'노동조합비') == ['0','0']); pg.fill('#payUnion','1.5'); check('조합비 1.5%', pg.evaluate(CELL,'노동조합비') == ['-33,000']*2); pg.fill('#payUnion','')
            pg.evaluate(GO,[2026,11]); t = pg.evaluate(TXT); check('12월 근무분: 2026 요율·1월 지급', '4.75%' in t and '1월 10일 지급' in t and '13.14%' in t)
            pg.evaluate(GO,[2028,0]); check('요율 없는 해 안내', '2027년 요율로 계산' in pg.evaluate(TXT))
            pg.evaluate("()=>{viewMode='3SHIFT';renderCalendar()}"); check('3조만 보기', len(pg.evaluate(CELL,'세전')) == 1)
            pg.evaluate("()=>{pinnedTeam='D';renderCalendar()}"); check('3조 보기 + D조 안내', 'D조는' in pg.evaluate(TXT))
            pg.evaluate("()=>{pinnedTeam='NONE';renderCalendar()}"); check('내 조 없음 안내', '내 조를 고르면' in pg.evaluate(TXT))
            pg.goto(URL); pg.wait_for_timeout(400); pg.evaluate(GO,[2027,0])
            check('다시 열어도 유지', pg.input_value('#payBase') == '2,200,000' and pg.input_value('#payFam') == '3' and pg.evaluate(CELL,'세후') == ['5,944,990','5,878,080'])
            pg.evaluate("()=>{document.documentElement.dataset.screen='night'}"); pg.click('#openSummaryBtn'); pg.evaluate("()=>document.querySelector('.pay-table').scrollIntoView()"); pg.wait_for_timeout(400); pg.screenshot(path=OUT+'pay_night.png')
            pg.evaluate("()=>document.querySelector('#summaryModal .modal-content').scrollTop=0"); c.close()
        br.close()
finally: srv.kill()
print('결과:', '문제 ' + ' / '.join(bad) if bad else '모두 통과')
