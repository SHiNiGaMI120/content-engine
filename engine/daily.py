import os
"""Daily generation loop: rotates niches, continues unfinished series first, then asks for approval. Run by bot.py scheduler thread."""
import json,os,datetime
from . import story
CFG=os.path.join(os.path.dirname(os.path.dirname(__file__)),"schedule.json")
def cfg(): return json.load(open(CFG))
def pick(c):
    ids=story.list_stories();st=[story.load(i) for i in ids]
    if c["continue_series_first"]:
        open_=[s for s in st if not s.get("abandoned") and len(s["done"])<s["total_parts"]]
        if open_: return open_[0]
    used=sum(1 for s in st);niche=c["niche_rotation"][used%len(c["niche_rotation"])]
    return _plan(niche)
def _plan(niche,idea=None):
    f=os.path.join(os.path.dirname(CFG),"data","seeds",niche+".json")
    cast=json.load(open(f)) if os.path.exists(f) and niche!="veg_market" else None  # veg_market: fresh cast per story
    root=os.path.dirname(CFG)
    for c in cast or []:
        if c.get("ref") and not os.path.isabs(c["ref"]): c["ref"]=os.path.join(root,c["ref"])
    return story.plan(niche,idea,cast) if cast else story.plan(niche,idea)
def pick_niche(niche):
    """open series first (started parts), then the oldest APPROVED idea, else a new engine-invented story (seeded cast if data/seeds/<niche>.json exists)."""
    appr=None
    for i in story.list_stories():
        s=story.load(i)
        if s["niche"]!=niche or s.get("abandoned") or s.get("idea") in ("proposed","rejected") or len(s["done"])>=s["total_parts"]: continue
        if s["done"]: return s
        if appr is None: appr=s
    return appr or _plan(niche)
ERRORS=[]
def run_batch(progress=print):
    """One video per niche per day, but only as many as the free neuron budget affords. Surplus niches are skipped, never paid for."""
    from . import budget,cf,poll,agnes
    c=cfg();out=[];skipped=[]
    rot=c["niche_rotation"]
    import time as _t;_t0=_t.time()
    for k in range(c.get("videos_per_day",c["parts_per_day"])):
        if _t.time()-_t0>float(os.getenv('MAX_START_MIN','70'))*60: ERRORS.append((rot[k%len(rot)],'skipped: run time budget used, will be built next run'));continue
        if rot[k%len(rot)] in [x.strip() for x in os.getenv('SKIP_NICHES','').split(',') if x.strip()]: continue
        if budget.videos_affordable()<1 and not (poll.available() or agnes.available()): ERRORS.append((rot[k%len(rot)],'OverBudget: Cloudflare free neurons used up, no fallback'));skipped.append(k);continue
        try:
            s=pick_niche(rot[k%len(rot)]);out.append((s,story.make_next(s,progress)))
        except cf.OverBudget: ERRORS.append((rot[k%len(rot)],'OverBudget: Cloudflare refused (429), fallback unavailable'));skipped.append(k);break
        except Exception as e:
            import traceback;traceback.print_exc();ERRORS.append((rot[k%len(rot)],repr(e)[:300]));skipped.append(k)
    return out,skipped
def run_once(progress=print):
    s=pick(cfg());return s,story.make_next(s,progress)
