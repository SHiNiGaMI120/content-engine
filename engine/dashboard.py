"""Builds the static mobile dashboard (PWA) from stories, covers, published.json, budget and last run. No server, no cost.
python -m engine.dashboard [outdir]  (default dashboard/)"""
import os,json,sys,glob,shutil
from PIL import Image
ROOT=os.getenv("ENGINE_DATA","data")
def _st(v):
    h=v.get("history",[]);prev=h[-2]["views"] if len(h)>1 else None
    return {"views":v["views"],"likes":v["likes"],"comments":v["comments"],"d":None if prev is None else v["views"]-prev}
def build(out="dashboard"):
    os.makedirs(out+"/c",exist_ok=True)
    from .cover import BRAND
    pub=json.load(open(f"{ROOT}/published.json")) if os.path.exists(f"{ROOT}/published.json") else {}
    stats=json.load(open(f"{ROOT}/stats.json")) if os.path.exists(f"{ROOT}/stats.json") else {"videos":{}}
    last=json.load(open(f"{ROOT}/last_run.json")) if os.path.exists(f"{ROOT}/last_run.json") else None
    bud=json.load(open(f"{ROOT}/budget.json")) if os.path.exists(f"{ROOT}/budget.json") else {}
    niches={};ideas=[]
    for sd in sorted(glob.glob(f"{ROOT}/stories/*/state.json")):
        s=json.load(open(sd));sid=s["id"]
        if s.get("abandoned") or s.get("idea")=="rejected": continue
        if s.get("idea") in ("proposed","approved") and not s["done"]:
            b0=BRAND.get(s["niche"],((255,200,0),(0,0,0),s["niche"]))
            ideas.append({"id":sid,"niche":s["niche"],"nname":b0[2],"color":"#%02x%02x%02x"%b0[0],"title":s["title"],"total":s["total_parts"],"status":s["idea"],"final":s.get("final_resolution"),"chars":[c["name"] for c in s["characters"]],"parts":[{"n":x["n"],"summary":x["summary"],"ending":x["ending"]} for x in s["parts"]]});continue
        parts=[]
        for n in range(1,s["total_parts"]+1):
            cv=f"{ROOT}/stories/{sid}/part{n}/cover.jpg";img=None
            if os.path.exists(cv):
                img=f"c/{sid}_{n}.jpg";im=Image.open(cv).convert("RGB");im.thumbnail((360,640));im.save(f"{out}/{img}",quality=80)
            p=pub.get(f"{sid}/{n}")
            st="public" if p and p["privacy"]=="public" else "private" if p else ("review" if n in s["done"] else "todo")
            summ=next((x["summary"] for x in s["parts"] if x["n"]==n),"")
            names={c["id"]:c["name"] for c in s["characters"]};scr=None;meta={}
            for nm in ("script","meta"):
                fp=f"{ROOT}/stories/{sid}/part{n}/{nm}.json"
                if os.path.exists(fp):
                    j=json.load(open(fp))
                    if nm=="script": scr=[{"who":names.get(x.get("speaker"),x.get("speaker")),"text":x.get("narration","")} for x in j.get("scenes",[])];meta={k:j.get(k) for k in("caption","hashtags","call_to_action","best_post_time")}
            parts.append({"n":n,"cover":img,"status":st,"yt":p and p["id"],"at":p and p["at"],"stats":p and stats["videos"].get(p["id"]) and {k:stats["videos"][p["id"]].get(k) for k in ("views","likes","comments")} and _st(stats["videos"][p["id"]]),"summary":summ,"script":scr,"caption":meta.get("caption"),"hashtags":meta.get("hashtags"),"cta":meta.get("call_to_action"),"when":meta.get("best_post_time")})
        b=BRAND.get(s["niche"],((255,200,0),(0,0,0),s["niche"]))
        niches.setdefault(s["niche"],{"name":b[2],"color":"#%02x%02x%02x"%b[0],"stories":[]})["stories"].append({"id":sid,"title":s["title"],"total":s["total_parts"],"done":len(s["done"]),"parts":parts})
    data={"ideas":ideas,"stats_at":stats.get("updated"),"niches":niches,"last_run":last,"neurons_used":bud.get("used"),"neurons_day":bud.get("day"),"images":bud.get("images")}
    json.dump(data,open(out+"/data.json","w"),ensure_ascii=False)
    for f in ("index.html","login.html","manifest.webmanifest","sw.js","icon-192.png","icon-512.png","icon-maskable.png"): shutil.copy(os.path.join(os.path.dirname(__file__),"dash",f),out)
    return out
if __name__=="__main__": print(build(*sys.argv[1:]))
