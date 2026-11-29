"""Hard free-budget guard. Cloudflare Workers AI free = 10,000 neurons/day (resets 00:00 UTC). We never exceed it: the job
skips surplus scenes/videos instead of paying or lowering quality. Measured usage is logged so estimates become real numbers."""
import json,os,datetime
F=os.path.join(os.getenv("ENGINE_DATA","data"),"budget.json")
DAILY=int(os.getenv("NEURON_DAILY_CAP","10000"));RESERVE=int(os.getenv("NEURON_RESERVE","600"))  # keep headroom
def _load():
    d=json.load(open(F)) if os.path.exists(F) else {}
    today=datetime.datetime.utcnow().strftime("%Y-%m-%d")
    if d.get("day")!=today: d={"day":today,"used":0,"images":0,"rejected":0,"log":d.get("log",[])[-200:]}
    return d
def used(): return _load()["used"]
def remaining(): return DAILY-RESERVE-_load()["used"]
def can_afford(est): return remaining()>=est
def record(neurons,ok=True):
    d=_load();d["used"]+=neurons;d["images"]+=1;d["rejected"]+= 0 if ok else 1
    d["log"].append([datetime.datetime.utcnow().isoformat(timespec="seconds"),neurons,ok])
    os.makedirs(os.path.dirname(F) or ".",exist_ok=True);json.dump(d,open(F,"w"))
def avg_cost(default=115):
    l=_load()["log"];x=[n for _,n,_ in l[-30:] if n]
    return int(sum(x)/len(x)) if x else default
def videos_affordable(scenes=8,retry=1.25): return int(remaining()//(avg_cost()*scenes*retry))
