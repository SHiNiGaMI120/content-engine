"""LLM + image providers. Real: Gemini (needs GEMINI_API_KEY, free tier). Mock: offline test."""
import os,json,base64,requests,re
TEXT_MODEL=os.getenv("TEXT_MODEL","gemini-3.1-flash-lite")  # free tier per Google pricing page, Nov 2026
IMG_MODEL=os.getenv("IMAGE_MODEL","gemini-3.1-flash-lite-image")  # NOT free: only used if IMAGE_PROVIDER=gemini
def _key(): 
    k=os.getenv("GEMINI_API_KEY")
    if not k: raise RuntimeError("GEMINI_API_KEY missing")
    return k
_last=[0.0]
def _post(model,body):
    """Gemini free tier is rate limited per minute: pace calls (GEMINI_MIN_GAP s apart) and back off hard on 429/5xx."""
    import time
    gap=float(os.getenv("GEMINI_MIN_GAP","4.2"))
    vis=len(json.dumps(body))>20000
    waits=[0,20,40,70,100] if True else [0]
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
    r.raise_for_status();return r.json()
def llm_json(prompt,schema_hint=""):
    if os.getenv("PROVIDER")=="mock" or os.getenv("TEXT_MOCK"): return json.load(open(os.path.join(os.environ["MOCK_DIR"],"script.json" if "Write part" in prompt else "plan.json")))
    j=_post(TEXT_MODEL,{"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json","temperature":0.9}})
    return json.loads(j["candidates"][0]["content"]["parts"][0]["text"])
def vision_json(prompt,image_path):
    if os.getenv("PROVIDER")=="mock" or os.getenv("TEXT_MOCK") or not os.getenv("GEMINI_API_KEY"): return None
    b=base64.b64encode(open(image_path,"rb").read()).decode()
    j=_post(TEXT_MODEL,{"contents":[{"parts":[{"text":prompt},{"inline_data":{"mime_type":"image/png","data":b}}]}],"generationConfig":{"responseMimeType":"application/json"}})
    return json.loads(j["candidates"][0]["content"]["parts"][0]["text"])
def image(prompt,refs,out):
    if os.getenv("IMAGE_PROVIDER","cloudflare")=="cloudflare" and os.getenv("PROVIDER")!="mock":
        from . import cf,poll,agnes
        try: return cf.image(prompt,refs,out)
        except cf.OverBudget:
            if not (agnes.available() or poll.available()): raise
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
