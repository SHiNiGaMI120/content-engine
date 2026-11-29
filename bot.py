#!/usr/bin/env python3
"""Telegram control panel. Env: TELEGRAM_BOT_TOKEN, ALLOWED_CHAT_ID, GEMINI_API_KEY.
Commands: /niches /new <niche> [idea] /next <id> (or 'part 2' style: /part <id>) /list /status <id>
Never posts anywhere: it only sends the finished video back to you for approval."""
import os,time,threading,requests,traceback
from engine import story
T=os.environ["TELEGRAM_BOT_TOKEN"];CHAT=int(os.environ["ALLOWED_CHAT_ID"]);API=f"https://api.telegram.org/bot{T}"
def say(t): requests.post(API+"/sendMessage",json={"chat_id":CHAT,"text":t})
def video(p,cap): requests.post(API+"/sendVideo",data={"chat_id":CHAT,"caption":cap},files={"video":open(p,"rb")},timeout=600)
def job(fn):
    def run():
        try: fn()
        except Exception as e: say("فشل: "+str(e)[:300]);traceback.print_exc()
    threading.Thread(target=run,daemon=True).start()
def handle(txt):
    w=txt.split();c=w[0].lower().split("@")[0] if w else ""
    if c in("/start","/help"): say("/niches\n/new <niche> [فكرة]\n/next <story_id>  (يكتب ويصنع الجزء التالي)\n/list\n/status <story_id>")
    elif c=="/niches": say("\n".join(f"{k}: {v['name_ar']}" for k,v in story.NICHES.items()))
    elif c=="/list": say("\n".join(f"{i} {story.load(i)['title']} {len(story.load(i)['done'])}/{story.load(i)['total_parts']}" for i in story.list_stories()) or "لا يوجد")
    elif c=="/status" and len(w)>1: s=story.load(w[1]);say(f"{s['title']}\nأجزاء: {len(s['done'])}/{s['total_parts']}\n"+"\n".join(s['recaps']))
    elif c=="/new" and len(w)>1:
        def f():
            s=story.plan(w[1]," ".join(w[2:]) or None);say(f"القصة: {s['title']}\nعدد الأجزاء: {s['total_parts']}\nالمعرف: {s['id']}\nأرسل /next {s['id']} لصنع الجزء 1")
        job(f)
    elif c in("/next","/part") and len(w)>1:
        def f():
            s=story.load(w[1]);n=len(s["done"])+1;say(f"بدأت الجزء {n} من {s['total_parts']}...")
            p=story.make_next(s,progress=lambda m:None);video(p,f"{s['title']} - الجزء {n}/{s['total_parts']}. للموافقة قل لي، لن يُنشر شيء.")
        job(f)
    elif c=="/approve" and len(w)>2:
        mode=daily.cfg()["posting_mode"]
        if mode=="off": say("النشر مغلق في schedule.json")
        else:
            s=story.load(w[1]);n=int(w[2]);path=story.sdir(w[1])+f"/part{n}/part{n}.mp4"
            say(str(publisher.publish(daily.cfg()["platforms"],path,f"{s['title']} - الجزء {n}")))
    else: say("أمر غير معروف. /help")
from engine import daily,publisher
import json,datetime
PENDING={}
def sched():
    last=None
    while True:
        c=daily.cfg();now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).strftime("%H:%M")
        if now==c["generate_at"] and last!=datetime.date.today():
            last=datetime.date.today()
            try:
                for _ in range(c["parts_per_day"]):
                    s,p=daily.run_once();n=len(s["done"]);PENDING[(s["id"],n)]=(p,s["title"])
                    video(p,f"{s['title']} الجزء {n}/{s['total_parts']}. للنشر: /approve {s['id']} {n}")
            except Exception as e: say("فشل التوليد اليومي: "+str(e)[:300])
        time.sleep(30)
threading.Thread(target=sched,daemon=True).start()
off=0
while True:
    try:
        r=requests.get(API+"/getUpdates",params={"offset":off,"timeout":30},timeout=40).json()
        for u in r.get("result",[]):
            off=u["update_id"]+1;m=u.get("message") or {}
            if m.get("chat",{}).get("id")==CHAT and m.get("text"): handle(m["text"])
    except Exception: time.sleep(5)
