"""YouTube publisher (resumable upload). Only call after the user approved that exact video. Default privacy is private."""
import os,json,requests
def token():
    r=requests.post("https://oauth2.googleapis.com/token",data={"client_id":os.environ["YT_CLIENT_ID"],"client_secret":os.environ["YT_CLIENT_SECRET"],"refresh_token":os.environ["YT_REFRESH_TOKEN"],"grant_type":"refresh_token"},timeout=30)
    r.raise_for_status();return r.json()["access_token"]
def upload(path,title,description="",tags=None,privacy="private",short=True):
    h={"Authorization":"Bearer "+token(),"Content-Type":"application/json; charset=UTF-8","X-Upload-Content-Type":"video/mp4"}
    body={"snippet":{"title":(title+(" #Shorts" if short and "#shorts" not in title.lower() else ""))[:100],"description":description[:4900],"tags":tags or [],"categoryId":"24"},"status":{"privacyStatus":privacy,"selfDeclaredMadeForKids":False}}
    r=requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",headers=h,data=json.dumps(body),timeout=60);r.raise_for_status()
    u=r.headers["Location"]
    with open(path,"rb") as f: r=requests.put(u,data=f,headers={"Content-Type":"video/mp4"},timeout=900)
    r.raise_for_status();return r.json()["id"]
def upload_story(s,part,path,meta=None,privacy="private"):
    """Auto-writes title/description/hashtags (publish_meta) and uploads. Call only after the user approved this video."""
    from . import publish_meta
    m=publish_meta.build(s,part,meta)
    vid=upload(path,m["title"],m["description"],m["tags"],privacy)
    cv=os.path.join(os.path.dirname(path),"cover.jpg")
    m["thumbnail"]=set_thumbnail(vid,cv) if os.path.exists(cv) else "no cover"
    try:
        import datetime
        pf=os.path.join(os.getenv("ENGINE_DATA","data"),"published.json");d=json.load(open(pf)) if os.path.exists(pf) else {}
        d[f"{s['id']}/{part}"]={"platform":"youtube","id":vid,"privacy":privacy,"at":datetime.datetime.now().astimezone().isoformat(timespec="seconds")};json.dump(d,open(pf,"w"),indent=1)
    except Exception: pass
    return vid,m
def set_thumbnail(vid,cover):
    """Best effort: custom thumbnails may need the channel to be verified; never fails the upload."""
    try:
        r=requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set",params={"videoId":vid},headers={"Authorization":"Bearer "+token(),"Content-Type":"image/jpeg"},data=open(cover,"rb"),timeout=60)
        return "ok" if r.status_code==200 else f"{r.status_code} {r.text[:120]}"
    except Exception as e: return repr(e)[:120]
