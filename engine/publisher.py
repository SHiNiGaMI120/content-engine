"""Publishers. Each needs credentials in env (saved by the user via a secure vault link, never chat).
posting_mode in schedule.json: off | approve (default: you reply /approve <story> <part> in Telegram) | auto."""
import os,requests
class NotConnected(Exception): pass
def youtube(path,title,desc):
    """Needs: Google Cloud project with YouTube Data API v3, OAuth client id/secret + a refresh token of the channel owner."""
    ids=[os.getenv(k) for k in("YT_CLIENT_ID","YT_CLIENT_SECRET","YT_REFRESH_TOKEN")]
    if not all(ids): raise NotConnected("youtube")
    tok=requests.post("https://oauth2.googleapis.com/token",data={"client_id":ids[0],"client_secret":ids[1],"refresh_token":ids[2],"grant_type":"refresh_token"}).json()["access_token"]
    h={"Authorization":"Bearer "+tok,"Content-Type":"application/json"}
    meta={"snippet":{"title":title[:95]+" #Shorts","description":desc,"categoryId":"24"},"status":{"privacyStatus":"public","selfDeclaredMadeForKids":False}}
    r=requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",headers=h,json=meta);r.raise_for_status()
    u=requests.put(r.headers["Location"],data=open(path,"rb"),headers={"Content-Type":"video/mp4"});u.raise_for_status();return u.json()["id"]
def tiktok(*a): raise NotConnected("tiktok")      # Content Posting API: app + user OAuth; unaudited apps post private only
def instagram(*a): raise NotConnected("instagram")  # Graph API: professional account, access token, public video URL
def facebook(*a): raise NotConnected("facebook")    # Pages API: Page access token
PUB={"youtube":youtube,"tiktok":tiktok,"instagram":instagram,"facebook":facebook}
def publish(platforms,path,title,desc=""):
    res={}
    for p,on in platforms.items():
        if on:
            try: res[p]=PUB[p](path,title,desc)
            except NotConnected as e: res[p]="not connected"
            except Exception as e: res[p]="error: "+str(e)[:100]
    return res
