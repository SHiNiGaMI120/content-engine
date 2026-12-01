"""LLM + image providers. Real: Gemini (needs GEMINI_API_KEY, free tier). Mock: offline test."""
import os,json,base64,requests,re
TEXT_MODEL=os.getenv("TEXT_MODEL","gemini-3.1-flash-lite")  # free tier per Google pricing page, Nov 2026
IMG_MODEL=os.getenv("IMAGE_MODEL","gemini-3.1-flash-lite-image")  # NOT free: only used if IMAGE_PROVIDER=gemini
def _key(): 
    k=os.getenv("GEMINI_API_KEY")
    if not k: raise RuntimeError("GEMINI_API_KEY missing")
    return k
_last=[0.0]
_storm=[0]
def _post(model,body):
    """Gemini free tier is rate limited per minute: pace calls (GEMINI_MIN_GAP s apart) and back off on 429/5xx.
    After 6 throttled responses in one process, consider Gemini down for this run and raise at once so
    callers fall back to Pollinations instead of burning minutes per call."""
    import time
    if _storm[0]>=6: raise RuntimeError("Gemini storming, disabled for this run")
    gap=float(os.getenv("GEMINI_MIN_GAP","4.2"))
    vis=len(json.dumps(body))>20000
    waits=[0,8,20]
    r=None
    for _t,w in enumerate(waits):
        if w: time.sleep(w)
        d=_last[0]+gap-time.time()
        if d>0: time.sleep(d)
        _last[0]=time.time()
        try: r=requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",headers={"x-goog-api-key":_key()},json=body,timeout=(60 if vis else 180))
        except requests.exceptions.RequestException as e:
            if _t==len(waits)-1: raise
            continue
        if r.status_code not in (429,500,502,503,504): break
        print("Gemini",r.status_code,"retry",_t+1,flush=True)
        if r.status_code==429: _storm[0]+=1
    r.raise_for_status();return r.json()
_plast=[0.0]
def _loads(t):
    t=t.strip()
    if t.startswith("```"): t=re.sub(r"^```[a-zA-Z]*\n?|```$","",t).strip()
    return json.loads(t)
def _jpeg_b64(path,maxw=640):
    from PIL import Image
    import io
    im=Image.open(path).convert("RGB")
    if im.width>maxw: im=im.resize((maxw,int(im.height*maxw/im.width)))
    buf=io.BytesIO();im.save(buf,"JPEG",quality=82)
    return base64.b64encode(buf.getvalue()).decode()
def _poll_chat(parts,temperature=0.9):
    """Pollinations OpenAI-compatible free text/vision fallback (gen.pollinations.ai)."""
    import time
    k=os.getenv("POLLINATIONS_API_KEY")
    if not k: raise RuntimeError("POLLINATIONS_API_KEY missing")
    d=_plast[0]+2.0-time.time()
    if d>0: time.sleep(d)
    _plast[0]=time.time()
    content=[]
    for p in parts:
        if "text" in p: content.append({"type":"text","text":p["text"]})
        else: content.append({"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+p["image_b64"]}})
    r=requests.post("https://gen.pollinations.ai/v1/chat/completions",headers={"Authorization":"Bearer "+k},json={"model":"openai","messages":[{"role":"user","content":content}],"response_format":{"type":"json_object"},"temperature":temperature},timeout=180)
    r.raise_for_status()
    return _loads(r.json()["choices"][0]["message"]["content"])
def llm_json(prompt,schema_hint=""):
    if os.getenv("PROVIDER")=="mock" or os.getenv("TEXT_MOCK"): return json.load(open(os.path.join(os.environ["MOCK_DIR"],"script.json" if "Write part" in prompt else "plan.json")))
    try:
        j=_post(TEXT_MODEL,{"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json","temperature":0.9}})
        return json.loads(j["candidates"][0]["content"]["parts"][0]["text"])
    except Exception as e:
        print("Gemini text failed:",repr(e)[:160],"-> Pollinations text fallback",flush=True)
        return _poll_chat([{"text":prompt}])
def vision_json(prompt,image_path,extra=None):
    if os.getenv("PROVIDER")=="mock" or os.getenv("TEXT_MOCK") or (not os.getenv("GEMINI_API_KEY") and not os.getenv("POLLINATIONS_API_KEY")): return None
    try:
        parts=[{"text":prompt}]
        for pth in list(extra or [])+[image_path]:
            parts.append({"inline_data":{"mime_type":"image/png","data":base64.b64encode(open(pth,"rb").read()).decode()}})
        j=_post(TEXT_MODEL,{"contents":[{"parts":parts}],"generationConfig":{"responseMimeType":"application/json"}})
        return json.loads(j["candidates"][0]["content"]["parts"][0]["text"])
    except Exception as e:
        print("Gemini vision failed:",repr(e)[:160],"-> Pollinations vision fallback",flush=True)
        try: return _poll_chat([{"text":prompt}]+[{"image_b64":_jpeg_b64(x)} for x in list(extra or [])+[image_path]],temperature=0.2)
        except Exception as e2: print("Pollinations vision failed:",repr(e2)[:160],flush=True); return None
def image(prompt,refs,out):
    if os.getenv("IMAGE_PROVIDER","cloudflare")=="cloudflare" and os.getenv("PROVIDER")!="mock":
        from . import cf,poll,agnes
        try: return cf.image(prompt,refs,out)
        except Exception as _e:
            if not (agnes.available() or poll.available()): raise
            if not isinstance(_e,cf.OverBudget): print("Cloudflare error, using fallback:",repr(_e)[:150],flush=True)
        if agnes.available():
            try:
                print("Cloudflare refused -> Agnes fallback",flush=True);return agnes.image(prompt,refs,out)
            except Exception as e: print("Agnes failed:",repr(e)[:200],flush=True)
        if poll.available():
            print("-> Pollinations fallback",flush=True);return poll.image(prompt,refs,out)
        raise cf.OverBudget("all free providers refused")
    """Generate a scene image. refs = reference images of the characters in the scene (keeps them consistent)."""
    if os.getenv("PROVIDER")=="mock":
        import shutil;shutil.copy(os.environ["MOCK_IMAGE"],out);return out
    parts=[{"text":prompt}]
    for r in refs:
        parts.append({"inline_data":{"mime_type":"image/png","data":base64.b64encode(open(r,"rb").read()).decode()}})
    j=_post(IMG_MODEL,{"contents":[{"parts":parts}],"generationConfig":{"responseModalities":["IMAGE"]}})
    for p in j["candidates"][0]["content"]["parts"]:
        d=p.get("inlineData") or p.get("inline_data")
        if d: open(out,"wb").write(base64.b64decode(d["data"]));return out
    raise RuntimeError("no image returned")

def vision_strict(prompt,image_path,tries=6,wait=65,extra=None):
    """Identity checks must never be skipped: retry Gemini (resetting the storm counter after a pause), then
    Pollinations; raise if no verdict at all after all tries."""
    import time
    for t in range(tries):
        if _storm[0]>=6 and t>0: _storm[0]=0
        v=vision_json(prompt,image_path,extra)
        if v is not None: return v
        print(f"vision check unavailable (try {t+1}/{tries}), waiting {wait}s",flush=True);time.sleep(wait)
    raise RuntimeError("identity vision check unavailable: refusing to ship unverified characters")
