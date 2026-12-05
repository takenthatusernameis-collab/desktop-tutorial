#!/usr/bin/env python3
"""Agent 451 independent audit: task-selection concentration & realized discrimination.

Reads durable agent_*_TASK.json + agent_*_RESULT.md memos only. No target
interaction, no hidden-benchmark inference. Produces a compact comparison to
test whether task selection over-favors already-explored / low-yield directions.
"""
import json, glob, re, os
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
TASKS = sorted(glob.glob(os.path.join(BASE, "agent_*_TASK.json")))


def slug(tid):
    if not tid:
        return "BLANK"
    m = re.match(r"task-\d+-(.+)-[0-9a-f]{6,}$", tid)
    if m:
        return m.group(1)
    m = re.match(r"task-\d+-(.+)$", tid)
    return m.group(1) if m else tid


fam = Counter()
dec_by_fam = defaultdict(Counter)
rows = []
for t in TASKS:
    try:
        d = json.load(open(t))
    except Exception:
        continue
    tid = d.get("task_id", "")
    s = slug(tid)
    fam[s] += 1
    an = d.get("agent_number")
    rp = os.path.join(BASE, f"agent_{an}_RESULT.md")
    dec = "MISSING"
    if os.path.exists(rp):
        for line in open(rp):
            if line.startswith("DECISION:"):
                dec = line.split(":", 1)[1].strip()
                break
    dec_by_fam[s][dec] += 1
    rows.append((an, s, dec))

print("TOTAL_TASKS", len(rows))
print("FAMILIES", len(fam))
for s, c in fam.most_common():
    print(f"FAM {s:45s} n={c:4d}  decisions={dict(dec_by_fam[s])}")

meta = {"test-prior-process-intervention", "evaluate-prior-research-effect", "task-selection-bias"}
concrete = [(a, s, d) for (a, s, d) in rows if s not in meta and s != "BLANK"]
print(f"\nCONCRETE_RESEARCH_TASKS={len(concrete)}")
for r in concrete[:20]:
    print("  ", r)

sb = "task-selection-bias"
tot = fam.get(sb, 0)
disc = dec_by_fam[sb].get("FALSIFIED", 0) + dec_by_fam[sb].get("NO_NEW_INFORMATION", 0)
print(f"\nSELECTION_BIAS total={tot} discriminating={disc} rate={(disc/tot if tot else 0):.3f}")

print("\n--- most recent 12 ---")
for r in rows[-12:]:
    print("  ", r)