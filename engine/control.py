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
def approve(sid,n):
    from . import youtube
    if published(sid,n): return f"already published: {published(sid,n)['id']}"
    s=story.load(sid);assert n in s["done"],"part not built"
    f=fetch_video(sid,n);mp=f"{pdir(sid,n)}/meta.json";meta=json.load(open(mp)) if os.path.exists(mp) else None
    vid,m=youtube.upload_story(s,n,f,meta,"public");return f"published https://www.youtube.com/watch?v={vid}"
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
if __name__=="__main__":
    a=sys.argv[1];e=os.environ;sid=e.get("C_STORY") or None;n=int(e.get("C_PART") or 0);txt=(e.get("C_TEXT") or "").strip()[:1500] or None
    try:
        msg={"approve":lambda:approve(sid,n),"reject":lambda:regen(sid,n,None),"edit":lambda:regen(sid,n,txt),"generate":lambda:generate(e.get("C_NICHE"),txt)}[a]()
        ok=True
    except SystemExit as x: msg=str(x);ok=False
    json.dump({"action":a,"story":sid,"part":n,"ok":ok,"msg":msg,"at":datetime.datetime.now().astimezone().isoformat(timespec="seconds")},open(f"{ROOT}/last_control.json","w"),ensure_ascii=False)
    print(msg);sys.exit(0 if ok else 1)
