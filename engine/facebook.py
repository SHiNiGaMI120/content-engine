"""Facebook Page publisher (Graph API v21): reels first, plain video as fallback.

Needs, from the user:
  FB_PAGE_ID     the numeric id of the Page (not the profile.php url)
  FB_PAGE_TOKEN  a PAGE access token with pages_manage_posts (+ pages_read_engagement)
Both are free; the token comes from the Page's Meta app or Graph API Explorer.

Only call after the user approved that exact video.
"""
import os, json, requests

GRAPH = "https://graph.facebook.com/v21.0"
UPLOAD = "https://rupload.facebook.com/video-upload/v21.0"


def _tok():
    t = os.getenv("FB_PAGE_TOKEN")
    if not t:
        raise RuntimeError("FB_PAGE_TOKEN missing")
    return t


def _pid(page_id=None):
    p = page_id or os.getenv("FB_PAGE_ID")
    if not p:
        raise RuntimeError("FB_PAGE_ID missing")
    return p


def post_reel(path, description="", page_id=None, state="PUBLISHED"):
    """Three-step reels upload: start -> binary upload -> finish. Returns the video id."""
    pid, tok = _pid(page_id), _tok()
    size = os.path.getsize(path)
    r = requests.post(f"{GRAPH}/{pid}/video_reels",
                      data={"upload_phase": "start", "access_token": tok}, timeout=60)
    r.raise_for_status()
    d = r.json()
    vid = d["video_id"]
    up = d.get("upload_url") or f"{UPLOAD}/{vid}"
    with open(path, "rb") as f:
        r = requests.post(up, headers={"Authorization": "OAuth " + tok,
                                       "offset": "0", "file_size": str(size)},
                          data=f, timeout=1800)
    r.raise_for_status()
    r = requests.post(f"{GRAPH}/{pid}/video_reels",
                      data={"upload_phase": "finish", "video_id": vid,
                            "video_state": state, "description": description,
                            "access_token": tok}, timeout=120)
    r.raise_for_status()
    return vid


def post_video(path, description="", page_id=None, published=True):
    """Fallback for accounts where reels are not available: normal Page video upload."""
    pid, tok = _pid(page_id), _tok()
    with open(path, "rb") as f:
        r = requests.post(f"{GRAPH}/{pid}/videos",
                          data={"description": description,
                                "published": "true" if published else "false",
                                "access_token": tok},
                          files={"source": f}, timeout=1800)
    r.raise_for_status()
    return r.json()["id"]


def permalink(vid):
    try:
        r = requests.get(f"{GRAPH}/{vid}", params={"fields": "permalink_url",
                                                   "access_token": _tok()}, timeout=30)
        return r.json().get("permalink_url")
    except Exception:
        return None
