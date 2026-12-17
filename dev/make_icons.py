# 앱 아이콘 4개를 저장소 루트에 만들기 (Noto Sans CJK Bold 필요)
import os
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
BG=(55,48,163); WHITE=(255,255,255)
BARS=[(56,189,248),(52,211,153),(248,113,113)]   # 오전 하늘 · 오후 에메랄드 · 특근 빨강
def draw(size, maskable=False):
    S=size*4
    im=Image.new('RGBA',(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
    if maskable: d.rectangle([0,0,S,S],fill=BG); k=0.70
    else: d.rounded_rectangle([0,0,S-1,S-1],radius=int(S*0.22),fill=BG); k=0.90
    font=ImageFont.truetype(F,int(S*0.29*k),index=1)
    lines=['교대','근무']; boxes=[d.textbbox((0,0),t,font=font) for t in lines]
    lh=max(b[3]-b[1] for b in boxes); line_gap=S*0.045*k
    bh=S*0.065*k; bar_gap=S*0.075*k; bw=S*0.21*k; gap=S*0.04*k
    total=2*lh+line_gap+bar_gap+bh; y=(S-total)/2
    for t,b in zip(lines,boxes):
        w=b[2]-b[0]; d.text((S/2-w/2-b[0], y-b[1]), t, font=font, fill=WHITE); y+=lh+line_gap
    y+=bar_gap-line_gap
    x0=S/2-(3*bw+2*gap)/2
    for j,c in enumerate(BARS):
        x=x0+j*(bw+gap); d.rounded_rectangle([x,y,x+bw,y+bh],radius=bh/2,fill=c)
    return im.resize((size,size),Image.LANCZOS)
for s in (192,512): draw(s).save(os.path.join(ROOT, f'icon-{s}.png'))
draw(512,True).save(os.path.join(ROOT, 'icon-maskable-512.png'))
draw(180,True).convert('RGB').save(os.path.join(ROOT, 'apple-touch-icon.png'))
