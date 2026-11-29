"""Scheduled/manual job: generate videos within the free budget, send each to Telegram for approval (nothing is posted)."""
import os,requests,time,json
T0=time.time()
from engine import daily,story
T,C=os.environ.get("TELEGRAM_BOT_TOKEN"),os.environ.get("ALLOWED_CHAT_ID")
def say(t): T and requests.post(f"https://api.telegram.org/bot{T}/sendMessage",json={"chat_id":C,"text":t})
def vid(p,cap): T and requests.post(f"https://api.telegram.org/bot{T}/sendVideo",data={"chat_id":C,"caption":cap},files={"video":open(p,"rb")},timeout=600)
sid,niche=os.getenv("STORY_ID"),os.getenv("NICHE")
if sid: s=story.load(sid);res=[(s,story.make_next(s))]
elif niche: s=story.plan(niche);res=[(s,story.make_next(s))]
else: res,skipped=daily.run_batch();skipped and say(f"تخطيت {len(skipped)} فيديو لأن الحد المجاني اليومي خلص.")
import json
for s,p in res:
    n=len(s["done"]);m=json.load(open(os.path.join(os.path.dirname(p),'meta.json')));say(f"الوصف: {m.get('caption')}\n{' '.join(m.get('hashtags') or [])}\nأفضل وقت: {m.get('best_post_time')}\nالصورة المصغرة: {m.get('thumbnail_concept')}\nسؤال التفاعل: {m.get('call_to_action')}");vid(p,f"{s['title']} الجزء {n}/{s['total_parts']} ({s['niche']}). للنشر قل لي، لن ينشر شيء تلقائيا.")

rep={"minutes":round((time.time()-T0)/60,1),"results":[{"niche":s["niche"],"story":s["id"],"title":s["title"],"part":len(s["done"]),"of":s["total_parts"],"video":p} for s,p in res],"errors":daily.ERRORS}
json.dump(rep,open("data/last_run.json","w"),ensure_ascii=False,indent=1)
open(os.getenv("GITHUB_STEP_SUMMARY","/dev/null"),"a").write("```\n"+json.dumps(rep,ensure_ascii=False,indent=1)+"\n```\n")
