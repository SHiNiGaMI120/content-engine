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
    return upload(path,m["title"],m["description"],m["tags"],privacy),m
