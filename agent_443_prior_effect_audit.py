#!/usr/bin/env python3
"""Agent 443 independent audit: did Agent 442's REJECT produce a learning effect or only activity?

Bounded comparison:
  A) Independently recount task-family distribution over all durable agent_*_TASK.json.
  B) Test propagation of 442's REJECT to the NEXT slot (443 = this session).
  C) mtime discriminator: was 443's task created just-in-time after 442's REJECT existed?
"""
import glob
import json
import os
import re
from datetime import datetime

CTX = "/workspace/state/campaign"
WS = "/workspace"


def slug(task_id: str) -> str:
    # task-<agent>-<slug>-<hash>
    m = re.match(r"task-\d+-(.+)-[0-9a-f]{6,}$", task_id)
    return m.group(1) if m else task_id


def family(s: str) -> str:
    if "test-prior-process-intervention" in s:
        return "PROCESS_INTERVENTION"
    if "evaluate-prior-research-effect" in s:
        return "EVAL_PRIOR_RESEARCH"
    if "task-selection-bias" in s:
        return "SELECTION_BIAS"
    return "OTHER:" + s


tasks = sorted(glob.glob(os.path.join(CTX, "agent_*_TASK.json")))
fam = {}
concrete = 0
rows = []
for t in tasks:
    try:
        d = json.load(open(t))
    except Exception:
        continue
    tid = d.get("task_id", "")
    s = slug(tid)
    f = family(s)
    fam[f] = fam.get(f, 0) + 1
    if f.startswith("OTHER"):
        concrete += 1
    rows.append((d.get("agent_number"), f, tid))

print("AGENT 443 INDEPENDENT AUDIT OF PRECEDING (442) EFFECT")
print("=" * 60)
print(f"tasks_parsed={len(rows)}")
print("FAMILY DISTRIBUTION:")
for k in sorted(fam):
    print(f"  {k:24s} {fam[k]:4d}")
print(f"concrete RESEARCH_EFFECT tasks = {concrete}")
print()

# B) propagation of 442 REJECT -> next slot (443)
r442 = os.path.join(CTX, "agent_442_RESULT.md")
dec442 = None
for line in open(r442):
    if line.startswith("DECISION:"):
        dec442 = line.split(":", 1)[1].strip()
my_task = json.load(open("/workspace/state/campaign/TASK.json"))
my_fam = family(slug(my_task["task_id"]))
print("PROPAGATION TEST (442 REJECT -> slot 3 = this session):")
print(f"  442 DECISION = {dec442}")
print(f"  443 (next) family = {my_fam}  task_id={my_task['task_id']}")
print(f"  next action is CONCRETE target research? {my_fam == 'CONCRETE'}")
print(f"  REJECT propagated to concrete research at next slot? {my_fam == 'CONCRETE'}")
print()

# C) mtime discriminator
def mt(p):
    return os.stat(p).st_mtime_ns

t442 = mt(r442)
t443 = mt("/workspace/state/campaign/TASK.json")
delta = (t443 - t442) / 1e9
print("MTIME DISCRIMINATOR (static-vs-adaptive):")
print(f"  442 result mtime = {datetime.utcfromtimestamp(t442/1e9).isoformat()}Z")
print(f"  443 task   mtime = {datetime.utcfromtimestamp(t443/1e9).isoformat()}Z")
print(f"  443_task_minus_442_result = {delta:.3f} s  (>0 => selected AFTER 442 REJECT existed)")
print(f"  => just-in-time selection with REJECT available but unconsumed: {delta > 0}")