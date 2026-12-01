"""Auto-writes the publishing text (title, caption, description, hashtags) per niche, in Arabic. Nothing here posts anything."""
import json,os
from . import providers
CHANNEL=os.getenv("CHANNEL_NAME","SHiNiGaMY Ai")
HANDLE=os.getenv("CHANNEL_HANDLE","@SHiNiGaMY-Ai")
TONE={"egypt_daily":"Egyptian colloquial Arabic, warm and funny","veg_market":"simple Arabic, playful, family friendly"}
TITLE_TPL={"veg_market":"a funny-dramatic question about the vegetable heroes, e.g. 'هل ينقذ الجزر السوق؟'","night_mystery":"a chilling curiosity gap, e.g. 'من كان يقف خلف الباب؟'","animal_fables":"a moral-teaser, e.g. 'ماذا فعل الأسد حين خانه صديقه؟'","legends_adventure":"an epic promise, e.g. 'سرّ المصباح الذي لا يجب أن يُفتح'","egypt_daily":"a relatable funny situation in Egyptian dialect, e.g. 'اللي حصل مع البواب هيضحكك'"}
BASE_TAGS={"veg_market":["#دراما_الخضار","#قصص_أطفال"],"night_mystery":["#غموض","#قصص_رعب_خفيف"],"animal_fables":["#حكايات_الحيوان","#قصص_بعبر"],"legends_adventure":["#اساطير","#مغامرات"],"egypt_daily":["#كوميديا_مصرية","#حياتنا_اليومية"]}
def build(s,part,meta=None):
    """s=story state, part=int. Returns dict(title,caption,description,tags,hashtags)."""
    meta=meta or {}
    prev="; ".join(p["summary"] for p in s["parts"][:part-1]) or "-"
    cur=next((p["summary"] for p in s["parts"] if p["n"]==part),"")
    last=part>=s["total_parts"]
    p=f"""Write publishing text for a short vertical video (YouTube Shorts / Facebook Reels) in Arabic ({TONE.get(s['niche'],'clear Modern Standard Arabic')}). Series: {s['title']}, part {part} of {s['total_parts']}{' (final part)' if last else ''}. This part: {cur}. Earlier: {prev}.
Title style for this niche: {TITLE_TPL.get(s["niche"],"a curiosity question")} (always a curiosity gap that makes people watch; never reveal the ending). Rules: tasteful, intriguing, NOT clickbait spam, no lies about the content, no all-caps style, no more than 1 emoji in the title. Return JSON: {{"title":str (max 60 chars, includes الجزء {part}),"caption":str (1-2 short lines, hook, the post text),"description":str (3-5 lines: what happens without spoiling the ending, then a call to comment with a question, then a line telling viewers to follow for {'new stories' if last else 'the next part'}),"hashtags":[5-7 relevant Arabic/English hashtags with #, trending-style but relevant to the story, no spam],"tags":[8-12 plain keywords],"pinned_comment":str(one short engaging question to the viewers about the story, to be pinned as the first comment, e.g. asking who they think did it or what happens next; max 140 chars)}}"""
    j=providers.llm_json(p)
    ht=list(dict.fromkeys((j.get("hashtags") or [])[:7]+BASE_TAGS.get(s["niche"],[])+["#Shorts"]))[:10]
    desc=(j["description"].strip()+"\n\n"+" ".join(ht)+f"\n\nمن إنتاج قناة {CHANNEL} ({HANDLE}). الفيديو مصنوع بالذكاء الاصطناعي.")
    return {"title":j["title"].strip()[:70],"caption":j["caption"].strip()+"\n"+" ".join(ht[:5]),"description":desc[:4900],"tags":[t.lstrip("#") for t in (j.get("tags") or [])][:15],"hashtags":ht,"pinned_comment":(j.get("pinned_comment") or "").strip()[:200]}
