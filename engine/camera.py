"""Parallax camera (CPU): split a scene into a background layer (characters removed and filled in) and a foreground layer (the characters), then move the two at different speeds with eased camera paths."""
import os,subprocess,numpy as np
from PIL import Image
W,H=432,768
def _ease(u): return u*u*u*(u*(6*u-15)+10)   # smootherstep: slow start, slow stop
def prepare(img_path,out_prefix):
    """-> (bg_path, fg_path, feet_xy). Full 1080x1920 (no downscale, so faces stay sharp). Foreground = characters (rembg isnet-general-use run at half size, alpha upscaled), background = scene with them inpainted (not blurred)."""
    import cv2,json
    from rembg import remove,new_session
    bgp,fgp,jp=out_prefix+"_bg.png",out_prefix+"_fg.png",out_prefix+"_feet.json"
    if os.path.exists(bgp) and os.path.exists(fgp) and os.path.exists(jp): return bgp,fgp,tuple(json.load(open(jp)))
    im=Image.open(img_path).convert("RGB").resize((1080,1920),Image.LANCZOS)
    half=remove(im.resize((540,960),Image.LANCZOS),session=new_session("isnet-general-use"))
    a=np.asarray(half.split()[3]).astype(np.float32)/255
    a=cv2.resize(a,(1080,1920),interpolation=cv2.INTER_CUBIC)
    a=cv2.erode((a>0.5).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32)
    a=cv2.GaussianBlur(a,(0,0),1.2)   # soft 1-2 px edge, no halo
    rgba=np.dstack([np.asarray(im),(a*255).astype(np.uint8)])
    mask=cv2.dilate((a>0.1).astype(np.uint8)*255,np.ones((9,9),np.uint8))
    bg=cv2.inpaint(np.asarray(im)[...,::-1].copy(),mask,5,cv2.INPAINT_TELEA)[...,::-1]
    # feet = lowest row where the cutout is at least 40 px wide, x = centre of the mask on that row
    rows=np.where((a>0.5).sum(1)>40)[0];fy=int(rows.max());xs=np.where(a[max(fy-20,0):fy+1]>0.5)[1];fx=int(xs.mean())
    Image.fromarray(bg).save(bgp);Image.fromarray(rgba).save(fgp);json.dump([fx/1080,fy/1920],open(jp,"w"));return bgp,fgp,(fx/1080,fy/1920)
def _warp(arr,z,tx,fx,fy):
    """zoom about (fx,fy) with horizontal shift tx; the row fy never moves vertically, so feet stay on the ground."""
    import cv2
    h,w=arr.shape[:2];M=np.array([[z,0,(1-z)*fx*w+tx*w],[0,z,(1-z)*fy*h]],np.float32)
    return cv2.warpAffine(arr,M,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
# (bg zoom start, fg zoom start, bg zoom end, fg zoom end, bg shift, fg shift); foreground zoom kept small so faces stay sharp
MOVES={"dolly_in":(1.0,1.0,1.05,1.075,0.0,0.0),"dolly_out":(1.05,1.075,1.0,1.0,0.0,0.0),"pan_left":(1.16,1.16,1.16,1.16,0.0,0.0),"pan_right":(1.16,1.16,1.16,1.16,0.0,0.0)}
PAN_SPAN=0.14   # fraction of frame width the camera window travels; bg layer travels 90% of that (subtle depth)
def render(bg_path,fg_path,dur,move,out,feet,fps=25):
    """move: dolly_in | dolly_out | pan_left | pan_right. Layers move at different speeds, eased; the pivot is the characters' feet."""
    b0,f0,b1,f1,pb,pf=MOVES[move]
    bg=np.asarray(Image.open(bg_path).convert("RGB")).astype(np.float32)
    fg=np.asarray(Image.open(fg_path).convert("RGBA")).astype(np.float32)
    N=int(round(dur*fps));fx,fy=feet
    pr=subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r",str(fps),"-i","-","-c:v","libx264","-pix_fmt","yuv420p","-preset","veryfast","-crf","18","-f","mp4",out],stdin=subprocess.PIPE)
    for n in range(N):
        e=_ease(n/max(N-1,1))
        zb=b0+(b1-b0)*e;zf=f0+(f1-f0)*e
        if move.startswith("pan"):
            # TRUE camera pan: one crop window sweeps across the whole world; both layers move the same way, bg slightly less
            d=(e-0.5)*PAN_SPAN*(1 if move=="pan_left" else -1)
            B=_warp(bg,zb,d*0.9,0.5,0.5);F=_warp(fg,zf,d,0.5,0.5)
        else:
            B=_warp(bg,zb,pb*(e-0.5),fx,fy);F=_warp(fg,zf,pf*(e-0.5),fx,fy)
        a=F[...,3:4]/255.0;o=B*(1-a)+F[...,:3]*a
        pr.stdin.write(np.clip(o,0,255).astype(np.uint8).tobytes())
    pr.stdin.close();pr.wait();return out
