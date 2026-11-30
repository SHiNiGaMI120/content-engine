"""Cloudflare Workers AI image generation with reference images (flux-2-klein-4b). Tested live 2026-11-29: works, consistent characters.
Env: CF_ACCOUNT_ID, CF_API_TOKEN. Neuron cost is measured from the response/headers when present, else estimated from tiles."""
import os,base64,requests,math
from . import budget
MODEL=os.getenv("CF_IMAGE_MODEL","@cf/black-forest-labs/flux-2-klein-4b")
W,H=int(os.getenv("CF_W","512")),int(os.getenv("CF_H","896"))
def estimate(nrefs,w=W,h=H):
    # measured 2026-11-29: 512x896 = 109.57 neurons with 1 ref, 114.94 with 2 refs (cf-ai-neurons header)
    return int(math.ceil(w/512)*math.ceil(h/512)*(26.05*1.0)+0) if False else int(95.0+14.6*max(nrefs,0)) if (w,h)==(512,896) else int(math.ceil(w/512)*math.ceil(h/512)*(26.05+5.37*nrefs))
class OverBudget(Exception): pass
_ERR=[0]
def image(prompt,refs,out):
    if _ERR[0]>=2: raise OverBudget('Cloudflare erroring (timeouts/5xx), disabled for this run')
    est=estimate(len(refs))
    if not budget.can_afford(est): raise OverBudget(f"free neuron budget reached ({budget.used()} used)")
    acc,tok=os.environ["CF_ACCOUNT_ID"],os.environ["CF_API_TOKEN"]
    files={"prompt":(None,prompt),"width":(None,str(W)),"height":(None,str(H))}
    for i,r in enumerate(refs[:4]): files[f"input_image_{i}"]=(os.path.basename(r),open(r,"rb"),"image/png")
    def post(f): return requests.post(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{MODEL}",headers={"Authorization":"Bearer "+tok},files=f,timeout=75)
    try: r=post(files)
    except Exception: _ERR[0]+=1;raise
    if r.status_code>=500: _ERR[0]+=1
    for k in (1,2,3):
        if r.status_code!=400: break
        print("CF 400:",r.text[:300].replace(tok,"***"),flush=True)
        for i,x in enumerate(refs[:4]): files[f"input_image_{i}"]=(os.path.basename(x),open(x,"rb"),"image/png")
        files["prompt"]=(None,prompt[:700] if k==1 else prompt[:350] if k==2 else prompt.split(". ")[0][:200]+". Calm friendly mood, soft warm light, no danger, vertical 9:16.")
        r=post(files)
    if r.status_code==429 or r.status_code==402: raise OverBudget("Cloudflare says free quota is used")
    r.raise_for_status();j=r.json();img=(j.get("result") or {}).get("image")
    if not img: raise RuntimeError("no image in response: "+str(j)[:200])
    open(out,"wb").write(base64.b64decode(img))
    try: real=float(r.headers.get("cf-ai-neurons"))
    except Exception: real=est
    budget.record(int(round(real)));return out
