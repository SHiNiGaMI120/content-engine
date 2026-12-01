import glob,os,json,re,asyncio,subprocess,shutil,time,edge_tts
from . import providers,motion
ROOT=os.getenv("ENGINE_DATA",os.path.join(os.path.dirname(os.path.dirname(__file__)),"data"))
NICHES=json.load(open(os.path.join(os.path.dirname(os.path.dirname(__file__)),"niches.json")))
def sdir(sid): return os.path.join(ROOT,"stories",sid)
def load(sid): return json.load(open(os.path.join(sdir(sid),"state.json")))
def save(s): json.dump(s,open(os.path.join(sdir(s["id"]),"state.json"),"w"),ensure_ascii=False,indent=1)
def list_stories():
    p=os.path.join(ROOT,"stories");return sorted(os.listdir(p)) if os.path.isdir(p) else []

# Fusha text: use Saudi/Gulf voices (clear standard pronunciation). Egyptian voices (egy_*) say ج as "g" etc, use ONLY for Egyptian-dialect niches.
VOICES={"narrator":("ar-SA-HamedNeural","+4%","+0Hz"),"male1":("ar-AE-HamdanNeural","+0%","+0Hz"),"male2":("ar-SA-HamedNeural","+6%","+22Hz"),
 "female1":("ar-SA-ZariyahNeural","+0%","+0Hz"),"female2":("ar-SA-ZariyahNeural","+3%","+18Hz"),"child":("ar-SA-ZariyahNeural","+10%","+40Hz"),"deep":("ar-SA-HamedNeural","-6%","-25Hz"),
 "egy_m":("ar-EG-ShakirNeural","+0%","+0Hz"),"egy_f":("ar-EG-SalmaNeural","+0%","+0Hz"),"egy_child":("ar-EG-SalmaNeural","+8%","+30Hz")}
NARR={"veg_market":("ar-SA-HamedNeural","+4%","+0Hz"),"night_mystery":("ar-SA-HamedNeural","-8%","-30Hz"),"animal_fables":("ar-AE-HamdanNeural","+2%","+0Hz"),
 "egypt_daily":("ar-EG-ShakirNeural","+0%","-12Hz"),"legends_adventure":("ar-SA-HamedNeural","-4%","-14Hz")}
def voice_for(s,cid):
    """Narrator: one fixed voice per world (opening only). Characters: a saved per-character spec (library cameos keep their voice in every story), else the voice tag."""
    if not cid or cid=="narrator": return NARR.get(s.get("niche"),VOICES["narrator"])
    c=next((x for x in s["characters"] if x["id"]==cid),None) or {}
    if c.get("vspec"): return tuple(c["vspec"])
    return VOICES.get(c.get("voice","narrator"),VOICES["narrator"])
def lib_chars(niche):
    f=os.path.join(ROOT,"library",niche,"characters.json")
    return {c["id"]:c for c in json.load(open(f))["characters"]} if os.path.exists(f) else {}
def lib_ref(niche,cid,out):
    """Clean front-view reference cropped from the character's turnaround sheet."""
    from PIL import Image,ImageChops
    sh=os.path.join(ROOT,"library",niche,cid+"_sheet.jpg")
    if not os.path.exists(sh): return False
    im=Image.open(sh).convert("RGB");w,h=im.size
    cr=im.crop((0,0,int(w*0.28),int(h*0.72)))
    bg=Image.new("RGB",cr.size,cr.getpixel((2,2)));diff=ImageChops.difference(cr,bg).convert("L").point(lambda v:255 if v>28 else 0)
    W_,H_=diff.size;px=diff.load()
    rows=[any(px[x,y] for x in range(W_)) for y in range(H_)]
    cut=H_;y=int(H_*0.4);run=0
    while y<H_:
        run=run+1 if not rows[y] else 0
        if run>=4: cut=y-run+1;break
        y+=1
    diff=diff.crop((0,0,W_,cut));cr=cr.crop((0,0,W_,cut))
    cols=[any(px[x,y] for y in range(cut)) for x in range(W_)];x0=next((x for x,v in enumerate(cols) if v),0);x1=W_;run=0
    for x in range(x0,W_):
        run=run+1 if not cols[x] else 0
        if run>=6: x1=x-run+1;break
    diff=diff.crop((0,0,x1,cut));cr=cr.crop((0,0,x1,cut))
    bb=diff.getbbox() or (0,0)+cr.size
    bb=(max(bb[0]-14,0),max(bb[1]-14,0),min(bb[2]+14,cr.width),min(bb[3]+14,cr.height))
    c=cr.crop(bb);c=c.resize((c.width*2,c.height*2),Image.LANCZOS);c.save(out);return True
def apply_cameos(s):
    """Characters whose id is in the world library become real library cameos: library name/look/voice and a clean ref cropped from the sheet."""
    L=lib_chars(s["niche"]);n=0
    for c in s["characters"]:
        l=L.get(c["id"])
        if not l or n>=2: continue
        out=os.path.join(sdir(s["id"]),"refs",c["id"]+".png");os.makedirs(os.path.dirname(out),exist_ok=True)
        if lib_ref(s["niche"],c["id"],out):
            c.update({k:l[k] for k in("name","look","role")});c["lib"]=True
            c["vspec"]=[VOICES[l["voice"]][0],l["rate"],l["pitch"]];c["gv"]=l.get("gv");c["gstyle"]=l.get("gstyle");c["gender"]=l.get("gender");n+=1
    return s
RULES_EG="Language: Egyptian colloquial Arabic (Masri) in dialogue, simple and natural, Family friendly. Funny and warm, strong hook in the first sentence, rising tension, end on the stated ending."
RULES="Language: simplified Modern Standard Arabic (Fusha), short clear sentences, no dialect. Family friendly. Gripping: strong hook in the first sentence, rising tension, end on the stated ending."

def plan(niche,idea=None,cast=None):
    n=NICHES[niche]
    vopts='egy_m|egy_f|egy_child|deep' if niche=='egypt_daily' else 'male1|male2|female1|female2|child|deep'
    variety=""
    if n.get("variety") and not cast:
        used=[]
        for _i in list_stories():
            try: used+= [c["name"]+" ("+c["look"][:60]+")" for c in load(_i)["characters"]]
            except Exception: pass
        lib=n["variety"] if isinstance(n["variety"],list) else []
        variety=("\nCAST VARIETY RULE: invent a FRESH cast for this story. Do NOT reuse any previous character or the same fruit/vegetable heads: "+"; ".join(used[-24:])+". Choose 2-4 NEW characters whose heads are different vegetables or fruits"+((" (starter ideas only, NOT a limit: "+", ".join(lib)+"; invent any other fruit, vegetable, herb, spice, grain or food head you like, endlessly, and never repeat an earlier story title, plot or character)") if lib else "")+", each with a distinct personality, outfit and colour palette, and give the villain a menacing look.") if True else ""
    prev=[]
    for _i in list_stories():
        try:
            _s=load(_i)
            if _s["niche"]==niche: prev.append(_s["title"]+": "+" / ".join(p["summary"] for p in _s["parts"]))
        except Exception: pass
    prevnote=("\nPREVIOUS STORIES of this channel (do NOT repeat these plots; write a NEW adventure with the same core cast, 3 parts; you may add 1-2 guest characters with new ids, same voice options):\n"+"\n".join(prev[-8:])) if (cast and prev) else ("\nWrite exactly 3 parts. Guest characters allowed (new ids)." if cast else "")
    _lc=lib_chars(niche)
    cameonote=("\nCAMEO LIBRARY (optional, up to 2): existing recurring characters of this world; you may include them as guests when they fit the plot naturally, using their EXACT id, name and look from this list (ids that are not here must be new characters): "+json.dumps([{k:c[k] for k in("id","name","look","role")} for c in _lc.values()],ensure_ascii=False)) if _lc else ""
    castnote=prevnote+('\nUse this FIXED core cast (same ids, names, looks, voices for these characters):\n'+json.dumps([{k:c.get(k) for k in('id','name','look','voice','role')} for c in cast],ensure_ascii=False)) if cast else ''
    p=f"""You are the head writer of a serialized short-video story channel. Niche: {n['brief']}
{('User idea: '+idea) if idea else 'Invent an original, gripping story.'}
{castnote}{variety}{cameonote}\nDecide up front how many parts the story needs (1 to 5; a short tale can be one part), based on how much story there is. Lock the cast now.
Return JSON: {{"title":str,"total_parts":int,"characters":[{{"id":str(ascii),"name":str(arabic),"look":str(english, exact fixed visual description: species/head, colors, clothes, props; reused verbatim in every image),"gender":one of male|female (the character's gender as drawn; a girl/woman/female character MUST be female),"role":one of hero|ally|villain (a villain's look MUST include a menacing expression and sharp angry features),"voice":one of {vopts} (distinct per character)}}],"parts":[{{"n":int,"summary":str,"ending":str}}],"final_resolution":str}}.
Every part except the last must end on a cliffhanger question; the last part resolves everything. {RULES_EG if niche=='egypt_daily' else RULES}"""
    _tt=[]
    for _i in list_stories():
        try:
            _s=load(_i)
            if _s["niche"]==niche and not _s.get("idea")=="rejected": _tt.append(_s["title"])
        except Exception: pass
    if _tt: p+="\nTITLES ALREADY USED OR PROPOSED in this niche (your title and plot must be clearly DIFFERENT from all of them, no repeated key words like the same object or setting): "+" | ".join(_tt)
    b=providers.llm_json(p)
    sid=f"{niche}-{int(time.time())}"
    os.makedirs(os.path.join(sdir(sid),"refs"),exist_ok=True)
    if cast:
        for c in cast:
            if c.get('ref'): shutil.copy(c['ref'],os.path.join(sdir(sid),'refs',c['id']+'.png'))
        core=[{k:c[k] for k in('id','name','look','voice','role') if k in c} for c in cast]
        ids={c['id'] for c in core}
        b['characters']=core+[g for g in b.get('characters',[]) if g.get('id') not in ids and g.get('id')!='narrator']
    s={"id":sid,"niche":niche,"style":n["style"],"voice":n["voice"],"rate":n["rate"],**b,"done":[],"recaps":[]}
    apply_cameos(s)
    save(s);return s

def _expr(c):
    if c.get("role")=="villain":
        return "a clearly visible MENACING face: narrow angry eyes, sharp slanted eyebrows, a cruel sneering grin with sharp teeth, villainous look, never friendly"
    lk=(c.get("look") or "").lower()
    if any(w in lk for w in ("adult","woman","young man","old ","elderly","grandmother","grandfather","caretaker","man around","man in his","man with")):
        return "a clearly visible expressive ADULT face with natural adult proportions: eyes with eyebrows, nose and mouth"
    return "a clearly visible cute expressive FACE: big round eyes with eyebrows and a small smiling mouth"
def ensure_refs(s):
    for c in s["characters"]:
        out=os.path.join(sdir(s["id"]),"refs",c["id"]+".png")
        if not os.path.exists(out):
            for _a in range(3):
                providers.image(f"Character reference sheet, single character, full body, neutral pose, plain dark background. The character has {_expr(c)}, on its head. {s['style']}. {c['look']}",[],out)
                try: v=providers.vision_json('Does this character have a clearly visible FACE with two eyes and a mouth on its head'+(' and does the face look menacing and villainous (not friendly)' if c.get("role")=="villain" else '')+'? Return JSON {"ok":true|false}.',out)
                except Exception: v=None
                if not v or v.get("ok",True): break
    return {c["id"]:os.path.join(sdir(s["id"]),"refs",c["id"]+".png") for c in s["characters"]}

def ground_looks(s,progress=print):
    """One cached vision pass per character: describe the ACTUAL reference image so the script and
    scene prompts match what the images show (child vs adult, clothing, items). Stored on the
    character as 'grounded' and persisted in state.json; used in place of 'look' everywhere."""
    refs=ensure_refs(s);changed=False
    for c in s["characters"]:
        if c.get("grounded"): continue
        p=refs.get(c["id"])
        if not p or not os.path.exists(p): continue
        try:
            v=providers.vision_json('Describe the character in this reference image in ONE compact English sentence for a story writer and an image generator: apparent age group (child, teenager, young adult, adult, elderly), gender presentation, build, hair, exact clothing and colors, and any held or worn items. Begin the sentence with the age group. Describe ONLY what is visible. Return JSON {"d":str}.',p)
            d=(v or {}).get("d")
            if d: c["grounded"]=d;changed=True
        except Exception as e: progress(f"ground look fallback for {c.get('id')}: {e}")
    if changed: save(s)

def write_part(s,n,note=None,base=None):
    assert n==len(s["done"])+1, f"next part is {len(s['done'])+1}"
    last=n==s["total_parts"]
    cast="\n".join(f"- {c['id']}: {c['name']}: {c.get('grounded') or c['look']}" for c in s["characters"])
    _L=locs_of(s["niche"])
    locline=("\nFIXED LOCATIONS of this world: "+", ".join(k.replace("_"," ")+" ["+k+"]" for k in _L)+". For EVERY scene add three fields: \"same_place\" (true if this scene's dialogue simply continues in the same place as the previous scene, false only if the story or the lines make the characters MOVE or the scene jumps somewhere else), \"place_reason\" (one short phrase explaining why they stay or move, e.g. 'still arguing at the stall' or 'they run to the cellar'), and \"location\" (exactly ONE id from the list that fits where the characters are in that scene; if same_place is true it must equal the previous scene's location). Characters must NOT teleport without a reason, and long conversations stay in one place; but when the story genuinely travels or time passes, use a new place from the list. Variety across a part is good when the plot allows it, never forced.") if _L else ""
    prev="\n".join(f"Part {i+1} recap: {r}" for i,r in enumerate(s["recaps"]))
    outline="\n".join(f"Part {p['n']}: {p['summary']} | ending: {p['ending']}" for p in s["parts"])
    p=f"""Write part {n} of {s['total_parts']} of the story "{s['title']}". Cast (never change their look or names):
{cast}
Full plan:
{outline}{locline}
{prev}
{'This is the FINAL part: resolve everything: '+s['final_resolution'] if last else 'End on the cliffhanger: '+s['parts'][n-1]['ending']+' and say the next part number.'}
{'Open with a character line that recalls the previous part, then continue exactly from its ending.' if n>1 else 'Start with a strong hook.'}
MAKE IT THRILLING: the first line is a shocking hook that grabs in 3 seconds (a danger, a discovery or a sudden twist, in the middle of the action, not a calm recap). Build tension scene by scene: each scene raises the stakes or reveals a surprising clue, characters face real danger, a ticking clock or a betrayal, short punchy lines, emotional reactions (fear, shock, urgency). Include one mid-part twist that changes what the characters believed, and finish on a strong gripping cliffhanger question. Never flat, never slow, no filler chatter.
Target 80 seconds spoken: 170-210 Arabic words in total. {RULES_EG if s['niche']=='egypt_daily' else RULES}
DIALOGUE ONLY (the "narration" field IS the exact words the character says aloud, direct speech in first person, addressing another character by name, e.g. {{"speaker":"tomato","narration":"خيار! تعال بسرعة، انظر إلى البذور، إنها تتوهج!"}} then {{"speaker":"cucumber","narration":"ماذا؟ هذا مستحيل، يجب أن نعرف من أين جاء هذا الضوء!"}}; NEVER write third-person description such as 'تلاحظ طماطم' or 'يقترح خيار'; the final scenes of a NON-final part must build to a real CLIFFHANGER: a sudden danger, a reveal or a decision the characters cannot take back, and the very last line is a character asking the cliffhanger question aloud, never resolving it; a FINAL part ends with a clear, satisfying resolution): there is NO narrator after scene 1. SCENE 1 ONLY is an anime-style cold open spoken by speaker "narrator": 1 short gripping sentence (max 14 words, spoken in under 5 seconds) that introduce the world and the event of this part (part 1: the world and the danger; later parts: one sentence on what is happening now), over a VISUAL HOOK image: scene 1's image_prompt must be a dramatic, tight close-up of the most thrilling moment of this part (strong emotion or danger, faces large), not an establishing shot; it is the ONLY narrator line and the narrator never speaks again, never between or over the dialogue. From scene 2 on, every scene is one character speaking one line in the first person, and the characters answer and react to each other in turn (a line replies to the previous line). Alternate speakers so at least two characters talk in every part; each line must be a spoken sentence, never a description of what happens. Every scene must take place in a vivid, specific, lived-in location with visible props and background detail (e.g. a crowded market stall with crates and hanging lanterns, a narrow alley under balconies at dusk, a mosque courtyard at dawn), never a vague or empty space. Split into 10-13 scenes. Return JSON: {{"recap_line":str(one Arabic sentence for the next part),"caption":str(Arabic, platform-ready, engaging, no spoilers of the final twist),"hashtags":[5-8 hashtags],"thumbnail_concept":str(english: one vertical frame + 3-word Arabic cover text),"call_to_action":str(Arabic comment prompt),"best_post_time":str(e.g. 19:00-21:00 Cairo time, with a short reason),"alt_hooks":[2 Arabic opening lines],"teaser":str(Arabic, max 8 words, shown on the end card: for a non-final part the exact unanswered question or danger the part ends on; for the final part a satisfying closing line),"vote":str(Arabic, a short either/or question for the viewers about what the hero should do next, matching the cliffhanger, e.g. "هل يدخل الكهف أم يعود؟ اكتبوا ١ أو ٢"; for the final part a question about which moment they liked),"hook":str(Arabic on-screen hook text, max 5 words, a shocking question or promise shown in the first 3 seconds),"scenes":[{{"narration":str,"speaker":str(id of the character who speaks this line; "narrator" ONLY in scene 1),"characters":[ids in the scene],"image_prompt":str(english: what is happening AND the exact place: a specific setting with concrete props around the characters, what is visible in the far background, and the light source, color and mood; do NOT redescribe characters)}}]}}"""
    if note:
        p+="\n\nOWNER CHANGE REQUEST (apply it faithfully, keep everything else consistent, same JSON format and same dialogue-only rules): "+note
        if base: p+="\nCurrent version of this part to modify:\n"+json.dumps(base,ensure_ascii=False)[:6000]
    def bad(r):
        sc=r.get("scenes") or [];names={c["id"]:c["name"] for c in s["characters"]}
        return sum(1 for x in sc if x.get("speaker") in names and names[x["speaker"]] in x.get("narration","")) > max(2,len(sc)//4) or any(x.get("speaker")=="narrator" for x in sc[1:])
    r=providers.llm_json(p)
    if bad(r): r=providers.llm_json(p+"\nYour last answer used third-person narration. Rewrite every scene as DIRECT SPEECH by the speaking character, no narration at all.")
    return r

_DIA=re.compile('[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]')
def strip_dia(t): return _DIA.sub('',t)
_PAUSE=re.compile(r'([.,!?;:؟،؛…\-]+)$')
def waqf(text):
    """Arabic pause rule for the voice text: a word before any pause (comma, full stop, ?, !, end of line) is read with a closed ending: no final i3rab vowel or tanween (fathatan becomes a plain alif). Mid-sentence words keep full i3rab."""
    toks=text.split(" ");out=[]
    for i,w in enumerate(toks):
        m=_PAUSE.search(w);core=w[:m.start()] if m else w;tail=m.group(1) if m else ""
        if (m or i==len(toks)-1) and core:
            core=core.replace("\u064B\u0627","\u0627").replace("\u0627\u064B","\u0627").replace("\u064B","")
            core=re.sub("[\u064C\u064D\u064E\u064F\u0650]+$","",core)
            if core and core[-1] not in "\u0627\u0648\u064A\u0649\u0652" and "\u0600"<=core[-1]<="\u06FF" and not core[-1] in "\u0651": core+="\u0652"
            elif core and core[-1]=="\u0651": pass
        out.append(core+tail)
    return " ".join(out)
def name_words(s):
    """Every word of every character name (story cast + the niche library), undiacritized, without the leading ال."""
    out=set()
    cs=list(s.get("characters",[]))+list(lib_chars(s.get("niche")).values())
    for c in cs:
        for w in strip_dia(str(c.get("name",""))).split():
            w=re.sub("^ال","",w)
            if len(w)>=3: out.add(w)
    return out
def close_names(text,names):
    """User rule: a proper name is always read with a closed ending (sukun), never i3rab or tanween, anywhere in the sentence (رعدْ not رعدُ)."""
    if not names: return text
    out=[]
    for w in text.split(" "):
        m=_PAUSE.search(w);core=w[:m.start()] if m else w;tail=m.group(1) if m else ""
        b=re.sub("^ال","",strip_dia(core))
        b=re.sub("^[وفبلك](?=..)","",b) if b not in names else b
        b2=re.sub("^ال","",b)
        if re.search("(\u064B\u0627|\u0627\u064B)$",core): b=b[:-1];b2=b2[:-1]
        if core and (b in names or b2 in names):
            c=re.sub("(\u064B\u0627|\u0627\u064B)$","",core).replace("\u064B","")
            c=re.sub("[\u064C\u064D\u064E\u064F\u0650]+$","",c)
            if c and c[-1] not in "\u0648\u064A\u0649\u0652\u0651" and "\u0600"<=c[-1]<="\u06FF": c+="\u0652"
            core=c
        out.append(core+tail)
    return " ".join(out)
def _nw(t): return re.sub(r'[.,!?;:"«»()؟،؛…\-]','',strip_dia(t)).split()
def _cov(t):
    ws=[w for w in t.split() if len(strip_dia(w))>=2];return sum(1 for w in ws if _DIA.search(w))/max(1,len(ws))
def tashkeel(text,names=()):
    """Full diacritics for the VOICE text (Fusha niches): vocalize, then a separate strict proofreading pass, then a coverage check. Letters/words must stay identical."""
    base=strip_dia(text);best=None
    for _ in range(3):
        try:
            r=providers.llm_json('Add full Arabic tashkeel to every word of this Modern Standard Arabic sentence for a text-to-speech voice: fatha, damma, kasra, sukun, shadda, tanween, and the CORRECT grammatical case ending (i3rab) of each word (e.g. a word after a preposition ends with kasra, a direct object with fatha). Do NOT change, add, remove or reorder any letter or word; keep punctuation. Return JSON {"t":str}. Text: '+base)
            t=r["t"] if isinstance(r,dict) else None
            if not(t and _nw(t)==_nw(base)): continue
            try:
                q=providers.llm_json('You are a strict Arabic pronunciation proofreader. Check this fully vocalized sentence word by word: fix wrong or missing vowel marks, wrong i3rab case endings, missing shadda or tanween, and any word whose vowels would make a speech engine mispronounce it (names, foreign or rare words get the vowels a native speaker says). Every word with 2+ letters MUST carry diacritics. Do NOT change, add, remove or reorder any letter or word. Return JSON {"t":str}. Text: '+t)
                t2=q["t"] if isinstance(q,dict) else None
                if t2 and _nw(t2)==_nw(base) and _cov(t2)>=_cov(t)-0.02: t=t2
            except Exception: pass
            if _cov(t)>=0.9: return waqf(close_names(t,names))
            best=best or t
        except Exception: pass
    return waqf(close_names(best,names)) if best else text
GF=["Kore","Leda","Aoede","Zephyr","Callirrhoe","Autonoe","Despina","Erinome","Laomedeia","Achernar","Gacrux","Pulcherrima","Vindemiatrix","Sulafat"]
GM=["Puck","Charon","Fenrir","Orus","Enceladus","Iapetus","Umbriel","Algieba","Algenib","Rasalgethi","Alnilam","Schedar","Achird","Zubenelgenubi","Sadachbia","Sadaltager"]
def _gender(c):
    g=c.get("gender")
    if g in("male","female","m","f"): return g[0]
    return "f" if c.get("voice") in("female1","female2","egy_f") else "m"
def gvoice_for(s,cid):
    """(gemini voice name, style) with the character's gender matched. Saved permanently on the character (library characters carry theirs)."""
    if not cid or cid=="narrator":
        f=os.path.join(ROOT,"library",s.get("niche",""),"characters.json");d=json.load(open(f)) if os.path.exists(f) else {}
        return tuple(d.get("gnarr") or ["Charon","a gripping anime-style cold-open storyteller, dramatic"])
    c=next((x for x in s["characters"] if x["id"]==cid),None)
    if c is None: return ("Charon","neutral")
    if c.get("gv"): return (c["gv"],c.get("gstyle") or "natural")
    g=_gender(c);pool=GF if g=="f" else GM;used={x.get("gv") for x in s["characters"]}
    L=[v for v in pool if v not in used] or pool
    c["gv"]=L[len([x for x in s["characters"] if x.get("gv") and _gender(x)==g])%len(L)];c["gstyle"]=c.get("gstyle") or ("a villain, menacing" if c.get("role")=="villain" else "natural, expressive");c["gender"]="female" if g=="f" else "male"
    save(s);return (c["gv"],c["gstyle"])
_GST={"last":0.0,"off":False}
def _gtts(text,voice,style,mp3,dia):
    """Gemini TTS (free tier ~3 requests/min). Returns word timings estimated from the speech span, or raises."""
    import base64,requests,array
    k=os.getenv("GEMINI_API_KEY")
    if not k or _GST["off"]: raise RuntimeError("gemini tts off")
    dial="in Egyptian Arabic (Cairo dialect), natural spoken colloquial" if not dia else "in clear Modern Standard Arabic, exactly following the written vowel marks (tashkeel) for pronunciation"
    prompt=f"Read this Arabic line aloud {dial}, in the voice of {style}. Say only the line, do not add anything:\n\n{text}"
    body={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"prebuiltVoiceConfig":{"voiceName":voice}}}}}
    for att in range(4):
        w=21-(time.time()-_GST["last"])
        if w>0: time.sleep(w)
        _GST["last"]=time.time()
        r=requests.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent",headers={"x-goog-api-key":k},json=body,timeout=120)
        if r.status_code==429:
            if "PerDay" in r.text or "per_day" in r.text.lower(): _GST["off"]=True;raise RuntimeError("gemini tts daily quota")
            time.sleep(25);continue
        if r.status_code!=200: raise RuntimeError(f"gemini tts {r.status_code}")
        try: pcm=base64.b64decode(r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        except Exception: continue
        if len(pcm)<24000: continue
        a=array.array("h");a.frombytes(pcm[:len(pcm)//2*2])
        thr=max(abs(x) for x in a)*0.04;idx=[i for i,x in enumerate(a) if abs(x)>thr]
        t0,t1=(idx[0]/24000,idx[-1]/24000) if idx else (0,len(a)/24000)
        open(mp3+".pcm","wb").write(pcm)
        subprocess.run(["ffmpeg","-y","-loglevel","error","-f","s16le","-ar","24000","-ac","1","-i",mp3+".pcm","-b:a","96k",mp3],check=True);os.remove(mp3+".pcm")
        ws=text.split();wt=[max(1,len(strip_dia(x))) for x in ws];tot=sum(wt);t=t0;out=[]
        for x,l in zip(ws,wt):
            d=(t1-t0)*l/tot;out.append((t,t+d,x));t+=d
        return out
    raise RuntimeError("gemini tts failed")
def speak(s,sc,spoken,mp3,vn,vr,vp,dia,log=print):
    """Gemini voice first; edge-tts only if Gemini fails (quota)."""
    gv,st=gvoice_for(s,sc.get("speaker"))
    try: return _gtts(spoken,gv,st,mp3,dia)
    except Exception as e: log(f"tts fallback to edge ({e})")
    return asyncio.run(_tts(spoken,vn,vr,mp3,vp))
async def _tts(text,voice,rate,mp3,pitch="+0Hz"):
    last=None
    for att in range(5):
        try:
            com=edge_tts.Communicate(text,voice,rate=rate,pitch=pitch,boundary="WordBoundary")
            words=[]
            with open(mp3,"wb") as f:
                async for ch in com.stream():
                    if ch["type"]=="audio": f.write(ch["data"])
                    elif ch["type"]=="WordBoundary": words.append((ch["offset"]/1e7,(ch["offset"]+ch["duration"])/1e7,ch["text"]))
            return words
        except Exception as e:
            last=e;await asyncio.sleep(3+att*4)
    raise last
def dur(path): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path]).decode())
def _t(x): h=int(x//3600);m=int(x%3600//60);return f"{h}:{m:02d}:{x%60:05.2f}"
from . import budget
_SHOTS=["medium shot from the knees up, large clear heads, a rich detailed background visible behind and around them","medium close-up from the chest up, face large and well lit, background clearly visible and detailed","medium shot from the waist up with the background clearly visible","medium-wide shot, characters head to toe but still LARGE in frame (each head at least one eighth of the image height), detailed scenery around them"]
def _flat_bg(img):
    """True when the border band of the frame is nearly one flat color (blank/beige studio void). Free local check, calibrated on past scenes."""
    try:
        from PIL import Image
        import statistics
        im=Image.open(img).convert("RGB").resize((64,128));w,h=im.size;px=im.load()
        border=[px[x,y] for y in range(h) for x in range(w) if x<8 or x>=w-8 or y<10 or y>=h-10]
        lum=[.299*r+.587*g+.114*b for r,g,b in border];sat=[max(c)-min(c) for c in border]
        return statistics.pstdev(lum)<28 and statistics.pstdev(sat)<18
    except Exception: return False
def _sheet(s,refs):
    """One combined reference sheet per story (all characters side by side), extra identity anchor."""
    out=os.path.join(sdir(s["id"]),"refs","_sheet.png")
    if not os.path.exists(out):
        from PIL import Image
        ims=[Image.open(refs[c["id"]]).convert("RGB") for c in s["characters"] if os.path.exists(refs[c["id"]])]
        h=768;ims=[im.resize((int(im.width*h/im.height),h)) for im in ims]
        sh=Image.new("RGB",(sum(i.width for i in ims),h));x=0
        for im in ims: sh.paste(im,(x,0));x+=im.width
        sh.save(out)
    return out
def _gen(s,i,sc,ids,refs,byid,looks,img,progress):
    _ad="adult" in s['style'].lower()
    shot=_SHOTS[(i-1)%len(_SHOTS)]
    _ip=sc['image_prompt']
    for _x in ids:
        _lab="the "+re.split(r',| with | wearing ',byid[_x]['look'])[0]
        for _v in {_x,_x.replace('king',' king'),_x.replace('queen',' queen')}:
            _ip=re.sub(r'\b'+re.escape(_v)+r'\b( child| character| man| girl| boy)?',_lab,_ip,flags=re.I)
    _who=" and ".join("the "+re.split(r',| with | wearing ',byid[x]['look'])[0] for x in ids)
    _sty=s['style'].split(',')[0]
    prompt=(f"{_who[0].upper()+_who[1:] if ids else 'A scene'} from the reference images, exactly the same characters. {_ip}. {shot}. A rich detailed lived-in background with props and visible light sources. {_sty}, vertical 9:16, no text."
            +(" Natural adult proportions." if _ad else ""))
    for attempt in (1,2,3,4,5):
        _lp=locs_of(s["niche"]).get(sc.get("location"))
        _rl=[refs[x] for x in ids][:3]+([_lp] if _lp else [])
        _pr=prompt+(f" The scene takes place in the place shown in the LAST reference image ({sc['location'].replace('_',' ')}): keep its architecture, colors, props and lighting, but pick a NEW camera angle inside it. Do not copy any person from that image." if _lp else "")
        providers.image(_pr,_rl,img)
        if _flat_bg(img):
            progress(f"scene {i} rejected (plain empty background), retry");budget.record(0,ok=False)
            prompt+=" Fix: the background came out plain and empty - fill the ENTIRE frame with a rich detailed environment: props, depth layers, visible light sources."
            continue
        if not ids: return  # no characters in this scene: nothing to match, skip the check (saves regenerations)
        v=providers.vision_strict('The LAST image is a generated scene; the earlier images are the reference sheets of its characters. Compare ONLY the characters in the scene with their reference images and with the descriptions: '+looks+'. A character must have the same head type, head proportion, colors, outfit and body proportions as in its reference (same design, not a cuter, smaller or different version). The descriptions come from plain reference sheets: completely IGNORE the background, setting, props, held or carried items, jewelry, necklaces and accessories (never require or reject them), extra creatures or monsters that belong to the story (dragons, animals, crowds: allowed), other people and camera angle of the scene (its environment is intentional and always correct, and background details in the descriptions do not apply). Return JSON {"match":true|false,"problem":str}. match=false if ANY character has no visible face (blank, faceless or hidden face, missing eyes or mouth), if a villain looks friendly or smiling instead of menacing, if a character head/color/outfit differs, has human face instead of the described head, extra limbs, or readable text or letters appear anywhere.',img,extra=[refs[x] for x in ids])
        if isinstance(v,list): v=next((x for x in v if isinstance(x,dict)),{})
        if not v or v.get("match",True): return
        progress(f"scene {i} rejected ({v.get('problem')}), retry"); budget.record(0,ok=False)
        prompt+=" Fix: "+str(v.get("problem"))
        if attempt==5: raise RuntimeError(f"scene {i}: characters still do not match their references after 3 tries ({v.get('problem')}); refusing to ship a mismatch")

def _cid(s,x):
    """Resolve a script reference (character id OR Arabic name, with/without titles/diacritics) to a character id."""
    if not x or x=="narrator": return x
    ids={c["id"] for c in s["characters"]}
    if x in ids: return x
    def n(t): return re.sub(r"^(العم|عم|الملك|ملك|الأستاذ|الدكتور|ال)\s*","",strip_dia(str(t)).strip().replace("أ","ا").replace("إ","ا").replace("ّ",""))
    nx=n(x)
    for c in s["characters"]:
        if n(c["name"])==nx or strip_dia(c["name"]).strip()==strip_dia(x).strip(): return c["id"]
    for c in s["characters"]:
        nc=n(c["name"])
        if nc and nx and (nc in nx or nx in nc): return c["id"]
    return x

def locs_of(niche):
    """Fixed location library of a world: id -> image path (data/library/<niche>/locations/*.jpg)."""
    return {os.path.basename(f)[:-4]:f for f in sorted(glob.glob(os.path.join(ROOT,"library",niche,"locations","*.jpg")))}
def assign_locations(s,script):
    """Every scene gets a valid fixed location. Follows the writer's same_place/location; for scripts without them it stays in the previous
    place unless the scene text clearly names another one, so characters never move without a reason."""
    L=locs_of(s["niche"])
    if not L: return script
    recent=[]
    for sc in script.get("scenes",[]):
        loc=sc.get("location")
        if recent and sc.get("same_place") is True: loc=recent[-1]
        if loc not in L:
            txt=(sc.get("image_prompt","")+" "+sc.get("narration","")).lower()
            sc_best=max(L,key=lambda k:sum(1 for w in k.split("_") if len(w)>3 and w in txt))
            hit=sum(1 for w in sc_best.split("_") if len(w)>3 and w in txt)
            if hit>0: loc=sc_best
            elif recent: loc=recent[-1]
            else: loc=sc_best if hit else list(L)[0]
        sc["location"]=loc;recent.append(loc)
    return script

def norm_script(s,script):
    """The LLM often answers with Arabic names instead of ids: map speaker/characters to ids so reference images and voices apply."""
    for sc in script.get("scenes",[]):
        if sc.get("speaker"): sc["speaker"]=_cid(s,sc["speaker"])
        if sc.get("characters"): sc["characters"]=[_cid(s,x) for x in sc["characters"]]
    return assign_locations(s,script)
def build_part(s,n,script,progress=print):
    norm_script(s,script)
    d=os.path.join(sdir(s["id"]),f"part{n}");os.makedirs(d,exist_ok=True)
    refs=ensure_refs(s);byid={c["id"]:c for c in s["characters"]}
    clips=[];events=[];t0=0.0;ml=[]
    for i,sc in enumerate(script["scenes"],1):
        sc.setdefault("image_prompt","") if sc.get("image_prompt") else sc.__setitem__("image_prompt","the characters speaking in a detailed, atmospheric location that fits the story: "+sc.get("narration","")[:160])
        progress(f"scene {i}/{len(script['scenes'])}")
        mp3=f"{d}/a{i}.mp3";vn,vr,vp=voice_for(s,sc.get("speaker"));cf_=f"{d}/a{i}.json"
        if os.path.exists(cf_) and os.path.exists(mp3): words=[tuple(x) for x in json.load(open(cf_))]
        else:
            spoken=sc.get("tts") or (sc["narration"] if s["niche"]=="egypt_daily" else tashkeel(sc["narration"],name_words(s)));spoken=spoken if s["niche"]=="egypt_daily" else waqf(spoken);sc["tts"]=spoken;keep_dia=s["niche"]!="egypt_daily";words=[(a,b,w if keep_dia else strip_dia(w)) for a,b,w in speak(s,sc,spoken,mp3,vn,vr,vp,keep_dia,progress)];json.dump(words,open(cf_,"w"))
        ad=dur(mp3)+0.25
        img=f"{d}/s{i}.png";ids=[x for x in sc.get("characters",[]) if x in byid]
        looks=" ".join(f"[{byid[x]['name']}: {byid[x].get('grounded') or byid[x]['look']}]" for x in ids)
        if not os.path.exists(img): _gen(s,i,sc,ids,refs,byid,looks,img,progress)
        lay=None;lf=f"{d}/lay{i}.json"
        if os.path.exists(lf): lay=json.load(open(lf))
        elif not os.path.exists(f"{d}/c{i}.mp4"):
          try: lay=providers.vision_json('Return JSON {"heads":[[cx,cy,r]],"lamps":[[cx,cy]],"shadows":[[cx,cy,rx,ry]]} with coordinates as fractions of image width/height: heads=center and radius (fraction of width) of each character head, lamps=lanterns/light sources held or hanging, shadows=large dark figures.',img)
          except Exception as e: progress(f"layout fallback: {e}")
          json.dump(lay or {},open(lf,'w'))
        cfg=dict(lay or {});cfg["z0"],cfg["z1"]=(1.28,1.0) if i==1 else ((1.0,1.1) if i%2 else (1.1,1.0))
        c=f"{d}/c{i}.mp4"
        if not os.path.exists(c):
            motion.render(img,ad,cfg,c+'.part');os.rename(c+'.part',c)
        clips.append((c,ad))
        for (a,b,w) in words: events.append((t0+a,t0+b,w))
        ml.append(mp3);t0+=ad
    # audio: concat per-scene tts padded to clip length
    with open(f"{d}/al.txt","w") as f:
        for (c,ad),m in zip(clips,ml):
            p=m.replace(".mp3","_p.wav");subprocess.run(["ffmpeg","-y","-loglevel","error","-i",m,"-af","apad","-t",f"{ad}","-ar","44100","-ac","1",p],check=True);f.write(f"file '{os.path.abspath(p)}'\n")
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",f"{d}/al.txt","-c","copy",f"{d}/voice.wav"],check=True)
    with open(f"{d}/cl.txt","w") as f:
        for c,ad_ in clips:
            nc=c.replace(".mp4","_n.mp4")
            if not os.path.exists(nc): subprocess.run(["ffmpeg","-y","-loglevel","error","-i",c,"-vf","fps=25,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","20","-an","-t",f"{ad_}",nc+".tmp.mp4"],check=True);os.rename(nc+".tmp.mp4",nc)
            f.write(f"file '{os.path.abspath(nc)}'\n")
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",f"{d}/cl.txt","-c","copy",f"{d}/raw.mp4"],check=True)
    # karaoke-ish subtitles: group 4 words, highlight current word. Shifted by the intro card.
    INTRO,OUTRO=0.0,1.2;ORD=["الأول","الثاني","الثالث","الرابع","الخامس","السادس"]
    body=t0;total=INTRO+body+OUTRO
    hdr=open(os.path.join(os.path.dirname(__file__),"header.ass")).read()
    lines=[]
    for g in range(0,len(events),4):
        grp=events[g:g+4]
        for k,(a,b,w) in enumerate(grp):
            nxt=events[g+k+1][0] if g+k+1<len(events) else b+0.2
            end=min(b+0.2,nxt) if nxt>a else b+0.2
            txt=" ".join(f"{{\\c&H00FFFF&}}{x}{{\\c&HFFFFFF&}}" if j==k else x for j,(_,_,x) in enumerate(grp))
            lines.append(f"Dialogue: 0,{_t(a+INTRO)},{_t(end+INTRO)},Default,,0,0,0,,{{\\fscx118\\fscy118\\t(0,140,\\fscx100\\fscy100)}}{txt}")
    hk=(script.get("hook") or "").strip()
    if hk: lines.append(f"Dialogue: 2,{_t(INTRO+0.4)},{_t(INTRO+3.4)},Hook,,0,0,0,,{{\\fad(150,300)\\pos(540,430)\\fscx130\\fscy130\\t(0,250,\\fscx100\\fscy100)}}{hk}")
    last=n>=s["total_parts"]
    o0=INTRO+body;e0=max(INTRO,o0-2.2)
    lines.append(f"Dialogue: 3,{_t(0)},{_t(total-0.6)},Header,,0,0,0,,{{\\pos(540,150)}}الجزء {n} من {s['total_parts']}")
    if last:
        lines.append(f"Dialogue: 1,{_t(e0)},{_t(total)},Title,,0,0,0,,{{\\fad(400,500)\\pos(540,820)}}النهاية")
        lines.append(f"Dialogue: 1,{_t(e0)},{_t(total)},Sub,,0,0,0,,{{\\fad(400,500)\\pos(540,1010)}}{s['title']}\\Nشكراً لمتابعتكم، تابعونا لقصص جديدة")
    else:
        lines.append(f"Dialogue: 1,{_t(e0)},{_t(total)},Title,,0,0,0,,{{\\fad(400,500)\\pos(540,820)}}الجزء {ORD[min(n+1,6)-1]} قريباً")
        lines.append(f"Dialogue: 1,{_t(e0)},{_t(total)},Sub,,0,0,0,,{{\\fad(400,500)\\pos(540,1010)}}{s['title']}\\N{(script.get('teaser') or '').strip() or 'تابعونا حتى لا يفوتك الجزء '+ORD[min(n+1,6)-1]}")
    open(f"{d}/subs.ass","w").write(hdr+"\n".join(lines)+"\n")
    music=os.path.join(ROOT,"music.mp3");out=f"{d}/part{n}.mp4"
    dl=int(INTRO*1000)
    from . import cover as _cv
    simg=next((p for p in (f"{d}/s1.png",) if os.path.exists(p)),None) or next(iter(sorted(glob.glob(os.path.join(sdir(s["id"]),"refs","*.png")))))
    cvp=_cv.make(s["niche"],n,s["total_parts"],s["title"],simg,f"{d}/cover.jpg")
    cvh=_cv.make(s["niche"],n,s["total_parts"],s["title"],simg,f"{d}/cover_hook.jpg",hook=(script.get("hook") or "").strip() or None)
    cmd=["ffmpeg","-y","-loglevel","error","-i",f"{d}/raw.mp4","-i",f"{d}/voice.wav"]
    af=f"[1:a]adelay={dl}|{dl},apad=whole_dur={total}[v]"
    if os.path.exists(music): cmd+=["-stream_loop","-1","-i",music]
    _w,_h=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=p=0:s=x",f"{d}/raw.mp4"],text=True).strip().split("x")
    cmd+=["-loop","1","-framerate","25","-i",cvh]
    ci=3 if os.path.exists(music) else 2
    if os.path.exists(music): af+=f";[2:a]volume=0.12[m];[v][m]amix=inputs=2:duration=first:normalize=0,afade=t=in:d=0.4,afade=t=out:st={total-0.9}:d=0.9[a]"
    else: af=af.replace("[v]","[a]")
    vf=(f"[0:v]tpad=start_duration={INTRO}:start_mode=clone:stop_duration={OUTRO}:stop_mode=clone,drawbox=x=0:y=0:w=iw:h=ih:color=black@0.55:t=fill:enable='gt(t,{o0})',ass={d}/subs.ass[b];"
        f"[{ci}:v]scale={_w}:{_h},format=yuva420p,fade=t=out:st=0.4:d=0.15:alpha=1[cv];[b][cv]overlay=0:0:enable='lt(t,0.6)':shortest=0,fade=t=out:st={total-0.4}:d=0.4,format=yuv420p[vo]")
    cmd+=["-filter_complex",af+";"+vf,"-map","[vo]","-map","[a]","-c:v","libx264","-preset","veryfast","-crf","24","-c:a","aac","-t",f"{total}",out]
    subprocess.run(cmd,check=True)
    s["done"].append(n);s["recaps"].append(script.get("recap_line",""));save(s)
    json.dump(script,open(f"{d}/script.json","w"),ensure_ascii=False,indent=1)
    meta={k:script.get(k) for k in("caption","hashtags","thumbnail_concept","call_to_action","best_post_time","alt_hooks","hook","teaser","vote")}
    json.dump(meta,open(f"{d}/meta.json","w"),ensure_ascii=False,indent=1)
    return out
def make_next(s,progress=print):
    n=len(s["done"])+1
    if n>s["total_parts"]: raise RuntimeError("story finished")
    dr=os.path.join(sdir(s['id']),f'part{n}');os.makedirs(dr,exist_ok=True);dp=os.path.join(dr,'draft.json')
    ground_looks(s,progress)
    if os.path.exists(dp): sc=json.load(open(dp))
    else: sc=write_part(s,n);json.dump(sc,open(dp,'w'),ensure_ascii=False)
    return build_part(s,n,sc,progress)
