"""Local free motion layer (CPU only): head tilt/bob, breathing, lantern swing + glow, shadow sway, embers, camera push."""
import subprocess,numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
import os
FPS=int(os.getenv("MOTION_FPS","15"));W,H=432,768
DEFAULT={"heads":[[.5,.33,.22]],"lamps":[],"shadows":[],"embers":None,"z0":1.0,"z1":1.08,"amp":1.0}
def render(img_path,dur,cfg,out):
    c={**DEFAULT,**(cfg or {})}
    def _cl(v,n):
        o=[]
        for x in (v or []):
            if isinstance(x,dict): x=list(x.values())
            try:
                x=[float(y) for y in x]
                if len(x)>=n: o.append(x[:n])
            except Exception: pass
        return o
    c["heads"]=_cl(c.get("heads"),3) or DEFAULT["heads"]
    c["lamps"]=_cl(c.get("lamps"),2);c["shadows"]=_cl(c.get("shadows"),4)
    im=np.asarray(Image.open(img_path).convert("RGB").resize((W,H),Image.LANCZOS)).astype(np.float32)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    sg=lambda cx,cy,rx,ry,p=4:np.exp(-((np.abs((xx-cx)/rx))**p+(np.abs((yy-cy)/ry))**p))
    A=c["amp"];N=int(round(dur*FPS));rng=np.random.default_rng(7)
    P=60;px,py,ps,pph=rng.random(P),rng.random(P),rng.random(P)*.5+.5,rng.random(P)*6.28
    pr=subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-vf","scale=1080:1920:flags=lanczos,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","20","-f","mp4",out],stdin=subprocess.PIPE)
    hm=[(h,sg(h[0]*W,h[1]*H,h[2]*W*1.1,h[2]*W*1.2)) for h in c["heads"]]
    lm=[sg(l[0]*W,l[1]*H,.09*W,.12*H,2) for l in c["lamps"]]
    sm=[sg(s[0]*W,s[1]*H,s[2]*W*1.4,s[3]*H*1.6,2) for s in c["shadows"]]
    emb=c["embers"]
    for n in range(N):
        t=n/FPS;u=n/max(N-1,1);dx=np.zeros_like(xx);dy=np.zeros_like(xx)
        for k,((fx,fy,r),m) in enumerate(hm):
            a=A*.045*np.sin(t*2.1+k);cx,cy=fx*W,(fy+r*.9*W/H)*H
            dx+=m*(-a*(yy-cy));dy+=m*(a*(xx-cx)+A*7*np.sin(t*3+k))
        for m,(fx,fy) in zip(lm,c["lamps"]):
            b=A*.10*np.sin(t*2.6+1);cx,cy=fx*W,(fy-.07)*H
            dx+=m*(-b*(yy-cy));dy+=m*(b*(xx-cx))
        for m in sm:
            dx+=m*(A*8*np.sin(t*1.6)-u*18);dy+=m*(A*4*np.sin(t*3.2))
        z=(c["z0"]+(c["z1"]-c["z0"])*u)*(1+.006*A*np.sin(t*2.4));cxm,cym=W/2,H*.55
        sx=(xx-cxm)/z+cxm;sy=(yy-cym)/z+cym
        o=np.stack([map_coordinates(im[...,k],[sy-dy,sx-dx],order=1,mode="reflect") for k in range(3)],-1)
        if c["lamps"]:
            g=sum(sg(fx*W,fy*H,.16*W,.10*H,2) for fx,fy in c["lamps"])
            o+=g[...,None]*np.array([50,30,5],np.float32)*(.5+.5*np.sin(t*7+np.sin(t*13)))*.9
        for j in range(P):
            if emb:
                x0=int((emb[0]+(px[j]-.5)*emb[2]*2)*W);y0=int((emb[1]-((t*.25*ps[j]+py[j])%.6))*H);al=1.0
            else:
                y0=int(((py[j]-t*.04*ps[j])%1.0)*H);x0=int(((px[j]+.02*np.sin(t*ps[j]*2+pph[j]))%1.0)*W);al=.55
            r=int(2+3*ps[j])
            if 3<x0<W-r-3 and 3<y0<H-r-3:
                o[y0-r:y0+r,x0-r:x0+r]+=np.array([255,190,80],np.float32)*al*(.5+.5*np.sin(t*5+pph[j]))*.5
        pr.stdin.write(np.clip(o,0,255).astype(np.uint8).tobytes())
    pr.stdin.close();pr.wait()
