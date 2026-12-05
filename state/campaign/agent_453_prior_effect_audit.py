#!/usr/bin/env python3
"""Agent 453 independent audit: reproduce agent 452's discrimination claim
with a distinct method (regex over raw text, not JSON structural parse)."""
import glob
import re
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
task_files = sorted(glob.glob(os.path.join(ROOT, "agent_*_TASK.json")))
result_files = sorted(glob.glob(os.path.join(ROOT, "agent_*_RESULT.md")))

# --- family slug per task (regex, independent of json.load) ---
fam = {}
for tf in task_files:
    txt = open(tf, encoding="utf-8", errors="replace").read()
    m = re.search(r'"task_id"\s*:\s*"([^"]+)"', txt)
    if not m:
        continue
    tid = m.group(1)
    # slug = middle segment, e.g. task-452-test-prior-process-intervention-44593feeb0
    parts = tid.split("-")
    slug = "-".join(parts[2:-1]) if len(parts) >= 4 else tid
    fam[os.path.basename(tf)] = slug

# --- outcome class per result (regex) ---
outcome = {}
for rf in result_files:
    txt = open(rf, encoding="utf-8", errors="replace").read()
    m = re.search(r'^OUTCOME_CLASS:\s*(\S+)', txt, re.M)
    outcome[os.path.basename(rf)] = m.group(1) if m else "MISSING"

# --- join by agent number ---
def num(name):
    m = re.search(r'agent_(\d+)_', name)
    return int(m.group(1)) if m else -1

by_agent = {}
for tf in task_files:
    n = num(os.path.basename(tf))
    by_agent.setdefault(n, {})["slug"] = fam.get(os.path.basename(tf))
for rf in result_files:
    n = num(os.path.basename(rf))
    by_agent.setdefault(n, {})["outcome"] = outcome.get(os.path.basename(rf))

# --- tallies ---
from collections import Counter, defaultdict
fam_count = Counter()
fam_discrim = defaultdict(lambda: [0, 0])  # [trials, discriminating]
concrete = 0
for n, d in sorted(by_agent.items()):
    slug = d.get("slug")
    oc = d.get("outcome")
    if slug is None:
        continue
    fam_count[slug] += 1
    is_meta = slug in ("test-prior-process-intervention",
                       "evaluate-prior-research-effect",
                       "task-selection-bias")
    if not is_meta:
        concrete += 1
    if oc in ("FALSIFIED", "NO_NEW_INFORMATION"):
        fam_discrim[slug][0] += 1
    fam_discrim[slug][1] += 1

print("=== Agent 453 independent parse (regex method) ===")
print(f"task_files={len(task_files)} result_files={len(result_files)} joined_agents={len(by_agent)}")
print(f"CONCRETE_RESEARCH_TASKS={concrete}")
print("family_slug | trials | FALSIFIED+NO_NEW_INFORMATION | realized_discrimination")
for slug, c in fam_count.most_common():
    d, t = fam_discrim[slug]
    print(f"  {slug:38s} | {c:4d} | {d:4d} | {d/t if t else 0:.4f}")

# propagation: terminal IMPROVE/REJECT -> next slot concrete?
term = {}
for n, d in sorted(by_agent.items()):
    if d.get("outcome"):
        term[n] = d
prop_num = prop_den = 0
for n in sorted(term):
    if n + 1 in by_agent:
        prop_den += 1
        if by_agent[n + 1].get("slug") not in (
                "test-prior-process-intervention",
                "evaluate-prior-research-effect",
                "task-selection-bias") and by_agent[n + 1].get("slug"):
            prop_num += 1
print(f"worker-DECISION->next_concrete propagation = {prop_num}/{prop_den}")