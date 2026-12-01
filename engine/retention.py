"""Manual hook log: python -m engine.retention <story/part> <stayed_pct> <swiped_pct> [avg_view_s] [hook_style]
Copy the two numbers from YouTube Studio > Content > the Short > Analytics. Appends to data/retention.json."""
import sys,json,os,datetime
f=os.path.join(os.getenv("ENGINE_DATA","data"),"retention.json")
if __name__=="__main__":
    k,st,sw=sys.argv[1:4];ex=sys.argv[4:]
    d=json.load(open(f)) if os.path.exists(f) else []
    d.append({"video":k,"stayed_pct":float(st),"swiped_pct":float(sw),"avg_view_s":float(ex[0]) if ex else None,"hook_style":ex[1] if len(ex)>1 else None,"at":datetime.date.today().isoformat()})
    json.dump(d,open(f,"w"),indent=1);print(len(d),"entries");best=sorted(d,key=lambda x:-x["stayed_pct"])[:3];print("top:",[(b["video"],b["stayed_pct"],b["hook_style"]) for b in best])
