#!/usr/bin/env python3
"""Agent 461 independent re-check of task-selection concentration.
Read-only parse of durable agent_*_TASK.json / agent_*_RESULT.md pairs.
No controller state mutated. Prints a compact comparison."""
import json, glob, re, os
from collections import Counter, defaultdict

META = {"test-prior-process-intervention","evaluate-prior-research-effect","task-selection-bias"}

def slug(n):
    f=f"agent_{n}_TASK.json"
    if not os.path.exists(f): return None
    try: d=json.load(open(f))
    except Exception: return None
    s=re.sub(r"^task-\d+-","",d.get("task_id",""))
    return re.sub(r"-[0-9a-f]{6,}$","",s)

def outcome(n):
    f=f"agent_{n}_RESULT.md"
    if not os.path.exists(f): return ("?","?")
    t=open(f,errors="replace").read()
    oc=re.search(r"^OUTCOME_CLASS:\s*(\S+)",t,re.M)
    de=re.search(r"^DECISION:\s*(\S+)",t,re.M)
    return (oc.group(1) if oc else "?", de.group(1) if de else "?")

tasks={n:s for n in range(1,500) if (s:=slug(n))}
res={n:outcome(n) for n in range(1,500) if os.path.exists(f"agent_{n}_RESULT.md")}
fam=defaultdict(lambda:[0,0,0])  # n, discriminating, infra
for n,s in tasks.items():
    if n not in res: continue
    oc,_=res[n]; fam[s][0]+=1
    if oc in ("FALSIFIED","NO_NEW_INFORMATION"): fam[s][1]+=1
    if oc=="INFRASTRUCTURE_FAILURE": fam[s][2]+=1

print(f"tasks={len(tasks)} results={len(res)} distinct_families={len(set(tasks.values()))}")
concrete=[s for s in set(tasks.values()) if s not in META]
print(f"concrete_target_research_tasks={len(concrete)} {concrete}")
for s,(n,d,i) in sorted(fam.items(),key=lambda x:-x[1][0]):
    print(f"  {s:34s} n={n:4d} discriminating={d:3d} ({d/n:.1%}) infra={i}")

imp=prop=0
for n in range(2,max(tasks)+1):
    if res.get(n,("?","?"))[1]=="IMPROVE":
        imp+=1
        if slug(n+1) and slug(n+1) not in META: prop+=1
print(f"worker_IMPROVE={imp} followed_by_concrete={prop}")

# just-in-time: task mtime minus prior result mtime, recent window
def mt(f):
    try: return os.path.getmtime(f)
    except: return None
jit=[]
for n in range(max(tasks)-11,max(tasks)+1):
    t=mt(f"agent_{n}_TASK.json"); p=mt(f"agent_{n-1}_RESULT.md")
    if t and p: jit.append((n,slug(n),res.get(n,("?","?")),t-p))
print("recent 12 slots (task_mtime - prev_result_mtime):")
for n,s,o,d in jit:
    print(f"  {n} {str(s):34s} {o[0]}/{o[1]:10s} {d:+.3f}s")
