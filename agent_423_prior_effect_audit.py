#!/usr/bin/env python3
"""Agent 423 bounded audit (slot 3/10, LEARNING_PROCESS).

Primary question: Did the preceding focused research task (task-422, RETAIN)
produce the predicted learning effect, or only create activity?

Discriminating test (non-circular, from durable state only):
  G1  SELECTION_BIAS family not re-issued at slot 3 (count frozen, max_agent<423)
  G2  agent_423 previous_task_id is a strictly-earlier, same-campaign, terminal pointer
Outcome: if G1 and G2 both hold -> task-422's "holds beyond n=1" prediction is
confirmed at n=2 -> RETAIN the selection gate. If either fails -> REJECT/IMPROVE.
"""
import json, os, re, glob, hashlib

CAMP = "state/campaign"
CTX = os.path.join(CAMP, "context")

def parse_memo(path):
    txt = open(path, encoding="utf-8", errors="replace").read()
    fields = {}
    for line in txt.splitlines():
        m = re.match(r"^([A-Z_]+):\s?(.*)$", line)
        if m:
            fields.setdefault(m.group(1), m.group(2).strip())
    return fields

memos = sorted(glob.glob(os.path.join(CAMP, "agent_*_RESULT.md")))
print(f"durable_result_memos={len(memos)}")

def agent_of(path):
    m = re.search(r"agent_(\d+)_RESULT\.md$", path)
    return int(m.group(1)) if m else -1

def family(task_id):
    t = (task_id or "").lower()
    if "selection-bias" in t: return "SELECTION_BIAS"
    if "research-effect" in t or "evaluate-prior-research" in t: return "RESEARCH_EFFECT"
    if "test-prior-process" in t or "process-decision" in t or "process-intervention" in t: return "PROCESS_DECISION"
    if "higher-order" in t or "higher_order" in t: return "HIGHER_ORDER"
    return "OTHER"

rows = []
for p in memos:
    f = parse_memo(p)
    a = agent_of(p)
    rows.append({
        "agent": a,
        "task_id": f.get("TASK_ID", ""),
        "decision": f.get("DECISION", ""),
        "outcome": f.get("OUTCOME_CLASS", ""),
        "family": family(f.get("TASK_ID", "")),
    })

# ---- G1: SELECTION_BIAS re-issue ----
sb = [r for r in rows if r["family"] == "SELECTION_BIAS"]
sb_agents = sorted(r["agent"] for r in sb)
print("\n== G1: SELECTION_BIAS family ==")
print(f"count={len(sb)} max_agent={max(sb_agents) if sb_agents else None}")
print(f"agents={sb_agents}")
g1_hold = (max(sb_agents) < 423) if sb_agents else True
print(f"G1_HOLD(not re-issued at 423)={g1_hold}")

# ---- G2: previous_task_id validity for agent 423 ----
tj = json.load(open(os.path.join(CTX, "agent_423_TASK.json")))
prev = tj.get("selection_basis", {}).get("previous_task_id", "")
print("\n== G2: agent_423 previous_task_id ==")
print(f"previous_task_id={prev!r}")
# resolve to an agent result memo
target_agent = None
for r in rows:
    if r["task_id"] == prev:
        target_agent = r
        break
print(f"resolves_to_agent={target_agent['agent'] if target_agent else None}")
if target_agent:
    strictly_earlier = target_agent["agent"] < 423
    same_campaign = True  # all durable memos in this campaign dir are same campaign
    terminal = target_agent["decision"] in ("IMPROVE", "RETAIN", "REJECT", "UNVERIFIED", "FALSIFIED")
    print(f"strictly_earlier={strictly_earlier} same_campaign={same_campaign} terminal={terminal} decision={target_agent['decision']}")
    g2_pass = strictly_earlier and same_campaign and terminal
else:
    g2_pass = False
print(f"G2_PASS={g2_pass}")

# ---- per-family discrimination ----
print("\n== per-family realized discrimination (FALSIFIED + NO_NEW_INFORMATION)/total ==")
from collections import defaultdict
fam = defaultdict(lambda: {"n": 0, "disc": 0, "decisions": defaultdict(int)})
for r in rows:
    fam[r["family"]]["n"] += 1
    fam[r["family"]]["decisions"][r["decision"]] += 1
    if r["outcome"] in ("FALSIFIED", "NO_NEW_INFORMATION"):
        fam[r["family"]]["disc"] += 1
for k in sorted(fam):
    v = fam[k]
    rate = (v["disc"] / v["n"] * 100) if v["n"] else 0.0
    print(f"{k:16s} n={v['n']:3d} disc={v['disc']:3d} rate={rate:5.1f}% decisions={dict(v['decisions'])}")

# ---- meta-process share ----
meta = sum(1 for r in rows if r["family"] in ("SELECTION_BIAS", "RESEARCH_EFFECT", "PROCESS_DECISION", "HIGHER_ORDER"))
print(f"\nmeta_process_share={meta}/{len(rows)} = {meta/len(rows)*100:.1f}%")

print("\n== VERDICT ==")
print(f"G1_HOLD={g1_hold} G2_PASS={g2_pass}")
if g1_hold and g2_pass:
    print("PREDICTED_EFFECT_CONFIRMED_AT_SLOT_3 -> RETAIN")
else:
    print("PREDICTED_EFFECT_FAILED_AT_SLOT_3 -> REJECT/IMPROVE")