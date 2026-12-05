#!/usr/bin/env python3
"""Agent 452 independent reproduction (fresh method, not inherited from 451).

Primary question: Does the preceding process decision (agent 451 REJECT) improve
the quality or discrimination of the NEXT bounded research action (agent 452)?

Method (independent of agent_451_selection_concentration_audit.py):
  * classify each durable agent_*_TASK.json by task_id slug using a
    longest-suffix rule (strip the trailing hex nonce, then the task-N prefix);
  * measure realized discrimination per family = fraction of RESULT.md memos
    whose DECISION is FALSIFIED or NO_NEW_INFORMATION (a discriminating verdict);
  * directly identify the family of THIS session's own task (agent 452) and the
    immediately preceding task (agent 451);
  * test propagation: for every terminal worker DECISION in {IMPROVE, REJECT},
    check whether the *immediately next* slot's task is a concrete (non-meta)
    research task;
  * just-in-time check: mtime(next TASK.json) - mtime(prev RESULT.md).

Reads durable memos only. No target interaction, no hidden-benchmark inference.
"""
import json, glob, re, os
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
TASKS = sorted(glob.glob(os.path.join(BASE, "agent_*_TASK.json")),
               key=lambda p: int(re.search(r"agent_(\d+)_TASK", p).group(1)))

META = {"test-prior-process-intervention",
        "evaluate-prior-research-effect",
        "task-selection-bias"}


def slug(tid):
    if not tid:
        return "BLANK"
    m = re.match(r"task-\d+-(.+)-[0-9a-f]{6,}$", tid)
    if m:
        return m.group(1)
    m = re.match(r"task-\d+-(.+)$", tid)
    return m.group(1) if m else tid


rows = []
for t in TASKS:
    try:
        d = json.load(open(t))
    except Exception:
        continue
    an = d.get("agent_number")
    s = slug(d.get("task_id", ""))
    rp = os.path.join(BASE, f"agent_{an}_RESULT.md")
    dec = "MISSING"
    if os.path.exists(rp):
        for line in open(rp):
            if line.startswith("DECISION:"):
                dec = line.split(":", 1)[1].strip()
                break
    rows.append({"agent": an, "fam": s, "dec": dec, "task": t, "result": rp})

fam_n = Counter(r["fam"] for r in rows)
fam_dec = defaultdict(Counter)
for r in rows:
    fam_dec[r["fam"]][r["dec"]] += 1

print("TOTAL_TASKS", len(rows))
print("FAMILIES", len(fam_n))
for s, c in fam_n.most_common():
    print(f"FAM {s:42s} n={c:4d} decisions={dict(fam_dec[s])}")

concrete = [r for r in rows if r["fam"] not in META and r["fam"] != "BLANK"]
print("\nCONCRETE_RESEARCH_TASKS", len(concrete))

# realized discrimination per family
print("\nREALIZED_DISCRIMINATION (FALSIFIED + NO_NEW_INFORMATION / n):")
for s, c in fam_n.most_common():
    disc = fam_dec[s].get("FALSIFIED", 0) + fam_dec[s].get("NO_NEW_INFORMATION", 0)
    print(f"  {s:42s} {disc}/{c} = {(disc/c if c else 0):.3f}")

# this session + predecessor
by_agent = {r["agent"]: r for r in rows}
me = by_agent.get(452)
prev = by_agent.get(451)
print("\nTHIS_SESSION_452 fam=%s dec=%s" % (me["fam"], me["dec"]))
print("PREV_451       fam=%s dec=%s" % (prev["fam"], prev["dec"]))
print("NEXT_ACTION_IS_CONCRETE", me["fam"] not in META and me["fam"] != "BLANK")

# propagation: terminal IMPROVE/REJECT -> next slot concrete?
prop_total = 0
prop_hit = 0
for i in range(len(rows) - 1):
    a, b = rows[i], rows[i + 1]
    if a["dec"] in ("IMPROVE", "REJECT"):
        prop_total += 1
        if b["fam"] not in META and b["fam"] != "BLANK":
            prop_hit += 1
print("\nPROPAGATION terminal(IMPROVE|REJECT)->next_concrete = %d/%d = %.3f"
      % (prop_hit, prop_total, (prop_hit / prop_total if prop_total else 0)))

# just-in-time check for the 451->452 boundary
if prev and me:
    dt = os.path.getmtime(me["task"]) - os.path.getmtime(prev["result"])
    print("JIT_451_RESULT_to_452_TASK_sec = %.4f (positive => DECISION available, unconsumed)" % dt)

# consecutive meta slots at the tail
tail = rows[-6:]
print("\nTAIL_6:", [(r["agent"], r["fam"], r["dec"]) for r in tail])