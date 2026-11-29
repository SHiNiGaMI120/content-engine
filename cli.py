#!/usr/bin/env python3
"""python cli.py niches | new <niche> [idea] | next <story_id> | status [story_id] | list"""
import sys,json
from engine import story
a=sys.argv[1:]
if not a or a[0]=="niches":
    for k,v in story.NICHES.items(): print(k,"-",v["name_ar"],"-",v["why"])
elif a[0]=="new":
    s=story.plan(a[1]," ".join(a[2:]) or None);print(s["id"],s["title"],"parts:",s["total_parts"])
elif a[0]=="next":
    s=story.load(a[1]);print(story.make_next(s))
elif a[0]=="list":
    for i in story.list_stories(): s=story.load(i);print(i,s["title"],f"{len(s['done'])}/{s['total_parts']}")
elif a[0]=="status":
    s=story.load(a[1]);print(json.dumps({k:s[k] for k in("title","total_parts","done","recaps")},ensure_ascii=False,indent=1))
