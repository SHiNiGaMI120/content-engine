"""Cover/thumbnail per video: niche colour identity + big part badge + story title. 9:16."""
import os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
F="/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
if not os.path.exists(F): F="/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"
# niche identity: (accent, dark, channel-name tag)
BRAND={"veg_market":((255,92,56),(40,12,8),"دراما الخضار"),"night_mystery":((120,90,255),(12,10,36),"ليالي الغموض"),
"animal_fables":((255,190,40),(40,28,6),"حكايات الحيوان"),"legends_adventure":((30,200,170),(6,34,34),"أساطير ومغامرات"),"egypt_daily":((255,70,120),(40,8,20),"حياتنا اليومية")}
W,H=720,1280
def font(sz): return ImageFont.truetype(F,sz,layout_engine=ImageFont.Layout.RAQM)
def _wrap(d,t,f,maxw):
    out,line=[],""
    for w in t.split():
        x=(line+" "+w).strip()
        if d.textlength(x,font=f,direction="rtl",language="ar")<=maxw: line=x
        else: out.append(line);line=w
    return out+[line]
def make(niche,part,total,title,img,out,hook=None):
    acc,dark,tag=BRAND.get(niche,((255,200,0),(20,20,20),"قصص"))
    im=Image.open(img).convert("RGB");r=max(W/im.width,H/im.height);im=im.resize((int(im.width*r),int(im.height*r)))
    im=im.crop(((im.width-W)//2,max(0,(im.height-H)//2-60),(im.width-W)//2+W,max(0,(im.height-H)//2-60)+H))
    g=Image.new("RGBA",(W,H));gd=ImageDraw.Draw(g)
    for y in range(H):
        a=int(210*max(0,(y-H*0.55)/(H*0.45))**1.3)+int(120*max(0,(H*0.18-y)/(H*0.18)))
        gd.line([(0,y),(W,y)],fill=dark+(min(a,235),))
    im=Image.alpha_composite(im.convert("RGBA"),g);d=ImageDraw.Draw(im)
    d.rectangle([0,0,W,14],fill=acc);d.rectangle([0,H-14,W,H],fill=acc)       # niche colour frame
    f=font(40);tw=d.textlength(tag,font=f,direction="rtl",language="ar")
    d.rounded_rectangle([W/2-tw/2-26,40,W/2+tw/2+26,104],24,fill=acc);d.text((W/2,72),tag,font=f,fill=(255,255,255),anchor="mm",direction="rtl",language="ar")
    # part badge
    cx,cy,R=W-130,250,98
    d.ellipse([cx-R-8,cy-R-8,cx+R+8,cy+R+8],fill=(255,255,255));d.ellipse([cx-R,cy-R,cx+R,cy+R],fill=acc)
    d.text((cx,cy-52),"الجزء",font=font(44),fill=(255,255,255),anchor="mm",direction="rtl",language="ar")
    d.text((cx,cy+12),str(part),font=font(110),fill=(255,255,255),anchor="mm")
    d.text((cx,cy+72),f"من {total}",font=font(34),fill=(255,255,255),anchor="mm",direction="rtl",language="ar")
    # progress dots
    for i in range(total): d.ellipse([60+i*44,200,92+i*44,232],fill=acc if i<part else (255,255,255,90),outline=(255,255,255))
    # title
    ft=font(76);lines=_wrap(d,title,ft,W-90);y=H-110-len(lines)*98
    for ln in lines:
        d.text((W/2,y),ln,font=ft,fill=(255,255,255),anchor="mm",direction="rtl",language="ar",stroke_width=5,stroke_fill=dark);y+=98
    if hook:   # video first frame only: hook text together with the designed cover
        fh=font(86);hl=_wrap(d,hook,fh,W-120);hh=len(hl)*104+36;y0=int(H*0.40)
        d.rounded_rectangle([40,y0-hh/2,W-40,y0+hh/2],30,fill=(0,0,0,170))
        yy=y0-hh/2+18+52
        for ln in hl:
            d.text((W/2,yy),ln,font=fh,fill=(255,235,60),anchor="mm",direction="rtl",language="ar",stroke_width=4,stroke_fill=(0,0,0));yy+=104
    im.convert("RGB").save(out,quality=92);return out
