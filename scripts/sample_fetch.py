import json, random, sys
sys.path.insert(0, "scripts")
from fetch import fetch_many
frame = json.load(open("data/frame.json"))["frame"]
def stratum(rank):
    return 0 if rank<=100 else 1 if rank<=1000 else 2 if rank<=5000 else 3
for r in frame: r["stratum"]=stratum(r["rank"])
def sample(seed, counts):
    rng=random.Random(seed); out=[]
    for s,c in enumerate(counts):
        pool=[r for r in frame if r["stratum"]==s]
        out += pool if c>=len(pool) else rng.sample(pool,c)
    return out
pilot=sample(10301,[60,60,60,60])
main=sample(10302,[100,150,150,200])
json.dump({"pilot":[r["slug"] for r in pilot],"main":[r["slug"] for r in main]},open("data/samples.json","w"))
union={r["slug"]:r for r in pilot+main}
rows=list(union.values())
print("pilot",len(pilot),"main",len(main),"union",len(rows))
import os
# resumable: fetch in chunks, checkpoint each
res=[]
if os.path.exists("data/records.partial.json"):
    res=json.load(open("data/records.partial.json"))
done={r["slug"] for r in res}
todo=[r for r in rows if r["slug"] not in done]
print("resume done",len(res),"todo",len(todo),flush=True)
for i in range(0,len(todo),100):
    res+=fetch_many(todo[i:i+100],workers=24)
    json.dump(res,open("data/records.partial.json","w"))
    print("checkpoint",len(res),flush=True)
json.dump(res,open("data/records.json","w"))
from collections import Counter
print(Counter(r["status"] for r in res))
print(Counter(r.get("fetch_method") for r in res))
ok=[r for r in res if r["status"]=="ok"]
print("headline union",sum(r["classification"]["headline"] for r in ok),"/",len(ok))
print("bytes transferred",sum(r.get("bytes_transferred",0) for r in res),"file sizes",sum(r.get("file_size") or 0 for r in res))
