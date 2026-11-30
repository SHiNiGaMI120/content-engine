"""Free fallback image provider: Pollinations, same model (flux.2-klein-4b), reference images via /v1/images/edits.
Used only when Cloudflare refuses (OverBudget). Needs POLLINATIONS_API_KEY (account with one-time free Quest credit, no card).
Hard cap POLL_MAX_IMAGES per run so we never go beyond the free credit."""
import os,base64,requests,time
MODEL=os.getenv("POLL_MODEL","black-forest-labs/flux.2-klein-4b")
W,H=os.getenv("CF_W","512"),os.getenv("CF_H","896")
_n=[0]
class PollError(Exception): pass
def available(): return bool(os.getenv("POLLINATIONS_API_KEY")) and _n[0]<int(os.getenv("POLL_MAX_IMAGES","120"))
def image(prompt,refs,out):
    k=os.environ["POLLINATIONS_API_KEY"];h={"Authorization":"Bearer "+k}
    body={"model":MODEL,"prompt":prompt[:3000],"size":f"{W}x{H}","n":1,"response_format":"b64_json"}
    if refs: body["image"]=[{"image_url":"data:image/png;base64,"+base64.b64encode(open(r,"rb").read()).decode()} for r in refs[:4]]
    ep="edits" if refs else "generations"
    for t in range(3):
        r=requests.post(f"https://gen.pollinations.ai/v1/images/{ep}",headers=h,json=body,timeout=180)
        if r.status_code in (402,401,403): raise PollError(f"Pollinations refused {r.status_code}: {r.text[:200].replace(k,'***')}")
        if r.status_code in (429,500,502,503,504): time.sleep(5*(t+1));continue
        break
    if r.status_code>=300: raise PollError(f"Pollinations {r.status_code}: {r.text[:200].replace(k,'***')}")
    d=r.json()["data"][0]
    if d.get("b64_json"): open(out,"wb").write(base64.b64decode(d["b64_json"]))
    else: open(out,"wb").write(requests.get(d["url"],timeout=120).content)
    _n[0]+=1;return out
