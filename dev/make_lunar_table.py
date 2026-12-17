# 설날·부처님오신날·추석 양력 날짜표(2026~2100)를 한국 표준시 천문 계산으로 만든다.
# 사용: pip install ephem && python3 dev/make_lunar_table.py  → /tmp/lunar_astro.json (교대근무.html 의 LUNAR_TABLE 원자료)
# 검증: korean_lunar_calendar(한국천문연구원 자료, ~2050)와 2026~2050 모두 일치 (2026-12-17 확인)
import ephem, datetime as dt, json, math
KST=dt.timedelta(hours=9)
def kdate(ed): return (ephem.Date(ed).datetime()+KST).date()
# new moons
nms=[]; d=ephem.Date('2024/10/01')
while d < ephem.Date('2102/03/01'):
    d=ephem.next_new_moon(d); nms.append(kdate(d)); d=ephem.Date(d+1)
# principal terms: sun longitude multiples of 30
def sun_lon(t):
    s=ephem.Sun(); s.compute(t, epoch=t); return float(ephem.Ecliptic(s, epoch=t).lon)*180/math.pi
zq=[]  # (date, lon)
t=ephem.Date('2024/09/01'); end=ephem.Date('2102/03/01')
step=1.0
prev=sun_lon(t)
while t<end:
    t2=ephem.Date(t+step); cur=sun_lon(t2)
    a=math.floor(prev/30); b=math.floor(cur/30) if cur>=prev else math.floor((cur+360)/30)
    if b!=a:
        target=(b*30)%360
        lo,hi=float(t),float(t2)
        for _ in range(50):
            mid=(lo+hi)/2; v=sun_lon(mid)
            diff=(v-target+540)%360-180
            if diff<0: lo=mid
            else: hi=mid
        zq.append((kdate(hi), target))
    t,prev=t2,cur
MONTH_OF={270:11,300:12,330:1,0:2,30:3,60:4,90:5,120:6,150:7,180:8,210:9,240:10}
months=[]
for i in range(len(nms)-1):
    s,e=nms[i],nms[i+1]
    z=[l for (dd,l) in zq if s<=dd<e]
    months.append({'start':s,'end':e,'zq':z})
# winter solstice months
ws=[i for i,m in enumerate(months) if 270 in m['zq']]
for k in range(len(ws)-1):
    a,b=ws[k],ws[k+1]; n=b-a  # months from M11 to before next M11
    leap_done = n!=13
    num=11
    for i in range(a,b):
        m=months[i]
        if i==a: m['num']=11; m['leap']=False; continue
        if not leap_done and len(m['zq'])==0:
            m['num']=num; m['leap']=True; leap_done=True; continue
        num = num%12+1
        m['num']=num; m['leap']=False
res={}
for m in months:
    if 'num' not in m or m['leap']: continue
    y=(m['start']).year
    if m['num']==1: res.setdefault(m['start'].year,{})['seol']=m['start']
    if m['num']==4: res.setdefault(y,{})['buddha']=m['start']+dt.timedelta(days=7)
    if m['num']==8: res.setdefault(y,{})['chuseok']=m['start']+dt.timedelta(days=14)
out={y:v for y,v in res.items() if 2026<=y<=2100}
json.dump({y:{k:v.isoformat() for k,v in d.items()} for y,d in out.items()},open('/tmp/lunar_astro.json','w'),indent=0)
print(len(out), out[2026], out[2027], out[2028])
