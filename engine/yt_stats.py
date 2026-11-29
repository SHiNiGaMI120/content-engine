"""Reads public stats (views/likes/comments) of our published YouTube videos with a plain API key (YT_API_KEY, read-only, free).
Appends a daily snapshot to data/stats.json. Never raises: no key or API error just leaves old stats."""
import os,json,time,urllib.request,urllib.parse
ROOT=os.getenv("ENGINE_DATA","data")
def fetch():
    key=os.getenv("YT_API_KEY")
    pubf=f"{ROOT}/published.json"
    if not key or not os.path.exists(pubf): return None
    pub=json.load(open(pubf));ids=sorted({p["id"] for p in pub.values() if p.get("platform")=="youtube"})
    if not ids: return None
    try:
        u="https://www.googleapis.com/youtube/v3/videos?"+urllib.parse.urlencode({"part":"statistics,status","id":",".join(ids[:50]),"key":key})
        items=json.load(urllib.request.urlopen(u,timeout=30))["items"]
    except Exception as e:
        print("stats failed:",type(e).__name__);return None
    sf=f"{ROOT}/stats.json";st=json.load(open(sf)) if os.path.exists(sf) else {"videos":{}}
    day=time.strftime("%Y-%m-%d")
    for it in items:
        s=it["statistics"];v=st["videos"].setdefault(it["id"],{"history":[]})
        cur={"views":int(s.get("viewCount",0)),"likes":int(s.get("likeCount",0)),"comments":int(s.get("commentCount",0))}
        v.update(cur);v["privacy"]=it["status"].get("privacyStatus")
        v["history"]=[h for h in v["history"] if h["day"]!=day]+[{"day":day,**cur}]
    st["updated"]=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
    json.dump(st,open(sf,"w"));return st
if __name__=="__main__": print(bool(fetch()))
