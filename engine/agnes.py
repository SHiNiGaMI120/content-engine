"""Free fallback #1 after Cloudflare: Agnes AI image model (agnes-image-2.5-flash), $0 'Angel User Trial' price per docs
(https://www.agnes-ai.com/en/docs/pricing), image-to-image with several references, native 9:16 (736x1312 at 1K).
Needs AGNES_API_KEY. Hard cap AGNES_MAX_IMAGES per run. Output is resized to the engine's CF_W x CF_H."""
import os,base64,io,requests,time
MODEL=os.getenv("AGNES_MODEL","agnes-image-2.5-flash")
W,H=int(os.getenv("CF_W","512")),int(os.getenv("CF_H","896"))
_n=[0];_dead=[False]
class AgnesError(Exception): pass
def available(): return bool(os.getenv("AGNES_API_KEY")) and not _dead[0] and _n[0]<int(os.getenv("AGNES_MAX_IMAGES","150"))
def image(prompt,refs,out):
    k=os.environ["AGNES_API_KEY"]
    body={"model":MODEL,"prompt":prompt[:3500],"size":"1K","ratio":"9:16","extra_body":{"response_format":"b64_json"}}
    if refs: body["extra_body"]["image"]=["data:image/png;base64,"+base64.b64encode(open(r,"rb").read()).decode() for r in refs[:4]]
    else: body["return_base64"]=True
    r=None
    for t in range(3):
        r=requests.post("https://apihub.agnes-ai.com/v1/images/generations",headers={"Authorization":"Bearer "+k},json=body,timeout=240)
        if r.status_code in (401,402,403): _dead[0]=True;raise AgnesError(f"Agnes refused {r.status_code}: {r.text[:200].replace(k,'***')}")
        if r.status_code in (429,500,502,503,504): time.sleep(6*(t+1));continue
        break
    if r.status_code>=300: raise AgnesError(f"Agnes {r.status_code}: {r.text[:200].replace(k,'***')}")
    d=r.json()["data"][0]
    raw=base64.b64decode(d["b64_json"]) if d.get("b64_json") else requests.get(d["url"],timeout=120).content
    from PIL import Image
    im=Image.open(io.BytesIO(raw)).convert("RGB")
    if im.size!=(W,H): im=im.resize((W,H),Image.LANCZOS)
    im.save(out,"PNG");_n[0]+=1;return out
