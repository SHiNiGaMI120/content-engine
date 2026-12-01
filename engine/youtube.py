"""YouTube publisher (resumable upload). Only call after the user approved that exact video. Default privacy is private."""
import os,json,requests
def token():
    r=requests.post("https://oauth2.googleapis.com/token",data={"client_id":os.environ["YT_CLIENT_ID"],"client_secret":os.environ["YT_CLIENT_SECRET"],"refresh_token":os.environ["YT_REFRESH_TOKEN"],"grant_type":"refresh_token"},timeout=30)
    r.raise_for_status();return r.json()["access_token"]
def upload(path,title,description="",tags=None,privacy="private",short=True,publish_at=None):
    h={"Authorization":"Bearer "+token(),"Content-Type":"application/json; charset=UTF-8","X-Upload-Content-Type":"video/mp4"}
    body={"snippet":{"title":(title+(" #Shorts" if short and "#shorts" not in title.lower() else ""))[:100],"description":description[:4900],"tags":tags or [],"categoryId":"24"},"status":{"privacyStatus":("private" if publish_at else privacy),"selfDeclaredMadeForKids":False,**({"publishAt":publish_at} if publish_at else {})}}
    r=requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",headers=h,data=json.dumps(body),timeout=60);r.raise_for_status()
    u=r.headers["Location"]
    with open(path,"rb") as f: r=requests.put(u,data=f,headers={"Content-Type":"video/mp4"},timeout=900)
    r.raise_for_status();return r.json()["id"]
def next_slot(niche):
    """Fixed per-niche daily posting slot (schedule.json post_slots, Cairo time) -> next occurrence as UTC ISO for YouTube publishAt."""
    import datetime,zoneinfo
    sc=json.load(open(os.path.join(os.path.dirname(os.path.dirname(__file__)),"schedule.json")))
    hh,mm=(sc.get("post_slots",{}).get(niche) or sc.get("post_times",["19:00"])[0]).split(":")
    tz=zoneinfo.ZoneInfo(sc.get("timezone","Africa/Cairo"));now=datetime.datetime.now(tz)
    t=now.replace(hour=int(hh),minute=int(mm),second=0,microsecond=0)
    if t<=now+datetime.timedelta(minutes=20): t+=datetime.timedelta(days=1)
    return t.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
def comment(vid,text):
    """Best effort first comment (the API cannot pin it: pin manually in Studio). Needs the youtube.force-ssl scope on the token."""
    try:
        r=requests.post("https://www.googleapis.com/youtube/v3/commentThreads?part=snippet",headers={"Authorization":"Bearer "+token(),"Content-Type":"application/json"},data=json.dumps({"snippet":{"videoId":vid,"topLevelComment":{"snippet":{"textOriginal":text}}}}),timeout=60)
        return "ok" if r.status_code==200 else f"{r.status_code} {r.text[:120]}"
    except Exception as e: return repr(e)[:120]
def upload_story(s,part,path,meta=None,privacy="private",schedule=False):
    """Auto-writes title/description/hashtags (publish_meta) and uploads. Call only after the user approved this video."""
    from . import publish_meta
    m=publish_meta.build(s,part,meta)
    pa=next_slot(s["niche"]) if schedule else None
    vid=upload(path,m["title"],m["description"],m["tags"],privacy,publish_at=pa)
    m["publish_at"]=pa
    m["comment"]=comment(vid,m["pinned_comment"]) if m.get("pinned_comment") else "none"
    cv=os.path.join(os.path.dirname(path),"cover.jpg")
    m["thumbnail"]=set_thumbnail(vid,cv) if os.path.exists(cv) else "no cover"
    try:
        import datetime
        pf=os.path.join(os.getenv("ENGINE_DATA","data"),"published.json");d=json.load(open(pf)) if os.path.exists(pf) else {}
        d[f"{s['id']}/{part}"]={"platform":"youtube","id":vid,"privacy":("scheduled "+pa if pa else privacy),"pinned_comment":m.get("pinned_comment"),"comment_status":m.get("comment"),"at":datetime.datetime.now().astimezone().isoformat(timespec="seconds")};json.dump(d,open(pf,"w"),indent=1)
    except Exception: pass
    return vid,m
def set_thumbnail(vid,cover):
    """Best effort: custom thumbnails may need the channel to be verified; never fails the upload."""
    try:
        r=requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set",params={"videoId":vid},headers={"Authorization":"Bearer "+token(),"Content-Type":"image/jpeg"},data=open(cover,"rb"),timeout=60)
        return "ok" if r.status_code==200 else f"{r.status_code} {r.text[:120]}"
    except Exception as e: return repr(e)[:120]
