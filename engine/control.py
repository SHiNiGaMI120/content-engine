"""Actions requested from the dashboard (run by .github/workflows/control.yml).
python -m engine.control approve|reject|edit|generate   (inputs via env: C_STORY C_PART C_TEXT C_NICHE)
approve -> publish PUBLIC on YouTube (only reached from an explicit tap + confirm in the panel)."""
import os,sys,json,subprocess,datetime
from . import story,daily
ROOT=os.getenv("ENGINE_DATA","data")
def pdir(sid,n): return os.path.join(story.sdir(sid),f"part{n}")
def fetch_video(sid,n):
    d=pdir(sid,n);os.makedirs(d,exist_ok=True);f=f"{d}/part{n}.mp4"
    if not os.path.exists(f): subprocess.run(["gh","release","download",f"v-{sid}-part{n}","-p",f"part{n}.mp4","-D",d,"--clobber"],check=True)
    return f
def published(sid,n):
    pf=f"{ROOT}/published.json";return (json.load(open(pf)) if os.path.exists(pf) else {}).get(f"{sid}/{n}")
def approve(sid,n,sched=False):
    from . import youtube
    if published(sid,n): return f"already published: {published(sid,n)['id']}"
    s=story.load(sid);assert n in s["done"],"part not built"
    f=fetch_video(sid,n);mp=f"{pdir(sid,n)}/meta.json";meta=json.load(open(mp)) if os.path.exists(mp) else None
    vid,m=youtube.upload_story(s,n,f,meta,"public",schedule=sched);return f"published https://www.youtube.com/watch?v={vid}"
def regen(sid,n,note=None):
    s=story.load(sid)
    if published(sid,n): raise SystemExit("part already published on YouTube; delete it in Studio first")
    if n<1 or n>s["total_parts"] or n>len(s["done"])+1 or any(x>n for x in s["done"]): raise SystemExit("only the latest part can be regenerated")
    base=None;sp=f"{pdir(sid,n)}/script.json"
    if note and os.path.exists(sp): base=json.load(open(sp))
    s["done"]=[x for x in s["done"] if x<n];s["recaps"]=s["recaps"][:n-1];story.save(s)
    import shutil;shutil.rmtree(pdir(sid,n),ignore_errors=True);os.makedirs(pdir(sid,n))
    sc=story.write_part(s,n,note,base);json.dump(sc,open(f"{pdir(sid,n)}/draft.json","w"),ensure_ascii=False)
    story.build_part(s,n,sc);return f"rebuilt part {n}"
def generate(niche,idea=None):
    s=daily._plan(niche,idea) if idea else daily.pick_niche(niche)
    story.make_next(s);return f"generated {s['id']} part {len(s['done'])}"
def _restore_refs(s):
    import shutil
    sd=os.path.join(os.path.dirname(daily.CFG),"data","seeds",s["niche"])
    os.makedirs(os.path.join(story.sdir(s["id"]),"refs"),exist_ok=True)
    for c in s["characters"]:
        f=os.path.join(sd,c["id"]+".png")
        if s["niche"]!="veg_market" and os.path.exists(f): shutil.copy(f,os.path.join(story.sdir(s["id"]),"refs",c["id"]+".png"))
def propose(niche,count=3):
    import shutil
    have=sum(1 for i in story.list_stories() if story.load(i).get("idea")=="proposed" and story.load(i)["niche"]==niche)
    made=0
    for _ in range(max(0,count-have)):
        try:
            s=daily._plan(niche);s["idea"]="proposed";story.save(s);shutil.rmtree(os.path.join(story.sdir(s["id"]),"refs"),ignore_errors=True);made+=1
        except Exception as e: print("propose failed:",repr(e)[:150])
    return f"{niche}: {made} new ideas ({have} already waiting)"
def topup():
    return "; ".join(propose(k,3) for k in list(story.NICHES))
def idea_set(sid,status):
    s=story.load(sid)
    if s["done"]: raise SystemExit("story already started")
    s["idea"]=status
    if status=="approved": _restore_refs(s)
    story.save(s);return f"{sid} {status}"
def idea_edit(sid,text):
    from . import providers
    s=story.load(sid)
    if s["done"]: raise SystemExit("story already started")
    keep={k:s[k] for k in("title","total_parts","parts","final_resolution")}
    if s["niche"]=="veg_market": keep["characters"]=s["characters"]
    r=providers.llm_json("Here is a planned short-video story (JSON). Apply the owner's change request and return the SAME JSON structure with all fields (title, total_parts, parts[{n,summary,ending}], final_resolution"+(", characters" if "characters" in keep else "")+"), keeping everything else consistent. Every part except the last ends on a cliffhanger. Keep Arabic. Do not rename or alter existing character ids.\nCURRENT:\n"+json.dumps(keep,ensure_ascii=False)+"\nOWNER CHANGE REQUEST: "+text)
    if len(r.get("parts",[]))!=int(r.get("total_parts",0)): raise SystemExit("edit produced inconsistent parts; unchanged")
    for k in keep:
        if k in r: s[k]=r[k]
    s["idea"]="proposed";story.save(s);return f"{sid} edited"
if __name__=="__main__":
    a=sys.argv[1];e=os.environ;sid=e.get("C_STORY") or None;n=int(e.get("C_PART") or 0);txt=(e.get("C_TEXT") or "").strip()[:1500] or None
    try:
        msg={"approve":lambda:approve(sid,n,(txt or "")=="slot"),"reject":lambda:regen(sid,n,None),"edit":lambda:regen(sid,n,txt),"generate":lambda:generate(e.get("C_NICHE"),txt),"propose":lambda:propose(e.get("C_NICHE"),3),"topup":topup,"idea_approve":lambda:idea_set(sid,"approved"),"idea_reject":lambda:idea_set(sid,"rejected"),"idea_edit":lambda:idea_edit(sid,txt)}[a]()
        ok=True
    except SystemExit as x: msg=str(x);ok=False
    json.dump({"action":a,"story":sid,"part":n,"ok":ok,"msg":msg,"at":datetime.datetime.now().astimezone().isoformat(timespec="seconds")},open(f"{ROOT}/last_control.json","w"),ensure_ascii=False)
    print(msg);sys.exit(0 if ok else 1)
